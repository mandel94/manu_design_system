"""Regole statiche sul pacchetto `datakit/` (fase rossa).

Analisi del sorgente con `pathlib`/`ast`: i file di `datakit/` vengono letti,
non eseguiti. Fa eccezione il test sulle docstring, che importa `datakit` per
leggere la documentazione dei pezzi esportati. Ogni test parte da
`datakit_files()`, che fallisce se i moduli attesi mancano: cosi' nessuna
regola passa "a vuoto" su una cartella senza codice.

Regole del progetto: il datakit usa il core ma non sa da dove arrivano i dati
(regola 4); non importa dai template (regola 2); niente HTML, CSS, colori o
misure hardcoded (regola 8): solo componenti Streamlit nativi e classi
`st-key-*` tramite `key`.
"""

import ast
import importlib
import inspect
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATAKIT = ROOT / "datakit"
CORE = ROOT / "core"

EXPECTED_MODULES = {
    "__init__.py", "formats.py", "states.py", "kpi.py", "source_line.py", "signal.py",
}

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")

# Il datakit non importa strati superiori ne' gli strumenti di build.
FORBIDDEN_IMPORTS_DATAKIT = {"templates", "gallery", "tools"}

PUBLIC_PIECES = ["data_state", "kpi", "source_line", "signal", "evaluate"]

ITALIAN_WORDS = {
    "il", "lo", "la", "le", "i", "gli", "di", "del", "della", "dei", "delle",
    "un", "una", "per", "con", "che", "non", "nel", "nella", "sul", "sulla",
    "da", "dal", "dalla", "si", "se", "e", "al", "alla", "tra", "sono", "ha",
}


# --------------------------------------------------------------- helper


def datakit_files():
    """File `.py` di `datakit/`; fallisce se manca uno dei moduli attesi."""
    files = sorted(DATAKIT.glob("*.py"))
    names = {p.name for p in files}
    missing = EXPECTED_MODULES - names
    assert not missing, f"mancano in datakit/: {sorted(missing)}"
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


def called_attributes(path):
    """Chiamate del tipo `st.<nome>(...)`: elenco dei nomi."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return [
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "st"
    ]


# ------------------------------------------------- 1. nessuno stile hardcoded


def test_i_moduli_attesi_del_datakit_esistono():
    names = {p.name for p in datakit_files()}
    assert EXPECTED_MODULES <= names


def test_datakit_non_ha_colori_esadecimali():
    offenders = {}
    for path in datakit_files():
        hits = HEX_RE.findall(path.read_text(encoding="utf-8"))
        if hits:
            offenders[path.name] = hits
    assert not offenders, f"colori hardcoded: {offenders}"


def test_datakit_non_ha_misure_in_pixel():
    offenders = {}
    for path in datakit_files():
        hits = [m.group(0) for m in PX_RE.finditer(path.read_text(encoding="utf-8"))]
        if hits:
            offenders[path.name] = hits
    assert not offenders, f"misure in px hardcoded: {offenders}"


@pytest.mark.parametrize("needle", ["<style", "unsafe_allow_html", "st.html"])
def test_datakit_non_contiene_html_ne_css(needle):
    holders = [
        p.name for p in datakit_files() if needle in p.read_text(encoding="utf-8")
    ]
    assert not holders, f"{needle!r} compare in {holders}"


# ------------------------------------------------------ 2. confini degli strati


def test_datakit_non_importa_da_template_galleria_o_tools():
    offenders = {}
    for path in datakit_files():
        bad = [
            name
            for name in imported_modules(path)
            if name.split(".")[0] in FORBIDDEN_IMPORTS_DATAKIT
        ]
        if bad:
            offenders[path.name] = bad
    assert not offenders, f"import vietati nel datakit: {offenders}"


def test_core_non_importa_dal_datakit():
    """Regola 2: il core non importa dal datakit (il datakit deve esistere)."""
    datakit_files()
    offenders = {}
    for path in sorted(CORE.glob("*.py")):
        bad = [
            name
            for name in imported_modules(path)
            if name.split(".")[0] == "datakit"
        ]
        if bad:
            offenders[path.name] = bad
    assert not offenders, f"il core importa dal datakit: {offenders}"


# ---------------------------------------- 3. il datakit usa il core

# Verifica debole: il pulsante di azione di `data_state` e' `core.button`,
# non un `st.button` diretto.


def test_data_state_usa_il_core_per_il_pulsante():
    datakit_files()
    modules = imported_modules(DATAKIT / "states.py")
    assert "core" in {name.split(".")[0] for name in modules}, "states.py non importa il core"


def test_il_datakit_non_chiama_st_button_direttamente():
    offenders = [p.name for p in datakit_files() if "button" in called_attributes(p)]
    assert not offenders, f"st.button diretto in {offenders}: usa core.button"


# ---------------------------------------------------------- 4. docstring


@pytest.mark.parametrize("name", PUBLIC_PIECES)
def test_ogni_pezzo_pubblico_ha_una_docstring_in_italiano(name):
    datakit_files()
    datakit = importlib.import_module("datakit")
    assert hasattr(datakit, name), f"datakit.{name} non esportato da datakit/__init__.py"
    piece = getattr(datakit, name)
    assert not inspect.ismodule(piece), f"datakit.{name} e' un modulo, non la funzione"
    doc = inspect.getdoc(piece) or ""
    assert len(doc.strip()) >= 15, f"docstring di datakit.{name} troppo corta o assente"
    words = set(re.findall(r"[a-zA-Z]+", doc.lower()))
    assert words & ITALIAN_WORDS, f"docstring di datakit.{name} non sembra in italiano"
