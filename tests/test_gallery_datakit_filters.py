"""Test della pagina Filtri e periodo della galleria (fase rossa).

Descrivono il comportamento voluto di `gallery/app_pages/data_filters.py`,
pagina della galleria che segue la pagina Dati: mostra un `period_selector`,
il testo del periodo e del confronto (resi con `datakit.formats.period`), una
`filter_bar` a quattro filtri (ricerca, categoria, selezione multipla,
interruttore) e il risultato, cioe' i valori scelti, in un elemento di testo.

La voce di navigazione si registra in `gallery/app.py` con titolo
`t("title.nav_data_filters")` ("Filtri e periodo") e icona
`:material/tune:`.

Chiavi di testo richieste in `gallery/texts.py`: `title.nav_data_filters`,
`title.data_filters_page` (titolo pagina), `body.data_filters_intro`
(introduzione) e i sottotitoli `title.data_period`, `title.data_filter_bar`,
`title.data_filter_result`.

La pagina usa `date.today()` come "oggi" del selettore di periodo.

Le pagine si provano con `AppTest.from_file` sul punto di ingresso e poi con
`switch_page`. Il modulo `gallery.texts` si importa dentro i test (non a
livello di file) cosi' ogni test fallisce da solo se la funzionalita' manca.
"""

import ast
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "gallery"
APP = GALLERY / "app.py"
PAGE = GALLERY / "app_pages" / "data_filters.py"
PAGE_PATH = "app_pages/data_filters.py"

SUBHEADER_KEYS = ["title.data_period", "title.data_filter_bar", "title.data_filter_result"]
TEXT_KEYS = [
    "title.nav_data_filters",
    "title.data_filters_page",
    "body.data_filters_intro",
    *SUBHEADER_KEYS,
]
TEXT_TYPES = ("markdown", "caption", "text", "subheader", "header", "title", "code")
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
    """Avvia l'app e passa alla pagina `app_pages/data_filters.py`."""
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


def page_texts(at):
    """Tutti i testi visibili nel corpo (anche dentro contenitori e colonne)."""
    return [
        n.value
        for n in walk(at.main)
        if getattr(n, "type", None) in TEXT_TYPES and isinstance(getattr(n, "value", None), str)
    ]


def shown(at):
    return "\n".join(page_texts(at))


def widget_with_key_suffix(widgets, suffix):
    found = [w for w in widgets if isinstance(w.key, str) and w.key.endswith(suffix)]
    assert len(found) == 1, f"attesa una chiave che finisce con {suffix!r}, trovate {len(found)}"
    return found[0]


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


def test_la_voce_di_navigazione_si_chiama_filtri_e_periodo():
    assert t("title.nav_data_filters") == "Filtri e periodo"


def test_il_file_della_pagina_esiste():
    assert PAGE.is_file(), "manca gallery/app_pages/data_filters.py"


def test_app_registra_la_pagina_nei_percorsi():
    assert PAGE_PATH in registered_paths()


def test_la_pagina_segue_la_pagina_dati():
    paths = registered_paths()
    assert "app_pages/data.py" in paths, "la pagina Dati non e' registrata"
    assert PAGE_PATH in paths, "la pagina Filtri e periodo non e' registrata"
    assert paths.index(PAGE_PATH) == paths.index("app_pages/data.py") + 1, paths


def test_app_registra_la_pagina_con_titolo_da_t_e_icona():
    registered = [
        p for p in page_calls(parse(APP))
        if p.args and isinstance(p.args[0], ast.Constant) and p.args[0].value == PAGE_PATH
    ]
    assert len(registered) == 1, "gallery/app.py non registra app_pages/data_filters.py"
    kwargs = {kw.arg: kw.value for kw in registered[0].keywords}
    title = kwargs.get("title")
    assert (
        isinstance(title, ast.Call)
        and call_name(title) == "t"
        and title.args
        and isinstance(title.args[0], ast.Constant)
        and title.args[0].value == "title.nav_data_filters"
    ), "il titolo della voce deve essere t('title.nav_data_filters')"
    icon = kwargs.get("icon")
    assert isinstance(icon, ast.Constant) and icon.value == ":material/tune:"


# ----------------------------------------------- 2. esecuzione con AppTest


def test_la_pagina_si_renderizza_senza_eccezioni():
    at = open_page()
    assert not at.exception


def test_il_titolo_della_pagina_viene_da_t():
    at = open_page()
    assert [x.value for x in at.title] == [t("title.data_filters_page")]


def test_i_tre_sottotitoli_compaiono_nell_ordine_atteso():
    at = open_page()
    expected = [t(k) for k in SUBHEADER_KEYS]
    shown_subheaders = [s.value for s in at.subheader if s.value in expected]
    assert shown_subheaders == expected, [s.value for s in at.subheader]


def test_l_introduzione_viene_da_t():
    at = open_page()
    intro = t("body.data_filters_intro")
    values = [m.value for m in at.markdown] + [c.value for c in at.caption]
    assert intro in values, "il testo body.data_filters_intro non compare nella pagina"


# ---------------------------------------------------------- 3. i pezzi


def test_la_pagina_mostra_il_filtro_periodo():
    at = open_page()
    assert keys_with_prefix(at, "ds-period-"), "nessun contenitore ds-period-*"


