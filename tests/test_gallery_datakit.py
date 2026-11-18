"""Test della pagina Dati della galleria (fase rossa).

Descrivono il comportamento voluto di `gallery/app_pages/data.py`, quarta
pagina della galleria: mostra i pezzi del datakit (formattatori, stati dei
dati, KPI, riga di fonte, segnali). La voce di navigazione si registra in
`gallery/app.py` con titolo `t("title.nav_data")` ("Dati") e icona
`:material/bar_chart:`.

Chiavi di testo richieste in `gallery/texts.py`: `title.nav_data`,
`title.data_page` (titolo pagina), `body.data_intro` (introduzione) e i
sottotitoli `title.data_formats`, `title.data_states`, `title.data_kpi`,
`title.data_source`, `title.data_signal`.

Le pagine si provano con `AppTest.from_file` sul punto di ingresso e poi con
`switch_page`. Il modulo `gallery.texts` si importa dentro i test (non a
livello di file) cosi' ogni test fallisce da solo se la funzionalita' manca.
"""

import ast
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "gallery"
APP = GALLERY / "app.py"
PAGE_DATA = GALLERY / "app_pages" / "data.py"

SUBHEADER_KEYS = [
    "title.data_formats",
    "title.data_states",
    "title.data_kpi",
    "title.data_source",
    "title.data_signal",
]
TEXT_KEYS = ["title.nav_data", "title.data_page", "body.data_intro", *SUBHEADER_KEYS]
DATAKIT_PIECES = ["data_state", "kpi", "source_line", "signal"]
TEXT_TYPES = ("markdown", "caption", "text", "subheader", "header", "title", "code")


# --------------------------------------------------------------- helper


def t(key):
    from gallery import texts

    return texts.t(key)


def open_app():
    assert APP.is_file(), "manca gallery/app.py"
    at = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not at.exception, at.exception
    return at


def open_data():
    """Avvia l'app e passa alla pagina `app_pages/data.py`."""
    at = open_app()
    at.switch_page("app_pages/data.py").run()
    assert not at.exception, at.exception
    return at


def keys(at):
    return [
        n.key for n in at.main if isinstance(getattr(n, "key", None), str)
    ]


def keys_with_prefix(at, prefix):
    return [k[len(prefix):] for k in keys(at) if k.startswith(prefix)]


def page_texts(at):
    """Tutti i testi visibili nel corpo: markdown, caption, titoli e metriche."""
    found = []
    for node in at.main:
        kind = getattr(node, "type", None)
        if kind in TEXT_TYPES and isinstance(getattr(node, "value", None), str):
            found.append(node.value)
        elif kind == "metric":
            found.extend([node.label, node.value, node.delta])
    return found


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


# ------------------------------------------------- 1. testi e registrazione


@pytest.mark.parametrize("key", TEXT_KEYS)
def test_le_chiavi_di_testo_della_pagina_dati_esistono(key):
    assert t(key).strip(), key


def test_la_voce_di_navigazione_si_chiama_dati():
    assert t("title.nav_data") == "Dati"


def test_il_file_della_pagina_dati_esiste():
    assert PAGE_DATA.is_file(), "manca gallery/app_pages/data.py"


def test_app_registra_la_pagina_dati_con_titolo_da_t_e_icona():
    pages = page_calls(parse(APP))
    registered = [
        p for p in pages
        if p.args and isinstance(p.args[0], ast.Constant) and p.args[0].value == "app_pages/data.py"
    ]
    assert len(registered) == 1, "gallery/app.py non registra app_pages/data.py"
    page = registered[0]
    kwargs = {kw.arg: kw.value for kw in page.keywords}
    title = kwargs.get("title")
    assert (
        isinstance(title, ast.Call)
        and call_name(title) == "t"
        and title.args
        and isinstance(title.args[0], ast.Constant)
        and title.args[0].value == "title.nav_data"
    ), "il titolo della voce deve essere t('title.nav_data')"
    icon = kwargs.get("icon")
    assert isinstance(icon, ast.Constant) and icon.value == ":material/bar_chart:"


# ----------------------------------------------- 2. esecuzione con AppTest


def test_la_pagina_dati_si_renderizza_senza_eccezioni():
    at = open_data()
    assert not at.exception


def test_il_titolo_della_pagina_dati_viene_da_t():
    at = open_data()
    assert [x.value for x in at.title] == [t("title.data_page")]


def test_i_cinque_sottotitoli_compaiono_nell_ordine_atteso():
    at = open_data()
    expected = [t(k) for k in SUBHEADER_KEYS]
    shown = [s.value for s in at.subheader if s.value in expected]
    assert shown == expected, [s.value for s in at.subheader]


def test_l_introduzione_viene_da_t():
    at = open_data()
    intro = t("body.data_intro")
    values = [m.value for m in at.markdown] + [c.value for c in at.caption]
    assert intro in values, "il testo body.data_intro non compare nella pagina"


# --------------------------------------------------------- 3. i pezzi


def test_la_pagina_mostra_almeno_sei_kpi():
    at = open_data()
    assert len(at.metric) >= 6, f"trovate {len(at.metric)} metriche"


def test_la_pagina_mostra_kpi_con_variazione_buona_e_cattiva():
    """Almeno un delta verde e uno rosso, entrambi con una freccia (regola 14)."""
    from streamlit.proto.Metric_pb2 import Metric as MetricProto

    at = open_data()
    colors = {
        MetricProto.MetricColor.Name(m.proto.color) for m in at.metric if m.delta
    }
    assert {"GREEN", "RED"} <= colors, colors


@pytest.mark.parametrize("kind", ["loading", "empty", "error", "partial"])
def test_la_pagina_mostra_ogni_stato_dei_dati(kind):
    at = open_data()
    assert keys_with_prefix(at, f"ds-state-{kind}-"), f"nessun contenitore ds-state-{kind}-*"


def test_la_pagina_mostra_una_riga_di_fonte():
    at = open_data()
    assert keys_with_prefix(at, "ds-source-"), "nessun contenitore ds-source-*"


def test_la_pagina_mostra_almeno_un_segnale():
    at = open_data()
    assert keys_with_prefix(at, "ds-signal-"), "nessun contenitore ds-signal-*"


def test_la_pagina_mostra_i_numeri_formattati_in_italiano_e_in_inglese():
    at = open_data()
    shown = "\n".join(page_texts(at))
    assert "1.234,56" in shown, "manca il numero in formato italiano"
    assert "1,234.56" in shown, "manca il numero in formato inglese"


# --------------------------------------------------- 4. analisi statica


@pytest.mark.parametrize("piece", DATAKIT_PIECES)
def test_la_pagina_dati_usa_ogni_pezzo_del_datakit(piece):
    names = [call_name(n) for n in ast.walk(parse(PAGE_DATA)) if isinstance(n, ast.Call)]
    assert piece in names, f"la pagina dati non mostra {piece}"


def test_la_pagina_dati_legge_titoli_e_sottotitoli_con_t():
    tree = parse(PAGE_DATA)
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and call_name(node) in {"title", "header", "subheader"}:
            first = node.args[0] if node.args else None
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                offenders.append((node.lineno, first.value))
    assert not offenders, f"titoli letterali invece di t(...): {offenders}"
    assert "t" in [call_name(n) for n in ast.walk(tree) if isinstance(n, ast.Call)]
