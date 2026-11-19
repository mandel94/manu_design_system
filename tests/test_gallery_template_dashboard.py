"""Test della pagina "Dashboard" della galleria (fase rossa).

Descrivono il comportamento voluto di `gallery/app_pages/template_dashboard.py`,
pagina che mostra il template `templates.dashboard` riempito con i pezzi del
datakit (articoli, categorie e utenti attivi di esempio, mai dati reali).

La pagina chiama `dashboard(...)` con `key="demo_dash"`, quindi i contenitori
attesi sono `ds-dashboard-demo_dash`, `ds-dashboard-demo_dash-controls`,
`-kpis`, `-section-<chiave>`, `ds-state-empty-demo_dash__state` e
`ds-source-demo_dash__source`. Contenuto:

- controlli: un `period_selector` con chiave `demo_dash_period` e una
  `filter_bar` con chiave `demo_dash_filters`, che comprende un filtro di
  ricerca (un `text_input`); entrambi dentro il contenitore dei controlli;
- da 3 a 4 KPI (contenitori `ds-kpi-*`);
- almeno due sezioni, con dentro un grafico a linee (contenitore
  `ds-chart-line-*`), un grafico a barre (`ds-chart-bar-*`) e una tabella
  (`ds-table-*`);
- una ricerca senza risultati svuota il dashboard: compare lo stato vuoto
  (`ds-state-empty-demo_dash__state`) al posto di KPI e sezioni, mentre i
  controlli e la riga di fonte restano.

La voce di navigazione si registra in `gallery/app.py` con titolo
`t("title.nav_template_dashboard")`. Chiavi di testo nuove in
`gallery/texts.py`: `title.nav_template_dashboard`,
`title.template_dashboard_page` (titolo del dashboard, l'unico h1) e
`body.template_dashboard_intro` (descrizione sotto il titolo).

Posizione nella navigazione: i test esistenti fissano l'ordine delle prime
pagine (`test_settings_page`: le prime tre; `test_gallery_datakit_filters`:
"Filtri e periodo" subito dopo "Dati"; `test_gallery_datakit_table`:
"Tabelle e grafici" subito dopo "Filtri e periodo"). La nuova pagina quindi
va registrata DOPO "Tabelle e grafici": inserirla prima romperebbe quei test.

Le pagine si provano con `AppTest.from_file` sul punto di ingresso e poi con
`switch_page`. Il modulo `gallery.texts` si importa dentro i test (non a
livello di file) cosi' ogni test fallisce da solo se la funzionalita' manca.
"""

import ast
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "gallery"
APP = GALLERY / "app.py"
PAGE = GALLERY / "app_pages" / "template_dashboard.py"
PAGE_PATH = "app_pages/template_dashboard.py"
PAGE_VIEWS_PATH = "app_pages/data_views.py"

DASH = "ds-dashboard-demo_dash"
PERIOD = "ds-period-demo_dash_period"
FILTERS = "ds-filters-demo_dash_filters"
SOURCE = "ds-source-demo_dash__source"
EMPTY_STATE = "ds-state-empty-demo_dash__state"
NO_RESULTS = "zzzz-nessun-risultato"

TEXT_KEYS = [
    "title.nav_template_dashboard",
    "title.template_dashboard_page",
    "body.template_dashboard_intro",
]
MAX_CHARS = {"title.": 50, "body.": 120}
APOSTROPHE_RE = re.compile(r"[A-Za-zàèéìòù]'(?=\s|$|[.,;:!?])")
HEX_COLOR_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")


# --------------------------------------------------------------- helper


def t(key):
    from gallery import texts

    return texts.t(key)


def open_app():
    assert APP.is_file(), "manca gallery/app.py"
    at = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not at.exception, at.exception
    return at


def open_page():
    """Avvia l'app e passa alla pagina `app_pages/template_dashboard.py`."""
    at = open_app()
    at.switch_page(PAGE_PATH).run()
    assert not at.exception, at.exception
    return at


def walk(node):
    """Tutti i discendenti di un nodo dell'albero di AppTest."""
    for child in getattr(node, "children", {}).values():
        yield child
        yield from walk(child)


def keys_of(node):
    return [
        n.key for n in walk(node) if isinstance(getattr(n, "key", None), str)
    ]


