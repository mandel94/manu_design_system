"""Regole statiche su `periods.py`, `period_selector.py` e `filters.py` (fase rossa).

Estende `tests/test_datakit_rules.py` con i moduli del filtro periodo e della
barra dei filtri. Analisi del sorgente con `ast`/`pathlib`: i file si leggono,
non si eseguono. Ogni test parte da `source()`, che fallisce se il modulo
manca, cosi' nessuna regola passa "a vuoto".

- `periods.py`: funzioni pure, solo libreria standard, nessun import di
  streamlit (ne' del core).
- `period_selector.py` e `filters.py`: niente HTML, CSS, colori esadecimali o
  misure in pixel; solo componenti nativi e pezzi del core con chiavi `ds-*`;
  nessun import da strati superiori.
- Le funzioni pubbliche hanno una docstring in italiano.
"""

import ast
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATAKIT = ROOT / "datakit"

UI_MODULES = ["period_selector.py", "filters.py"]
ALL_MODULES = ["periods.py", *UI_MODULES]

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")
FORBIDDEN_IMPORTS = {"templates", "gallery", "tools"}

ITALIAN_WORDS = {
    "il", "lo", "la", "le", "i", "gli", "di", "del", "della", "dei", "delle",
    "un", "una", "per", "con", "che", "non", "nel", "nella", "sul", "sulla",
    "da", "dal", "dalla", "si", "se", "e", "al", "alla", "tra", "sono", "ha",
}

# (file, funzione) che devono avere una docstring in italiano.
DOCUMENTED = [
    ("period_selector.py", "period_selector"),
    ("filters.py", "filter_bar"),
    ("periods.py", "preset_range"),
    ("periods.py", "previous_period"),
    ("periods.py", "same_period_last_year"),
    ("periods.py", "comparison_range"),
]


# --------------------------------------------------------------- helper


def path_of(name):
    return DATAKIT / name


def source(name):
    """Testo del modulo; fallisce se il file manca."""
    path = path_of(name)
    assert path.is_file(), f"manca datakit/{name}"
    return path.read_text(encoding="utf-8")


def tree(name):
    return ast.parse(source(name), filename=str(path_of(name)))


def imported_modules(name):
    found = []
    for node in ast.walk(tree(name)):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                found.append(node.module)
            else:
                found.append("." * node.level + (node.module or ""))
    return found


def st_calls(name):
    """Nomi delle chiamate `st.<nome>(...)`."""
    return [
        node.func.attr
        for node in ast.walk(tree(name))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "st"
    ]


def core_calls(name):
    """Pezzi del core chiamati: `core.<nome>(...)` o `<nome>(...)` importato dal core."""
    module = tree(name)
    imported = {}
    for node in ast.walk(module):
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module.split(".")[0] == "core":
                for alias in node.names:
                    imported[alias.asname or alias.name] = alias.name
    found = []
    for node in ast.walk(module):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id == "core"
        ):
            found.append(func.attr)
        elif isinstance(func, ast.Name) and func.id in imported:
            found.append(imported[func.id])
    return found


def function_doc(name, function):
    for node in ast.walk(tree(name)):
        if isinstance(node, ast.FunctionDef) and node.name == function:
            return ast.get_docstring(node) or ""
    pytest.fail(f"datakit/{name} non definisce la funzione {function}")


# ---------------------------------------------- 1. periods.py e' puro


def test_periods_esiste():
    assert path_of("periods.py").is_file(), "manca datakit/periods.py"


def test_periods_non_importa_streamlit():
    modules = imported_modules("periods.py")
    offenders = [m for m in modules if m.split(".")[0] == "streamlit"]
    assert not offenders, f"periods.py importa streamlit: {offenders}"


def test_periods_non_importa_il_core_ne_altri_pezzi_del_progetto():
    modules = imported_modules("periods.py")
    offenders = [m for m in modules if m.split(".")[0] in {"core", "gallery", "templates", "tools"}]
    assert not offenders, offenders


