"""Regole statiche su `datakit/charts.py` (fase rossa).

Estende `test_datakit_rules.py` al modulo grafici. Analisi del sorgente con
`pathlib`/`ast`: il file viene letto, non eseguito. Ogni test parte da
`charts_source()`, che fallisce se `datakit/charts.py` manca: cosi' nessuna
regola passa "a vuoto".

Regole del progetto: niente HTML, CSS, colori o misure hardcoded (regola 8):
colori e font dei grafici vengono dal tema Streamlit, cioe' dai token, quindi
`st.altair_chart(..., theme="streamlit")` e mai `theme=None`; il datakit non
importa dai template (regola 2); le sole librerie ammesse fuori dalla libreria
standard sono `streamlit`, `pandas`, `altair`, piu' `core` e `datakit`; i
numeri mostrati passano da `datakit.formats`; ogni grafico ha il testo
alternativo `summary` (regola 6: l'accessibilita' sta dentro il componente),
parametro obbligatorio e solo per nome.
"""

import ast
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CHARTS = ROOT / "datakit" / "charts.py"

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")

FORBIDDEN_IMPORTS = {"templates", "gallery", "tools"}
ALLOWED_THIRD_PARTY = {"streamlit", "pandas", "altair", "core", "datakit"}
PUBLIC_FUNCTIONS = ["bar_chart", "line_chart"]

BAR_KEYWORDS = {
    "category", "value", "key", "summary", "horizontal", "sort", "value_format",
    "decimals", "locale", "color_by_sign", "height", "empty_message", "state",
    "state_message",
}
LINE_KEYWORDS = {
    "x", "y", "key", "summary", "series", "x_type", "value_format", "decimals",
    "locale", "band", "annotations", "reverse_y", "y_zero", "height",
    "empty_message", "state", "state_message",
}

ITALIAN_WORDS = {
    "il", "lo", "la", "le", "i", "gli", "di", "del", "della", "dei", "delle",
    "un", "una", "per", "con", "che", "non", "nel", "nella", "sul", "sulla",
    "da", "dal", "dalla", "si", "se", "e", "al", "alla", "tra", "sono", "ha",
}


# --------------------------------------------------------------- helper


def charts_source():
    assert CHARTS.is_file(), "manca datakit/charts.py"
    return CHARTS.read_text(encoding="utf-8")


def charts_tree():
    return ast.parse(charts_source(), filename=str(CHARTS))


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


def st_call_nodes(tree, name):
    """Le chiamate `st.<name>(...)`."""
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == name
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "st"
    ]


def st_calls(tree):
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


def test_il_modulo_grafici_esiste():
    assert CHARTS.is_file(), "manca datakit/charts.py"


def test_charts_non_ha_colori_esadecimali():
    assert not HEX_RE.findall(charts_source())


def test_charts_non_ha_misure_in_pixel():
    hits = [m.group(0) for m in PX_RE.finditer(charts_source())]
    assert not hits, f"misure in px hardcoded: {hits}"


@pytest.mark.parametrize("needle", ["<style", "unsafe_allow_html", "st.html"])
def test_charts_non_contiene_html_ne_css(needle):
    assert needle not in charts_source(), f"{needle!r} compare in datakit/charts.py"


# --------------------------------------------------- 2. confini degli strati


def test_charts_non_importa_da_template_galleria_o_tools():
    bad = [n for n in imported_modules(charts_tree()) if n.split(".")[0] in FORBIDDEN_IMPORTS]
    assert not bad, f"import vietati in datakit/charts.py: {bad}"


def test_charts_non_importa_core_styles():
    bad = [n for n in imported_modules(charts_tree()) if n == "core.styles" or n.startswith("core.styles.")]
    assert not bad, f"datakit/charts.py importa {bad}"
    relative = [(mod, names) for mod, names in relative_imports(charts_tree()) if "styles" in mod]
    assert not relative, relative


def test_charts_importa_solo_libreria_standard_streamlit_pandas_altair_core_e_datakit():
    modules = imported_modules(charts_tree())
    allowed = set(sys.stdlib_module_names) | ALLOWED_THIRD_PARTY | {"__future__"}
    offenders = [n for n in modules if n.split(".")[0] not in allowed]
    assert not offenders, f"librerie non ammesse in datakit/charts.py: {offenders}"


def test_charts_importa_altair_e_streamlit():
    tops = {n.split(".")[0] for n in imported_modules(charts_tree())}
    assert "altair" in tops, "datakit/charts.py deve importare altair"
    assert "streamlit" in tops, "datakit/charts.py deve importare streamlit"


# ------------------------------------------- 3. il tema viene dai token


def test_charts_mostra_i_grafici_con_st_altair_chart():
    assert st_call_nodes(charts_tree(), "altair_chart"), "nessuna chiamata a st.altair_chart"


def test_charts_usa_il_tema_streamlit_in_ogni_st_altair_chart():
    calls = st_call_nodes(charts_tree(), "altair_chart")
    assert calls, "nessuna chiamata a st.altair_chart"
    for call in calls:
        theme = [kw.value for kw in call.keywords if kw.arg == "theme"]
        assert theme, f"riga {call.lineno}: st.altair_chart senza theme esplicito"
        assert isinstance(theme[0], ast.Constant) and theme[0].value == "streamlit", (
            f"riga {call.lineno}: theme deve essere 'streamlit'"
        )