def keys_with_prefix(at, prefix):
    return [k[len(prefix):] for k in keys_of(at.main) if k.startswith(prefix)]


def has_key(at, key):
    return key in keys_of(at.main)


def children(node):
    return [child for _, child in sorted(node.children.items())]


def search_input(at):
    """La casella di ricerca della barra dei filtri (il primo `text_input` della barra)."""
    boxes = at.get_by_key(FILTERS).text_input
    assert len(boxes) >= 1, "la barra dei filtri non ha un filtro di ricerca (text_input)"
    return boxes[0]


def parse(path):
    assert path.is_file(), f"manca {path.relative_to(ROOT)}"
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def call_name(node):
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def is_t_call(node):
    return isinstance(node, ast.Call) and call_name(node) == "t"


def page_calls(tree):
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call) and call_name(n) == "Page"]


def calls_named(tree, name):
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call) and call_name(n) == name]


def keyword(node, name):
    for kw in node.keywords:
        if kw.arg == name:
            return kw.value
    return None


def registered_paths():
    """Percorsi delle pagine registrate in `gallery/app.py`, nell'ordine."""
    return [
        p.args[0].value
        for p in page_calls(parse(APP))
        if p.args and isinstance(p.args[0], ast.Constant)
    ]


# ------------------------------------------------- 1. testi e registrazione


@pytest.mark.parametrize("key", TEXT_KEYS)
def test_le_chiavi_di_testo_della_pagina_esistono(key):
    from gallery import texts

    assert key in texts.TEXTS, f"manca {key!r} in gallery/texts.py"
    assert texts.TEXTS[key].strip()


@pytest.mark.parametrize("key", TEXT_KEYS)
def test_i_testi_nuovi_rispettano_limite_di_lunghezza_e_apostrofi(key):
    text = t(key)
    prefix = key.split(".")[0] + "."
    assert len(text) <= MAX_CHARS[prefix], f"{key}: {len(text)} caratteri"
    assert not APOSTROPHE_RE.search(text), f"{key}: apostrofo al posto dell'accento"
    assert "!" not in text, key


def test_il_file_della_pagina_esiste():
    assert PAGE.is_file(), "manca gallery/app_pages/template_dashboard.py"


def test_app_registra_la_pagina_una_volta_sola():
    assert registered_paths().count(PAGE_PATH) == 1, registered_paths()


def test_app_registra_la_pagina_con_titolo_da_t():
    registered = [
        p for p in page_calls(parse(APP))
        if p.args and isinstance(p.args[0], ast.Constant) and p.args[0].value == PAGE_PATH
    ]
    assert len(registered) == 1, "gallery/app.py non registra app_pages/template_dashboard.py"
    title = keyword(registered[0], "title")
    assert (
        is_t_call(title)
        and title.args
        and isinstance(title.args[0], ast.Constant)
        and title.args[0].value == "title.nav_template_dashboard"
    ), "il titolo della voce deve essere t('title.nav_template_dashboard')"


def test_la_pagina_viene_dopo_tabelle_e_grafici_per_non_spostare_le_altre():
    paths = registered_paths()
    assert PAGE_PATH in paths, "la pagina Dashboard non e' registrata"
    assert PAGE_VIEWS_PATH in paths, "la pagina Tabelle e grafici non e' registrata"
    assert paths.index(PAGE_PATH) > paths.index(PAGE_VIEWS_PATH), paths


# ----------------------------------------------- 2. esecuzione con AppTest


def test_la_pagina_si_renderizza_senza_eccezioni():
    at = open_page()
    assert not at.exception


def test_la_pagina_ha_un_solo_titolo_e_viene_da_t():
    at = open_page()
    assert [x.value for x in at.title] == [t("title.template_dashboard_page")]


def test_il_dashboard_ha_il_suo_contenitore_e_il_titolo_ci_sta_dentro():
    at = open_page()
    assert has_key(at, DASH), "manca il contenitore ds-dashboard-demo_dash"
    assert [x.value for x in at.get_by_key(DASH).title] == [t("title.template_dashboard_page")]