def test_periods_usa_solo_la_libreria_standard():
    modules = [m for m in imported_modules("periods.py") if not m.startswith(".")]
    offenders = [m for m in modules if m.split(".")[0] not in sys.stdlib_module_names]
    assert not offenders, f"periods.py importa fuori dalla libreria standard: {offenders}"


def test_periods_non_usa_st_da_nessuna_parte():
    assert st_calls("periods.py") == []


# -------------------------------------------- 2. nessuno stile hardcoded


@pytest.mark.parametrize("name", ALL_MODULES)
def test_nessun_colore_esadecimale(name):
    hits = HEX_RE.findall(source(name))
    assert not hits, f"colori hardcoded in {name}: {hits}"


@pytest.mark.parametrize("name", ALL_MODULES)
def test_nessuna_misura_in_pixel(name):
    hits = [m.group(0) for m in PX_RE.finditer(source(name))]
    assert not hits, f"misure in px in {name}: {hits}"


@pytest.mark.parametrize("name", UI_MODULES)
@pytest.mark.parametrize("needle", ["<style", "unsafe_allow_html", "st.html"])
def test_nessun_html_ne_css(name, needle):
    assert needle not in source(name), f"{needle!r} compare in {name}"


# --------------------------------------------------- 3. confini degli strati


@pytest.mark.parametrize("name", ALL_MODULES)
def test_nessun_import_da_template_galleria_o_tools(name):
    offenders = [m for m in imported_modules(name) if m.split(".")[0] in FORBIDDEN_IMPORTS]
    assert not offenders, f"import vietati in {name}: {offenders}"


@pytest.mark.parametrize("name", UI_MODULES)
def test_i_pezzi_con_interfaccia_usano_il_core(name):
    modules = {m.split(".")[0] for m in imported_modules(name)}
    assert "core" in modules, f"{name} non importa il core"


def test_il_filtro_periodo_usa_core_select_e_non_st_selectbox():
    assert "select" in core_calls("period_selector.py"), "manca core.select"
    assert "selectbox" not in st_calls("period_selector.py")


def test_la_barra_dei_filtri_usa_i_pezzi_del_core():
    calls = core_calls("filters.py")
    for piece in ("select", "text_field", "checkbox", "button"):
        assert piece in calls, f"filters.py non usa core.{piece}"


def test_la_barra_dei_filtri_non_usa_widget_nativi_al_posto_del_core():
    native = [c for c in st_calls("filters.py") if c in {"button", "selectbox", "text_input", "checkbox", "toggle"}]
    assert not native, f"filters.py usa st.{native} invece del core"


def test_il_pulsante_di_azzeramento_e_terziario():
    assert "tertiary" in source("filters.py")


# ------------------------------------------------------------ 4. chiavi ds-*


def test_period_selector_usa_il_prefisso_di_chiave_ds_period():
    assert "ds-period-" in source("period_selector.py")


def test_filter_bar_usa_il_prefisso_di_chiave_ds_filters():
    assert "ds-filters-" in source("filters.py")


# ------------------------------------------------------------ 5. docstring


@pytest.mark.parametrize("name, function", DOCUMENTED)
def test_le_funzioni_pubbliche_hanno_una_docstring_in_italiano(name, function):
    doc = function_doc(name, function)
    assert len(doc.strip()) >= 15, f"docstring di {function} troppo corta o assente"
    words = set(re.findall(r"[a-zA-Z]+", doc.lower()))
    assert words & ITALIAN_WORDS, f"docstring di {function} non sembra in italiano"


@pytest.mark.parametrize("name", ALL_MODULES)
def test_ogni_modulo_ha_una_docstring_in_italiano(name):
    doc = ast.get_docstring(tree(name)) or ""
    assert len(doc.strip()) >= 15, f"docstring di modulo assente in {name}"
    words = set(re.findall(r"[a-zA-Z]+", doc.lower()))
    assert words & ITALIAN_WORDS, f"docstring di {name} non sembra in italiano"