def test_charts_non_usa_mai_theme_none():
    for node in ast.walk(charts_tree()):
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg == "theme":
                    assert not (isinstance(kw.value, ast.Constant) and kw.value.value is None), (
                        f"riga {node.lineno}: theme=None"
                    )
    assert "theme=None" not in charts_source().replace(" ", "")


def test_charts_usa_larghezza_piena_in_ogni_st_altair_chart():
    calls = st_call_nodes(charts_tree(), "altair_chart")
    assert calls, "nessuna chiamata a st.altair_chart"
    for call in calls:
        width = [kw.value for kw in call.keywords if kw.arg == "width"]
        assert width and isinstance(width[0], ast.Constant) and width[0].value == "stretch", (
            f"riga {call.lineno}: width deve essere 'stretch'"
        )
        assert not [kw for kw in call.keywords if kw.arg == "use_container_width"]


def test_charts_non_cambia_il_tema_globale_di_altair():
    """Il tema e' quello di Streamlit: niente `alt.themes.enable/register`."""
    source = charts_source()
    assert "themes.enable" not in source
    assert "themes.register" not in source


# ------------------------------------------- 4. usa i pezzi dichiarati


def test_charts_usa_st_container_e_st_caption():
    calls = st_calls(charts_tree())
    assert "container" in calls
    assert "caption" in calls


def test_charts_non_chiama_st_button_direttamente():
    assert "button" not in st_calls(charts_tree())


def test_charts_usa_data_state_per_stati_e_dati_vuoti():
    assert "data_state" in called_names(charts_tree()), "datakit/charts.py non chiama data_state"


def test_charts_usa_i_formattatori_del_datakit():
    """I numeri mostrati vengono da `datakit.formats`, non da formattazioni a mano."""
    mentioned = []
    for node in ast.walk(charts_tree()):
        if isinstance(node, ast.Import):
            mentioned.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            mentioned.append(node.module or "")
            mentioned.extend(alias.name for alias in node.names)
    assert any("formats" in name for name in mentioned), "datakit/charts.py non importa datakit.formats"


# ---------------------------------------------------------- 5. firme e docstring


def test_le_funzioni_pubbliche_esistono_nel_modulo():
    tree = charts_tree()
    missing = [name for name in PUBLIC_FUNCTIONS if function_named(tree, name) is None]
    assert not missing, f"mancano in datakit/charts.py: {missing}"


@pytest.mark.parametrize("name", PUBLIC_FUNCTIONS)
def test_ogni_funzione_pubblica_ha_una_docstring_in_italiano(name):
    function = function_named(charts_tree(), name)
    assert function is not None, f"manca la funzione {name} in datakit/charts.py"
    doc = ast.get_docstring(function) or ""
    assert len(doc.strip()) >= 15, f"docstring di {name} troppo corta o assente"
    words = set(re.findall(r"[a-zA-Z]+", doc.lower()))
    assert words & ITALIAN_WORDS, f"docstring di {name} non sembra in italiano"


@pytest.mark.parametrize("name", PUBLIC_FUNCTIONS)
def test_summary_e_solo_per_nome_e_senza_valore_di_default(name):
    function = function_named(charts_tree(), name)
    assert function is not None, f"manca {name}"
    keyword_only = [a.arg for a in function.args.kwonlyargs]
    assert "summary" in keyword_only, f"summary deve essere solo per nome in {name}"
    defaults = dict(zip(keyword_only, function.args.kw_defaults))
    assert defaults["summary"] is None, f"summary di {name} non deve avere un default"
    assert "summary" not in [a.arg for a in function.args.args], name


def test_bar_chart_ha_i_parametri_attesi_con_i_nomi_solo_per_nome():
    function = function_named(charts_tree(), "bar_chart")
    assert function is not None, "manca bar_chart"
    assert [a.arg for a in function.args.args] == ["data"]
    assert {a.arg for a in function.args.kwonlyargs} == BAR_KEYWORDS


def test_line_chart_ha_i_parametri_attesi_con_i_nomi_solo_per_nome():
    function = function_named(charts_tree(), "line_chart")
    assert function is not None, "manca line_chart"
    assert [a.arg for a in function.args.args] == ["data"]
    assert {a.arg for a in function.args.kwonlyargs} == LINE_KEYWORDS


def _default_of(function, name):
    keyword_only = [a.arg for a in function.args.kwonlyargs]
    node = dict(zip(keyword_only, function.args.kw_defaults))[name]
    return node.value if isinstance(node, ast.Constant) else ast.dump(node)


@pytest.mark.parametrize(
    "function_name, name, expected",
    [
        ("bar_chart", "horizontal", True),
        ("bar_chart", "sort", "descending"),
        ("bar_chart", "value_format", "number"),
        ("bar_chart", "locale", "it"),
        ("bar_chart", "color_by_sign", False),
        ("bar_chart", "decimals", None),
        ("line_chart", "x_type", "date"),
        ("line_chart", "value_format", "number"),
        ("line_chart", "locale", "it"),
        ("line_chart", "reverse_y", False),
        ("line_chart", "y_zero", False),
        ("line_chart", "series", None),
        ("line_chart", "band", None),
    ],
)
def test_i_valori_di_default_sono_quelli_del_piano(function_name, name, expected):
    function = function_named(charts_tree(), function_name)
    assert function is not None, f"manca {function_name}"
    assert _default_of(function, name) == expected