def test_l_introduzione_e_la_caption_subito_dopo_il_titolo():
    at = open_page()
    first, second = children(at.get_by_key(DASH))[:2]
    assert first.type == "title"
    assert second.type == "caption"
    assert second.value == t("body.template_dashboard_intro")


def test_la_riga_di_fonte_e_presente_ed_e_l_ultimo_elemento():
    at = open_page()
    assert has_key(at, SOURCE), "manca la riga di fonte ds-source-demo_dash__source"
    last = children(at.get_by_key(DASH))[-1]
    assert getattr(last, "key", None) == SOURCE


def test_all_apertura_non_c_e_nessuno_stato_vuoto():
    at = open_page()
    assert not has_key(at, EMPTY_STATE)


# ------------------------------------------------------------ 3. i controlli


def test_ci_sono_il_selettore_di_periodo_e_la_barra_dei_filtri():
    at = open_page()
    assert has_key(at, PERIOD), "manca il selettore di periodo (chiave demo_dash_period)"
    assert has_key(at, FILTERS), "manca la barra dei filtri (chiave demo_dash_filters)"


def test_periodo_e_filtri_stanno_nel_contenitore_dei_controlli():
    at = open_page()
    controls = at.get_by_key(f"{DASH}-controls")
    inside = keys_of(controls)
    assert PERIOD in inside, inside
    assert FILTERS in inside, inside


def test_cambiare_periodo_non_rompe_la_pagina_e_il_contenuto_resta():
    at = open_page()
    at.selectbox(key="demo_dash_period__preset").select_index(1).run()
    assert not at.exception, at.exception
    assert len(keys_with_prefix(at, "ds-kpi-")) >= 3
    assert not has_key(at, EMPTY_STATE)


# --------------------------------------------------------------- 4. KPI


def test_ci_sono_da_tre_a_quattro_kpi_nel_loro_contenitore():
    at = open_page()
    kpis = keys_of(at.get_by_key(f"{DASH}-kpis"))
    found = [k for k in kpis if k.startswith("ds-kpi-")]
    assert 3 <= len(found) <= 4, f"trovati {len(found)} contenitori ds-kpi-*: {found}"


def test_le_chiavi_dei_kpi_sono_diverse():
    at = open_page()
    found = keys_with_prefix(at, "ds-kpi-")
    assert len(found) == len(set(found)), found


def test_i_kpi_mostrano_etichetta_e_valore():
    at = open_page()
    assert len(at.metric) >= 3
    assert all(m.label.strip() and m.value.strip() for m in at.metric)


# ------------------------------------------------ 5. sezioni, grafici, tabella


def section_keys(at):
    return [k for k in keys_of(at.main) if k.startswith(f"{DASH}-section-")]


def test_ci_sono_almeno_due_sezioni_con_sottotitolo_da_t():
    from gallery import texts

    at = open_page()
    assert len(section_keys(at)) >= 2, section_keys(at)
    subheaders = [s.value for s in at.get_by_key(DASH).subheader]
    assert len(subheaders) >= 2
    assert all(s in texts.TEXTS.values() for s in subheaders), subheaders


def test_c_e_almeno_un_grafico_a_linee_dentro_una_sezione():
    at = open_page()
    found = [
        k for s in section_keys(at) for k in keys_of(at.get_by_key(s))
        if k.startswith("ds-chart-line-")
    ]
    assert found, "nessun contenitore ds-chart-line-* dentro le sezioni"


def test_c_e_almeno_un_grafico_a_barre_dentro_una_sezione():
    at = open_page()
    found = [
        k for s in section_keys(at) for k in keys_of(at.get_by_key(s))
        if k.startswith("ds-chart-bar-")
    ]
    assert found, "nessun contenitore ds-chart-bar-* dentro le sezioni"


def test_c_e_una_tabella_dentro_una_sezione():
    at = open_page()
    found = [
        k for s in section_keys(at) for k in keys_of(at.get_by_key(s))
        if k.startswith("ds-table-")
    ]
    assert found, "nessun contenitore ds-table-* dentro le sezioni"
    assert len(at.dataframe) >= 1, "nessuna st.dataframe nella pagina"


