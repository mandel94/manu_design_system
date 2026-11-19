"""Regole statiche sul pacchetto `templates/` (fase rossa).

Analisi del sorgente con `pathlib`/`ast`: i file di `templates/` vengono letti,
non eseguiti. Fa eccezione il test sulle docstring, che importa `templates` per
leggere la documentazione di `dashboard` e `Section`. Ogni test parte da
`templates_files()`, che fallisce se i moduli attesi mancano: cosi' nessuna
regola passa "a vuoto" su una cartella senza codice.

Regole del progetto: un template e' composizione di core e datakit (regola 2):
non importa dalla galleria ne' dagli strumenti, e nessuno strato sotto di lui
importa da `templates`. Niente HTML, CSS, colori o misure hardcoded (regola 8).
Il template e' una funzione senza stato proprio: niente `session_state`.
"""

import ast
import importlib
import inspect
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
CORE = ROOT / "core"
DATAKIT = ROOT / "datakit"

EXPECTED_MODULES = {"__init__.py", "dashboard.py"}

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")

# Il template usa solo questi strati, oltre alla libreria standard.
ALLOWED_THIRD_PARTY = {"core", "datakit", "streamlit"}
FORBIDDEN_IMPORTS = {"gallery", "tools", "pandas"}

PUBLIC_PIECES = ["dashboard", "Section"]

ITALIAN_WORDS = {
    "il", "lo", "la", "le", "i", "gli", "di", "del", "della", "dei", "delle",
    "un", "una", "per", "con", "che", "non", "nel", "nella", "sul", "sulla",
    "da", "dal", "dalla", "si", "se", "e", "al", "alla", "tra", "sono", "ha",
}


# --------------------------------------------------------------- helper


def templates_files():
    """File `.py` di `templates/`; fallisce se manca uno dei moduli attesi."""
    files = sorted(TEMPLATES.glob("*.py"))
    names = {p.name for p in files}
    missing = EXPECTED_MODULES - names
    assert not missing, f"mancano in templates/: {sorted(missing)}"
    return files


def imported_modules(path):
    """Nomi dei moduli importati (assoluti) in un file, con i loro sotto-percorsi."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.append(node.module)
    return found


def called_names(path):
    """Nomi di tutte le funzioni chiamate (`nome(...)` e `x.nome(...)`)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.append(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.append(node.func.attr)
    return names


# ------------------------------------------------- 1. moduli e stile


def test_i_moduli_attesi_dei_template_esistono():
    names = {p.name for p in templates_files()}
    assert EXPECTED_MODULES <= names


def test_templates_non_ha_colori_esadecimali():
    offenders = {}
    for path in templates_files():
        hits = HEX_RE.findall(path.read_text(encoding="utf-8"))
        if hits:
            offenders[path.name] = hits
    assert not offenders, f"colori hardcoded: {offenders}"


def test_templates_non_ha_misure_in_pixel():
    offenders = {}
    for path in templates_files():
        hits = [m.group(0) for m in PX_RE.finditer(path.read_text(encoding="utf-8"))]
        if hits:
            offenders[path.name] = hits
    assert not offenders, f"misure in px hardcoded: {offenders}"


@pytest.mark.parametrize("needle", ["<style", "unsafe_allow_html", "st.html"])
def test_templates_non_contiene_html_ne_css(needle):
    holders = [p.name for p in templates_files() if needle in p.read_text(encoding="utf-8")]
    assert not holders, f"{needle!r} compare in {holders}"


# ------------------------------------------------------ 2. confini degli strati


def test_templates_importa_solo_core_datakit_streamlit_e_libreria_standard():
    offenders = {}
    for path in templates_files():
        bad = [
            name
            for name in imported_modules(path)
            if name.split(".")[0] not in ALLOWED_THIRD_PARTY | set(sys.stdlib_module_names)
        ]
        if bad:
            offenders[path.name] = bad
    assert not offenders, f"import non consentiti nei template: {offenders}"


def test_templates_non_importa_dalla_galleria_dagli_strumenti_o_da_pandas():
    offenders = {}
    for path in templates_files():
        bad = [
            name
            for name in imported_modules(path)
            if name.split(".")[0] in FORBIDDEN_IMPORTS
        ]
        if bad:
            offenders[path.name] = bad
    assert not offenders, f"import vietati nei template: {offenders}"


def test_il_template_dashboard_compone_il_datakit():
    """Stato dei dati e riga di fonte arrivano dal datakit, non sono rifatti a mano."""
    templates_files()
    path = TEMPLATES / "dashboard.py"
    assert "datakit" in {n.split(".")[0] for n in imported_modules(path)}, (
        "dashboard.py non importa il datakit"
    )
    names = called_names(path)
    assert "data_state" in names, "dashboard.py non chiama data_state"
    assert "source_line" in names, "dashboard.py non chiama source_line"


@pytest.mark.parametrize("layer", [CORE, DATAKIT], ids=["core", "datakit"])
def test_gli_strati_sotto_i_template_non_importano_da_templates(layer):
    """Regola 2: uno strato usa solo quelli sotto di lui (i template devono esistere)."""
    templates_files()
    offenders = {}
    for path in sorted(layer.glob("*.py")):
        bad = [
            name for name in imported_modules(path) if name.split(".")[0] == "templates"
        ]
        if bad:
            offenders[path.name] = bad
    assert not offenders, f"{layer.name} importa dai template: {offenders}"


# -------------------------------------------------- 3. nessuno stato proprio


def test_templates_non_usa_session_state():
    holders = [
        p.name for p in templates_files() if "session_state" in p.read_text(encoding="utf-8")
    ]
    assert not holders, f"session_state in {holders}: il template e' senza stato proprio"


# ---------------------------------------------------------- 4. docstring


@pytest.mark.parametrize("name", PUBLIC_PIECES)
def test_ogni_pezzo_pubblico_ha_una_docstring_in_italiano(name):
    templates_files()
    templates = importlib.import_module("templates")
    assert hasattr(templates, name), f"templates.{name} non esportato da templates/__init__.py"
    piece = getattr(templates, name)
    assert not inspect.ismodule(piece), f"templates.{name} e' un modulo, non la funzione o la classe"
    doc = inspect.getdoc(piece) or ""
    assert len(doc.strip()) >= 15, f"docstring di templates.{name} troppo corta o assente"
    words = set(re.findall(r"[a-zA-Z]+", doc.lower()))
    assert words & ITALIAN_WORDS, f"docstring di templates.{name} non sembra in italiano"
