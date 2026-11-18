"""Regole statiche su `datakit/table.py` (fase rossa).

Estende `test_datakit_rules.py` al modulo tabella. Analisi del sorgente con
`pathlib`/`ast`: il file viene letto, non eseguito. Ogni test parte da
`table_source()`, che fallisce se `datakit/table.py` manca: cosi' nessuna regola
passa "a vuoto".

Regole del progetto: niente HTML, CSS, colori o misure hardcoded (regola 8);
il datakit non importa dai template (regola 2). In piu' per la tabella: le sole
librerie ammesse fuori dalla libreria standard sono `streamlit` e `pandas`
(piu' `core` e `datakit`); le funzioni pubbliche hanno una docstring in italiano.
"""

import ast
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "datakit" / "table.py"

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")

FORBIDDEN_IMPORTS = {"templates", "gallery", "tools"}
ALLOWED_THIRD_PARTY = {"streamlit", "pandas", "core", "datakit"}
PUBLIC_FUNCTIONS = ["data_table", "format_value", "to_csv"]

ITALIAN_WORDS = {
    "il", "lo", "la", "le", "i", "gli", "di", "del", "della", "dei", "delle",
    "un", "una", "per", "con", "che", "non", "nel", "nella", "sul", "sulla",
    "da", "dal", "dalla", "si", "se", "e", "al", "alla", "tra", "sono", "ha",
}


# --------------------------------------------------------------- helper


def table_source():
    assert TABLE.is_file(), "manca datakit/table.py"
    return TABLE.read_text(encoding="utf-8")


def table_tree():
    return ast.parse(table_source(), filename=str(TABLE))


def imported_modules(tree):
    """Nomi dei moduli importati in modo assoluto (gli import relativi non contano)."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.append(node.module)
    return found


def relative_imports(tree):
    return [
        (node.module or "", [alias.name for alias in node.names])
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.level > 0
    ]


def st_calls(tree):
    """Nomi delle chiamate `st.<nome>(...)`."""
    return [
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "st"
    ]


def called_names(tree):
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                names.append(func.id)
            elif isinstance(func, ast.Attribute):
                names.append(func.attr)
    return names


def function_named(tree, name):
    found = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == name
    ]
    return found[0] if found else None


# ------------------------------------------- 1. nessuno stile hardcoded


def test_il_modulo_tabella_esiste():
    assert TABLE.is_file(), "manca datakit/table.py"


def test_table_non_ha_colori_esadecimali():
    assert not HEX_RE.findall(table_source())


def test_table_non_ha_misure_in_pixel():
    hits = [m.group(0) for m in PX_RE.finditer(table_source())]
    assert not hits, f"misure in px hardcoded: {hits}"


@pytest.mark.parametrize("needle", ["<style", "unsafe_allow_html", "st.html"])
def test_table_non_contiene_html_ne_css(needle):
    assert needle not in table_source(), f"{needle!r} compare in datakit/table.py"


# --------------------------------------------------- 2. confini degli strati


def test_table_non_importa_da_template_galleria_o_tools():
    bad = [n for n in imported_modules(table_tree()) if n.split(".")[0] in FORBIDDEN_IMPORTS]
    assert not bad, f"import vietati in datakit/table.py: {bad}"


def test_table_non_importa_core_styles():
    bad = [n for n in imported_modules(table_tree()) if n == "core.styles" or n.startswith("core.styles.")]
    assert not bad, f"datakit/table.py importa {bad}"
    relative = [
        (mod, names) for mod, names in relative_imports(table_tree()) if "styles" in mod
    ]
    assert not relative, relative


def test_table_importa_solo_libreria_standard_streamlit_pandas_core_e_datakit():
    modules = imported_modules(table_tree())
    allowed = set(sys.stdlib_module_names) | ALLOWED_THIRD_PARTY | {"__future__"}
    offenders = [n for n in modules if n.split(".")[0] not in allowed]
    assert not offenders, f"librerie non ammesse in datakit/table.py: {offenders}"


def test_table_importa_pandas_e_streamlit():
    tops = {n.split(".")[0] for n in imported_modules(table_tree())}
    assert "pandas" in tops, "datakit/table.py deve importare pandas"
    assert "streamlit" in tops, "datakit/table.py deve importare streamlit"


# ------------------------------------------- 3. usa i pezzi dichiarati


def test_table_mostra_la_tabella_con_st_dataframe():
    assert "dataframe" in st_calls(table_tree())


def test_table_usa_st_download_button_e_st_container():
    calls = st_calls(table_tree())
    assert "download_button" in calls
    assert "container" in calls


def test_table_non_usa_st_table_ne_st_data_editor():
    calls = st_calls(table_tree())
    assert "table" not in calls
    assert "data_editor" not in calls


def test_table_non_chiama_st_button_direttamente():
    assert "button" not in st_calls(table_tree())


def test_table_usa_data_state_per_stati_e_tabella_vuota():
    tree = table_tree()
    assert "data_state" in called_names(tree), "datakit/table.py non chiama data_state"


def test_table_usa_i_formattatori_del_datakit():
    """Il testo delle celle viene da `datakit.formats`, non da formattazioni a mano."""
    tree = table_tree()
    mentioned = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mentioned.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            mentioned.append(node.module or "")
            mentioned.extend(alias.name for alias in node.names)
    assert any("formats" in name for name in mentioned), (
        "datakit/table.py non importa datakit.formats"
    )


def test_table_usa_evaluate_per_la_colonna_signal():
    tree = table_tree()
    assert "evaluate" in called_names(tree), "datakit/table.py non chiama evaluate"


# ---------------------------------------------------------- 4. docstring


def test_le_funzioni_pubbliche_esistono_nel_modulo():
    tree = table_tree()
    missing = [name for name in PUBLIC_FUNCTIONS if function_named(tree, name) is None]
    assert not missing, f"mancano in datakit/table.py: {missing}"


@pytest.mark.parametrize("name", PUBLIC_FUNCTIONS)
def test_ogni_funzione_pubblica_ha_una_docstring_in_italiano(name):
    function = function_named(table_tree(), name)
    assert function is not None, f"manca la funzione {name} in datakit/table.py"
    doc = ast.get_docstring(function) or ""
    assert len(doc.strip()) >= 15, f"docstring di {name} troppo corta o assente"
    words = set(re.findall(r"[a-zA-Z]+", doc.lower()))
    assert words & ITALIAN_WORDS, f"docstring di {name} non sembra in italiano"


def test_column_ha_una_docstring_in_italiano():
    tree = table_tree()
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Column"]
    assert classes, "manca la classe Column in datakit/table.py"
    doc = ast.get_docstring(classes[0]) or ""
    assert len(doc.strip()) >= 15, "docstring di Column troppo corta o assente"
    words = set(re.findall(r"[a-zA-Z]+", doc.lower()))
    assert words & ITALIAN_WORDS, "docstring di Column non sembra in italiano"


def test_data_table_ha_i_parametri_attesi_con_key_solo_per_nome():
    function = function_named(table_tree(), "data_table")
    assert function is not None, "manca data_table"
    positional = [a.arg for a in function.args.args]
    keyword_only = [a.arg for a in function.args.kwonlyargs]
    assert positional == ["data", "columns"], positional
    assert set(keyword_only) == {
        "key", "locale", "empty_message", "height", "download_label",
        "download_name", "state", "state_message",
    }, keyword_only