def test_ogni_grafico_ha_un_testo_alternativo():
    at = open_page()
    charts = [
        n for n in walk(at.main)
        if isinstance(getattr(n, "key", None), str) and n.key.startswith("ds-chart-")
    ]
    assert len(charts) >= 2
    for chart in charts:
        captions = [c for c in chart if getattr(c, "type", None) == "caption"]
        assert captions, f"{chart.key}: nessuna caption con il testo alternativo"


# ------------------------------------------------------ 6. stato vuoto


def test_una_ricerca_senza_risultati_mostra_lo_stato_vuoto_al_posto_del_contenuto():
    at = open_page()
    search_input(at).input(NO_RESULTS).run()
    assert not at.exception, at.exception
    assert has_key(at, EMPTY_STATE), "manca lo stato vuoto ds-state-empty-demo_dash__state"
    assert keys_with_prefix(at, "ds-kpi-") == []
    assert keys_with_prefix(at, "ds-table-") == []
    assert keys_with_prefix(at, "ds-chart-") == []
    assert len(at.metric) == 0
    assert len(at.dataframe) == 0


def test_nello_stato_vuoto_controlli_e_riga_di_fonte_restano():
    at = open_page()
    search_input(at).input(NO_RESULTS).run()
    assert not at.exception, at.exception
    assert has_key(at, PERIOD)
    assert has_key(at, FILTERS)
    assert has_key(at, SOURCE)
    assert [x.value for x in at.title] == [t("title.template_dashboard_page")]


def test_nello_stato_vuoto_la_ricerca_resta_attiva_e_azzerarla_riporta_il_contenuto():
    at = open_page()
    search_input(at).input(NO_RESULTS).run()
    assert not at.exception, at.exception
    assert search_input(at).value == NO_RESULTS
    search_input(at).input("").run()
    assert not at.exception, at.exception
    assert not has_key(at, EMPTY_STATE)
    assert len(keys_with_prefix(at, "ds-kpi-")) >= 3
    assert keys_with_prefix(at, "ds-table-")


# --------------------------------------------------- 7. analisi statica


def test_la_pagina_importa_e_chiama_il_template_dashboard():
    tree = parse(PAGE)
    imports = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module == "templates"
    ]
    names = {alias.name for node in imports for alias in node.names}
    assert "dashboard" in names, "la pagina non importa dashboard da templates"
    assert calls_named(tree, "dashboard"), "la pagina non chiama dashboard(...)"


def test_la_pagina_chiama_dashboard_con_la_chiave_demo_dash_e_una_fonte():
    calls = calls_named(parse(PAGE), "dashboard")
    assert len(calls) == 1, f"attesa una chiamata a dashboard, trovate {len(calls)}"
    key = keyword(calls[0], "key")
    assert isinstance(key, ast.Constant) and key.value == "demo_dash"
    assert keyword(calls[0], "source") is not None, "manca source= (regola 25)"


def test_titolo_e_descrizione_del_dashboard_e_titoli_delle_sezioni_vengono_da_t():
    tree = parse(PAGE)
    offenders = []
    for call in calls_named(tree, "dashboard"):
        title = call.args[0] if call.args else keyword(call, "title")
        if isinstance(title, ast.Constant):
            offenders.append(("dashboard.title", title.value))
        description = keyword(call, "description")
        if isinstance(description, ast.Constant):
            offenders.append(("dashboard.description", description.value))
    for call in calls_named(tree, "Section"):
        title = call.args[1] if len(call.args) > 1 else keyword(call, "title")
        if isinstance(title, ast.Constant):
            offenders.append(("Section.title", title.value))
        description = keyword(call, "description")
        if isinstance(description, ast.Constant):
            offenders.append(("Section.description", description.value))
    assert not offenders, f"testi letterali invece di t(...): {offenders}"
    assert any(is_t_call(n) for n in ast.walk(tree)), "la pagina non chiama t(...)"


def test_la_pagina_non_chiama_set_page_config():
    assert "set_page_config" not in [
        call_name(n) for n in ast.walk(parse(PAGE)) if isinstance(n, ast.Call)
    ]


