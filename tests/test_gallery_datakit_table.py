"""Test della pagina Tabelle e grafici della galleria, fetta tabella (fase rossa).

Descrivono il comportamento voluto di `gallery/app_pages/data_views.py`, pagina
che segue "Filtri e periodo" (`data_filters.py`). In questa fetta mostra solo la
tabella; le sezioni dei grafici le riempie la fetta dei grafici, quindi qui si
controlla soltanto che i loro sottotitoli esistano come chiavi di testo.

La voce di navigazione si registra in `gallery/app.py` con titolo
`t("title.nav_data_views")` ("Tabelle e grafici") e icona
`:material/table_chart:`.

Chiavi di testo richieste in `gallery/texts.py`: `title.nav_data_views`,
`title.data_views_page` (titolo pagina), `body.data_views_intro`
(introduzione) e i sottotitoli `title.data_table`, `title.data_chart_line`,
`title.data_chart_bar`.

Contenuto della fetta tabella: una `data_table` di 6-8 righe di articoli
(titolo, categoria, utenti attivi, engagement %, durata in secondi, variazione
%, segnale con regole) con `download_label`; una seconda tabella con
`state="loading"`; una terza vuota (DataFrame senza righe).

I test della pagina non dipendono dal contenuto di `data_filters.py`: della
pagina dei filtri si usa solo il percorso, se e' registrata.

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
PAGE = GALLERY / "app_pages" / "data_views.py"
PAGE_PATH = "app_pages/data_views.py"
PAGE_FILTERS_PATH = "app_pages/data_filters.py"
PAGE_DATA_PATH = "app_pages/data.py"

CHART_SUBHEADER_KEYS = ["title.data_chart_line", "title.data_chart_bar"]
TEXT_KEYS = [
    "title.nav_data_views",
    "title.data_views_page",
    "body.data_views_intro",
    "title.data_table",
    *CHART_SUBHEADER_KEYS,
]
APOSTROPHE_RE = re.compile(r"[A-Za-zàèéìòù]'(?=\s|$|[.,;:!?])")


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
    """Avvia l'app e passa alla pagina `app_pages/data_views.py`."""
    at = open_app()
    at.switch_page(PAGE_PATH).run()
    assert not at.exception, at.exception
    return at


def walk(node):
    """Tutti i discendenti di un nodo dell'albero di AppTest."""
    for child in getattr(node, "children", {}).values():
        yield child
        yield from walk(child)


def keys_with_prefix(at, prefix):
    return [
        n.key[len(prefix):]
        for n in walk(at.main)
        if isinstance(getattr(n, "key", None), str) and n.key.startswith(prefix)
    ]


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
    assert t(key).strip(), key


def test_la_voce_di_navigazione_si_chiama_tabelle_e_grafici():
    assert t("title.nav_data_views") == "Tabelle e grafici"


def test_il_file_della_pagina_esiste():
    assert PAGE.is_file(), "manca gallery/app_pages/data_views.py"


def test_app_registra_la_pagina_nei_percorsi():
    assert PAGE_PATH in registered_paths()


def test_la_pagina_segue_i_filtri_o_almeno_la_pagina_dati():
    paths = registered_paths()
    assert PAGE_PATH in paths, "la pagina Tabelle e grafici non e' registrata"
    if PAGE_FILTERS_PATH in paths:
        assert paths.index(PAGE_PATH) == paths.index(PAGE_FILTERS_PATH) + 1, paths
    else:
        assert PAGE_DATA_PATH in paths, "la pagina Dati non e' registrata"
        assert paths.index(PAGE_PATH) > paths.index(PAGE_DATA_PATH), paths


def test_app_registra_la_pagina_con_titolo_da_t_e_icona():
    registered = [
        p for p in page_calls(parse(APP))
        if p.args and isinstance(p.args[0], ast.Constant) and p.args[0].value == PAGE_PATH
    ]
    assert len(registered) == 1, "gallery/app.py non registra app_pages/data_views.py"
    kwargs = {kw.arg: kw.value for kw in registered[0].keywords}
    title = kwargs.get("title")
    assert (
        isinstance(title, ast.Call)
        and call_name(title) == "t"
        and title.args
        and isinstance(title.args[0], ast.Constant)
        and title.args[0].value == "title.nav_data_views"
    ), "il titolo della voce deve essere t('title.nav_data_views')"
    icon = kwargs.get("icon")
    assert isinstance(icon, ast.Constant) and icon.value == ":material/table_chart:"


# ----------------------------------------------- 2. esecuzione con AppTest


def test_la_pagina_si_renderizza_senza_eccezioni():
    at = open_page()
    assert not at.exception


def test_il_titolo_della_pagina_viene_da_t():
    at = open_page()
    assert [x.value for x in at.title] == [t("title.data_views_page")]


def test_il_sottotitolo_della_tabella_compare():
    at = open_page()
    assert t("title.data_table") in [s.value for s in at.subheader]


def test_l_introduzione_viene_da_t():
    at = open_page()
    intro = t("body.data_views_intro")
    values = [m.value for m in at.markdown] + [c.value for c in at.caption]
    assert intro in values, "il testo body.data_views_intro non compare nella pagina"


# ------------------------------------------------------------ 3. la tabella