def test_la_pagina_mostra_la_barra_dei_filtri():
    at = open_page()
    assert keys_with_prefix(at, "ds-filters-"), "nessun contenitore ds-filters-*"


def test_la_barra_ha_i_quattro_tipi_di_filtro():
    at = open_page()
    assert len(at.text_input) >= 1, "manca la ricerca"
    assert len(at.multiselect) == 1, "manca la selezione multipla"
    assert len(at.checkbox) == 1, "manca l'interruttore"
    category = widget_with_key_suffix(at.selectbox, "__categoria")
    assert category.options[0] == "Tutte"
    assert len(category.options) >= 3


def test_il_selettore_di_periodo_ha_i_due_select_e_nessuna_data_di_default():
    at = open_page()
    preset = widget_with_key_suffix(at.selectbox, "__preset")
    compare = widget_with_key_suffix(at.selectbox, "__compare")
    assert preset.value == "last_7_days"
    assert compare.value == "previous"
    assert len(at.date_input) == 0


# ------------------------------------------------ 4. periodo e confronto


def label(start, end):
    from datakit import formats

    return formats.period(start, end)


def test_la_pagina_mostra_il_periodo_e_il_confronto_di_default():
    at = open_page()
    today = date.today()
    period = label(today - timedelta(days=6), today)
    compare = label(today - timedelta(days=13), today - timedelta(days=7))
    text = shown(at)
    assert period in text, f"manca il periodo {period!r}"
    assert compare in text, f"manca il confronto {compare!r}"


def test_cambiando_il_preset_cambia_il_testo_del_periodo():
    at = open_page()
    today = date.today()
    old_period = label(today - timedelta(days=6), today)
    widget_with_key_suffix(at.selectbox, "__preset").select("last_28_days").run()
    assert not at.exception, at.exception
    new_period = label(today - timedelta(days=27), today)
    new_compare = label(today - timedelta(days=55), today - timedelta(days=28))
    text = shown(at)
    assert new_period in text, f"manca il nuovo periodo {new_period!r}"
    assert new_compare in text, f"manca il nuovo confronto {new_compare!r}"
    assert old_period not in text, "il vecchio periodo e' ancora mostrato"


def test_senza_confronto_il_testo_del_confronto_non_c_e():
    at = open_page()
    today = date.today()
    old_compare = label(today - timedelta(days=13), today - timedelta(days=7))
    widget_with_key_suffix(at.selectbox, "__compare").select("none").run()
    assert not at.exception, at.exception
    assert old_compare not in shown(at)


# ----------------------------------------------------------- 5. risultato


def test_il_risultato_mostra_la_ricerca_scritta():
    at = open_page()
    assert "xyzq" not in shown(at)
    at.text_input[0].input("xyzq").run()
    assert not at.exception, at.exception
    assert "xyzq" in shown(at), "la ricerca non compare nel risultato"


def test_il_risultato_mostra_la_categoria_scelta():
    at = open_page()
    category = widget_with_key_suffix(at.selectbox, "__categoria")
    chosen = category.options[1]
    assert chosen not in shown(at), f"{chosen!r} compare gia' prima di sceglierlo"
    category.select(chosen).run()
    assert not at.exception, at.exception
    assert chosen in shown(at), "la categoria non compare nel risultato"


def test_il_risultato_mostra_la_selezione_multipla():
    at = open_page()
    tags = at.multiselect[0]
    chosen = tags.options[0]
    assert chosen not in shown(at), f"{chosen!r} compare gia' prima di sceglierlo"
    tags.select(chosen).run()
    assert not at.exception, at.exception
    assert chosen in shown(at), "la selezione multipla non compare nel risultato"


def test_il_risultato_cambia_con_l_interruttore():
    at = open_page()
    before = shown(at)
    at.checkbox[0].check().run()
    assert not at.exception, at.exception
    assert shown(at) != before


def test_il_risultato_sta_in_un_testo_o_in_un_codice():
    at = open_page()
    at.text_input[0].input("xyzq").run()
    holders = [
        n for n in walk(at.main)
        if getattr(n, "type", None) in ("text", "code", "markdown", "caption")
        and "xyzq" in str(getattr(n, "value", ""))
    ]
    assert holders, "nessun elemento di testo/codice con il risultato"


# ------------------------------------------------------ 6. analisi statica


def test_la_pagina_usa_i_pezzi_del_datakit():
    names = [call_name(n) for n in ast.walk(parse(PAGE)) if isinstance(n, ast.Call)]
    for piece in ("period_selector", "filter_bar"):
        assert piece in names, f"la pagina non mostra {piece}"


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


def test_la_pagina_ha_i_quattro_filtri_con_i_nomi_attesi():
    kinds = []
    names = []
    for node in ast.walk(parse(PAGE)):
        if isinstance(node, ast.Call) and call_name(node) == "Filter":
            kw = {k.arg: k.value for k in node.keywords}
            first = node.args[0] if node.args else kw.get("name")
            if isinstance(first, ast.Constant):
                names.append(first.value)
            kind = kw.get("kind")
            kinds.append(kind.value if isinstance(kind, ast.Constant) else "select")
    assert sorted(kinds) == ["multiselect", "search", "select", "toggle"], kinds
    assert "categoria" in names, names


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