def test_la_pagina_non_ha_html_colori_ne_misure_hardcoded():
    text = PAGE.read_text(encoding="utf-8") if PAGE.is_file() else ""
    assert PAGE.is_file(), "manca gallery/app_pages/template_dashboard.py"
    assert "unsafe_allow_html" not in text
    assert "<style" not in text
    assert "st.html" not in text
    assert not HEX_COLOR_RE.findall(text), HEX_COLOR_RE.findall(text)
    assert not PX_RE.search(text), PX_RE.search(text).group(0)


def test_nessun_apostrofo_al_posto_dell_accento_nel_file_della_pagina():
    offenders = []
    for node in ast.walk(parse(PAGE)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for m in APOSTROPHE_RE.finditer(node.value):
                start = max(0, m.start() - 15)
                offenders.append(node.value[start:m.end() + 5])
    assert not offenders, offenders


# ------------- 8. lo stato dei dati viene da una funzione, non da session_state
#
# `dashboard(..., state=<funzione>)` decide lo stato dopo i controlli, in base al
# loro `ctx`: la pagina non deve piu' leggere `st.session_state` con le chiavi
# interne dei widget della barra filtri.


def category_select(at):
    """La tendina di categoria della barra dei filtri (la prima `selectbox` della barra)."""
    boxes = at.get_by_key(FILTERS).selectbox
    assert len(boxes) >= 1, "la barra dei filtri non ha un filtro a tendina (selectbox)"
    return boxes[0]


def test_la_pagina_non_usa_session_state_in_nessun_modo():
    offenders = []
    for node in ast.walk(parse(PAGE)):
        if isinstance(node, ast.Attribute) and node.attr == "session_state":
            offenders.append("attributo session_state")
        elif isinstance(node, ast.Name) and node.id == "session_state":
            offenders.append("nome session_state")
        elif isinstance(node, (ast.Import, ast.ImportFrom)) and any(
            "session_state" in alias.name for alias in node.names
        ):
            offenders.append("import di session_state")
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and "session_state" in node.value
        ):
            offenders.append(f"testo {node.value!r}")
    assert not offenders, f"la pagina usa session_state: {offenders}"


def test_la_pagina_passa_a_dashboard_uno_state_che_e_una_funzione():
    tree = parse(PAGE)
    calls = calls_named(tree, "dashboard")
    assert len(calls) == 1, f"attesa una chiamata a dashboard, trovate {len(calls)}"
    state = keyword(calls[0], "state")
    assert state is not None, "dashboard(...) non riceve state="
    assert not isinstance(state, (ast.Constant, ast.IfExp)), (
        "state deve essere una funzione, non una stringa o un'espressione condizionale"
    )
    if isinstance(state, ast.Lambda):
        function = state
    else:
        assert isinstance(state, ast.Name), f"state non e' un nome di funzione: {ast.dump(state)}"
        defined = [
            n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == state.id
        ]
        assert len(defined) == 1, f"state={state.id}: nessuna funzione definita nel modulo"
        function = defined[0]
    assert len(function.args.args) == 1, "la funzione di stato riceve un solo argomento (ctx)"


def test_una_categoria_con_una_ricerca_incoerente_mostra_lo_stato_vuoto():
    at = open_page()
    category_select(at).select("Notizie").run()
    assert not at.exception, at.exception
    search_input(at).input("borsa").run()  # la borsa da viaggio e' una Guida, non una Notizia
    assert not at.exception, at.exception
    assert has_key(at, EMPTY_STATE), "manca lo stato vuoto ds-state-empty-demo_dash__state"
    assert keys_with_prefix(at, "ds-kpi-") == []
    assert keys_with_prefix(at, "ds-table-") == []
    assert len(at.metric) == 0
    assert has_key(at, PERIOD) and has_key(at, FILTERS) and has_key(at, SOURCE)


def test_una_categoria_con_una_ricerca_coerente_lascia_il_contenuto():
    at = open_page()
    category_select(at).select("Notizie").run()
    assert not at.exception, at.exception
    assert not has_key(at, EMPTY_STATE)
    assert len(keys_with_prefix(at, "ds-kpi-")) >= 3
    search_input(at).input("saldi").run()  # "Guida ai saldi di fine stagione" e' una Notizia
    assert not at.exception, at.exception
    assert not has_key(at, EMPTY_STATE)
    assert len(keys_with_prefix(at, "ds-kpi-")) >= 3
    assert keys_with_prefix(at, "ds-table-")
