"""Regole statiche sul pacchetto `core/` (fase rossa, fetta 3b).

Analisi del sorgente con `pathlib`/`ast`: i file di `core/` vengono letti, non
eseguiti. Fa eccezione il test sulle docstring, che importa `core` per leggere
la documentazione dei pezzi esportati (anche se definiti in altri moduli).
Ogni test parte da `core_files()`, che fallisce se i moduli attesi mancano:
cosi' nessuna regola passa "a vuoto" su una cartella senza codice.
"""

import ast
import importlib
import inspect
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")

FORBIDDEN_IMPORTS = {
    "datakit",
    "templates",
    "gallery",
    "pandas",
    "sqlalchemy",
    "psycopg2",
    "requests",
    "sqlite3",
}

PUBLIC_PIECES = [
    "button",
    "text_field",
    "select",
    "checkbox",
    "card",
    "confirm_dialog",
    "use_tokens",
]

ITALIAN_WORDS = {
    "il", "lo", "la", "le", "i", "gli", "di", "del", "della", "dei", "delle",
    "un", "una", "per", "con", "che", "non", "nel", "nella", "sul", "sulla",
    "da", "dal", "dalla", "si", "se",
}


# --------------------------------------------------------------- helper


def core_files():
    """File `.py` di `core/`; fallisce se mancano `__init__.py` e `styles.py`."""
    files = sorted(CORE.glob("*.py"))
    names = {p.name for p in files}
    assert "__init__.py" in names, "manca core/__init__.py"
    assert "styles.py" in names, "manca core/styles.py"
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


# ------------------------------------------------- 1. nessuno stile hardcoded


def test_i_moduli_attesi_del_core_esistono():
    names = {p.name for p in core_files()}
    assert {"__init__.py", "styles.py"} <= names


def test_core_non_ha_colori_esadecimali():
    offenders = {}
    for path in core_files():
        hits = HEX_RE.findall(path.read_text(encoding="utf-8"))
        if hits:
            offenders[path.name] = hits
    assert not offenders, f"colori hardcoded: {offenders}"


def test_core_non_ha_misure_in_pixel():
    offenders = {}
    for path in core_files():
        hits = [m.group(0) for m in PX_RE.finditer(path.read_text(encoding="utf-8"))]
        if hits:
            offenders[path.name] = hits
    assert not offenders, f"misure in px hardcoded: {offenders}"


# ------------------------------------------ 2. CSS e HTML solo in styles.py


@pytest.mark.parametrize("needle", ["<style", "st.html(", "unsafe_allow_html"])
def test_css_e_html_compaiono_solo_in_styles_py(needle):
    files = core_files()
    holders = [
        p.name for p in files if needle in p.read_text(encoding="utf-8")
    ]
    assert holders, f"{needle!r} non compare da nessuna parte: styles.py incompleto"
    assert holders == ["styles.py"], f"{needle!r} compare in {holders}"


# ------------------------------------------------------ 3. confini degli strati


def test_core_non_importa_da_strati_superiori_ne_da_librerie_di_dati():
    offenders = {}
    for path in core_files():
        bad = [
            name
            for name in imported_modules(path)
            if name.split(".")[0] in FORBIDDEN_IMPORTS
        ]
        if bad:
            offenders[path.name] = bad
    assert not offenders, f"import vietati nel core: {offenders}"


# ---------------------------------------------------------- 4. docstring


@pytest.mark.parametrize("name", PUBLIC_PIECES)
def test_ogni_pezzo_pubblico_ha_una_docstring_in_italiano(name):
    core_files()
    core = importlib.import_module("core")
    assert hasattr(core, name), f"core.{name} non esportato da core/__init__.py"
    doc = inspect.getdoc(getattr(core, name)) or ""
    assert len(doc.strip()) >= 15, f"docstring di core.{name} troppo corta o assente"
    words = set(re.findall(r"[a-zA-Z]+", doc.lower()))
    assert words & ITALIAN_WORDS, f"docstring di core.{name} non sembra in italiano"


# ------------------------------------------- 5. chiusura del dialog (debole)


def test_confirm_dialog_gestisce_la_chiusura_con_x_o_esc():
    """Equivale ad annulla: nel sorgente deve comparire `on_dismiss`."""
    sources = "\n".join(p.read_text(encoding="utf-8") for p in core_files())
    assert "on_dismiss" in sources