def test_la_pagina_mostra_almeno_tre_tabelle():
    at = open_page()
    found = keys_with_prefix(at, "ds-table-")
    assert len(found) >= 3, f"trovati {len(found)} contenitori ds-table-*: {found}"


def test_le_chiavi_delle_tabelle_sono_diverse():
    at = open_page()
    found = keys_with_prefix(at, "ds-table-")
    assert len(found) == len(set(found)), found


def test_la_tabella_di_esempio_ha_da_sei_a_otto_righe_e_almeno_sei_colonne():
    at = open_page()
    assert len(at.dataframe) >= 1, "nessuna st.dataframe nella pagina"
    value = at.dataframe[0].value
    assert 6 <= len(value) <= 8, f"righe di esempio: {len(value)}"
    assert value.shape[1] >= 6, f"colonne: {value.shape[1]}"


def test_c_e_il_pulsante_di_download_del_csv():
    at = open_page()
    assert len(at.download_button) >= 1, "nessun pulsante di download"
    assert all(b.label.strip() for b in at.download_button)


def test_il_pulsante_di_download_sta_in_una_tabella():
    at = open_page()
    inside = [
        n for n in walk(at.main)
        if isinstance(getattr(n, "key", None), str)
        and n.key.startswith("ds-table-")
        and any(getattr(c, "type", None) == "download_button" for c in n)
    ]
    assert inside, "il pulsante di download non e' dentro un contenitore ds-table-*"


def test_c_e_la_tabella_in_caricamento():
    at = open_page()
    assert keys_with_prefix(at, "ds-state-loading-"), "nessun contenitore ds-state-loading-*"


def test_c_e_la_tabella_vuota():
    at = open_page()
    assert keys_with_prefix(at, "ds-state-empty-"), "nessun contenitore ds-state-empty-*"


def test_gli_stati_stanno_dentro_i_contenitori_delle_tabelle():
    at = open_page()
    holders = {}
    for node in walk(at.main):
        key = getattr(node, "key", None)
        if isinstance(key, str) and key.startswith("ds-table-"):
            inner = [getattr(c, "key", None) for c in node]
            holders[key] = inner
    loading = [k for k, inner in holders.items() if any(
        isinstance(i, str) and i.startswith("ds-state-loading-") for i in inner)]
    empty = [k for k, inner in holders.items() if any(
        isinstance(i, str) and i.startswith("ds-state-empty-") for i in inner)]
    assert loading, "lo stato di caricamento non e' dentro una tabella"
    assert empty, "lo stato vuoto non e' dentro una tabella"


# --------------------------------------------------- 4. analisi statica


def test_la_pagina_chiama_data_table_almeno_tre_volte():
    assert len(calls_named(parse(PAGE), "data_table")) >= 3


def test_una_tabella_ha_il_pulsante_di_download():
    tables = calls_named(parse(PAGE), "data_table")
    assert any(keyword(c, "download_label") is not None for c in tables), (
        "nessuna data_table con download_label"
    )


def test_una_tabella_e_in_caricamento():
    tables = calls_named(parse(PAGE), "data_table")
    loading = [
        c for c in tables
        if isinstance(keyword(c, "state"), ast.Constant) and keyword(c, "state").value == "loading"
    ]
    assert loading, 'nessuna data_table con state="loading"'


def test_la_pagina_ha_una_colonna_segnale_con_almeno_due_regole():
    tree = parse(PAGE)
    signal_columns = []
    for call in calls_named(tree, "Column"):
        kind = keyword(call, "kind")
        if kind is None and len(call.args) >= 3:
            kind = call.args[2]
        if isinstance(kind, ast.Constant) and kind.value == "signal":
            signal_columns.append(call)
    assert signal_columns, "nessuna Column di kind signal"
    assert len(calls_named(tree, "Rule")) >= 2, "servono almeno due Rule"


def test_la_pagina_ha_colonne_numeriche_e_una_di_durata():
    kinds = set()
    for call in calls_named(parse(PAGE), "Column"):
        kind = keyword(call, "kind")
        if kind is None and len(call.args) >= 3:
            kind = call.args[2]
        if isinstance(kind, ast.Constant):
            kinds.add(kind.value)
    assert {"number", "percent", "duration", "delta"} <= kinds, kinds


def test_la_pagina_legge_titoli_e_sottotitoli_con_t():
    tree = parse(PAGE)
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and call_name(node) in {"title", "header", "subheader"}:
            first = node.args[0] if node.args else None
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                offenders.append((node.lineno, first.value))
    assert not offenders, f"titoli letterali invece di t(...): {offenders}"
    assert "t" in [call_name(n) for n in ast.walk(tree) if isinstance(n, ast.Call)]


def test_nessun_apostrofo_al_posto_dell_accento_nel_file_della_pagina():
    offenders = []
    for node in ast.walk(parse(PAGE)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for m in APOSTROPHE_RE.finditer(node.value):
                start = max(0, m.start() - 15)
                offenders.append(node.value[start:m.end() + 5])
    assert not offenders, offenders


def test_nessun_apostrofo_al_posto_dell_accento_nei_testi_nuovi():
    offenders = {k: t(k) for k in TEXT_KEYS if APOSTROPHE_RE.search(t(k))}
    assert not offenders, offenders
