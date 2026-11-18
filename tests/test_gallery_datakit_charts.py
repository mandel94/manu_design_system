"""Test della pagina Tabelle e grafici della galleria, fetta grafici (fase rossa).

Descrivono il comportamento voluto di `gallery/app_pages/data_views.py` dopo
che la fetta dei grafici ha esteso la pagina (la fetta tabella e' coperta da
`test_gallery_datakit_table.py`). Dopo la sezione `t("title.data_table")` la
pagina mostra, nell'ordine, `t("title.data_chart_line")` (grafici a linee) e
`t("title.data_chart_bar")` (grafici a barre).

Contenuto atteso: almeno due `line_chart` (chiavi che iniziano per `line-`,
cioe' contenitori `ds-chart-line-*`) e due `bar_chart` (`bar-`, cioe'
`ds-chart-bar-*`); tra le linee una con `series` (almeno 2 serie) e una senza,
una con `reverse_y=True` (classifica), una con `band` o `annotations`; tra le
barre una orizzontale e una con `color_by_sign=True`. Ogni grafico ha il
`summary` (una caption nel suo contenitore) e il testo viene sempre da `t(...)`.

Come si leggono i grafici nella pagina (scelta documentata)
-----------------------------------------------------------
`AppTest.from_file` esegue la pagina nello stesso processo del test, e il
modulo `streamlit` e' lo stesso: quindi basta sostituire `streamlit.altair_chart`
con un involucro (fixture `recorded`, via `monkeypatch`) prima di aprire la
pagina. L'involucro registra `chart.to_dict()` e poi chiama la funzione vera,
cosi' il rendering resta provato. Il registro si svuota subito prima di
`switch_page`, per tenere solo i grafici della pagina. In piu' si controllano
i contenitori `ds-chart-*` e le caption con `at.main`, e il sorgente con `ast`.

Il modulo `gallery.texts` si importa dentro i test (non a livello di file)
cosi' ogni test fallisce da solo se la funzionalita' manca.
"""

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "gallery"
APP = GALLERY / "app.py"
PAGE = GALLERY / "app_pages" / "data_views.py"
PAGE_PATH = "app_pages/data_views.py"

SUBHEADER_KEYS = ["title.data_table", "title.data_chart_line", "title.data_chart_bar"]
APOSTROPHE_RE = re.compile(r"[A-Za-zàèéìòù]'(?=\s|$|[.,;:!?])")


# --------------------------------------------------------------- helper


def t(key):
    from gallery import texts

    return texts.t(key)


@pytest.fixture
def recorded(monkeypatch):
    """Registro dei grafici passati a `st.altair_chart` (spec Vega-Lite e argomenti)."""
    import streamlit as st

    calls = []
    real = st.altair_chart

    def spy(*args, **kwargs):
        chart = args[0] if args else kwargs.get("altair_chart")
        calls.append({"spec": chart.to_dict(), "kwargs": kwargs})
        return real(*args, **kwargs)

    monkeypatch.setattr(st, "altair_chart", spy)
    return calls


def open_app():
    assert APP.is_file(), "manca gallery/app.py"
    at = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not at.exception, at.exception
    return at


def open_page(recorded=None):
    """Avvia l'app e passa alla pagina `app_pages/data_views.py`."""
    at = open_app()
    if recorded is not None:
        recorded.clear()
    at.switch_page(PAGE_PATH).run()
    assert not at.exception, at.exception
    return at


def walk(node):
    """Tutti i discendenti di un nodo dell'albero di AppTest."""
    for child in getattr(node, "children", {}).values():
        yield child
        yield from walk(child)


def chart_containers(at):
    return [
        n for n in walk(at.main)
        if isinstance(getattr(n, "key", None), str) and n.key.startswith("ds-chart-")
    ]


def keys_with_prefix(at, prefix):
    return [
        n.key[len(prefix):]
        for n in walk(at.main)
        if isinstance(getattr(n, "key", None), str) and n.key.startswith(prefix)
    ]


def descendants(node):
    """Discendenti di un contenitore, senza il contenitore stesso."""
    return list(node)[1:]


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


def calls_named(tree, name):
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call) and call_name(n) == name]


def keyword(node, name):
    for kw in node.keywords:
        if kw.arg == name:
            return kw.value
    return None


# ------------------------------------- lettura dello spec (come in test_datakit_charts)


@dataclass
class Layer:
    kind: str
    mark: object
    enc: dict
    rows: list
    transform: list
    node: dict = field(repr=False)


def _kind(mark):
    if isinstance(mark, str):
        return mark
    if isinstance(mark, dict):
        return mark.get("type")
    return None


def _rows(spec, data):
    if not isinstance(data, dict):
        return []
    if isinstance(data.get("values"), list):
        return data["values"]
    if "name" in data:
        return spec.get("datasets", {}).get(data["name"], [])
    return []


def leaves(spec):
    found = []

    def visit(node, enc, data, transform):
        if not isinstance(node, dict):
            return
        enc = {**enc, **(node.get("encoding") or {})}
        data = node.get("data", data)
        transform = transform + list(node.get("transform") or [])
        children = None
        for name in ("layer", "concat", "hconcat", "vconcat"):
            if isinstance(node.get(name), list):
                children = node[name]
        if children is not None:
            for child in children:
                visit(child, enc, data, transform)
        elif "mark" in node:
            found.append(Layer(_kind(node["mark"]), node["mark"], enc, _rows(spec, data), transform, node))

    visit(spec, {}, None, [])
    return found


def layers_of(spec, kind):
    return [layer for layer in leaves(spec) if layer.kind == kind]


def line_specs(recorded):
    return [c["spec"] for c in recorded if layers_of(c["spec"], "line")]


def bar_specs(recorded):
    return [c["spec"] for c in recorded if layers_of(c["spec"], "bar")]


def color_values(layer):
    color = layer.enc.get("color")
    if not (isinstance(color, dict) and color.get("field")):
        return set()
    name = color["field"]
    return {r[name] for r in layer.rows if name in r}


def has_color_field(layer):
    color = layer.enc.get("color")
    return isinstance(color, dict) and bool(color.get("field"))


# ------------------------------------------------------ 1. esecuzione


def test_la_pagina_si_avvia_senza_eccezioni(recorded):
    at = open_page(recorded)
    assert not at.exception


def test_i_sottotitoli_delle_sezioni_ci_sono_nell_ordine_tabella_linee_barre(recorded):
    at = open_page(recorded)
    shown = [s.value for s in at.subheader]
    expected = [t(key) for key in SUBHEADER_KEYS]
    missing = [e for e in expected if e not in shown]
    assert not missing, f"sottotitoli mancanti: {missing}; presenti: {shown}"
    positions = [shown.index(e) for e in expected]
    assert positions == sorted(positions), f"ordine sbagliato: {positions} in {shown}"
    assert len(set(positions)) == len(positions)


# ------------------------------------------------------ 2. contenitori


def test_ci_sono_almeno_due_grafici_a_linee_con_chiave_line(recorded):
    at = open_page(recorded)
    found = keys_with_prefix(at, "ds-chart-line-")
    assert len(found) >= 2, f"contenitori ds-chart-line-*: {found}"


def test_ci_sono_almeno_due_grafici_a_barre_con_chiave_bar(recorded):
    at = open_page(recorded)
    found = keys_with_prefix(at, "ds-chart-bar-")
    assert len(found) >= 2, f"contenitori ds-chart-bar-*: {found}"


def test_le_chiavi_dei_grafici_sono_diverse(recorded):
    at = open_page(recorded)
    found = [n.key for n in chart_containers(at)]
    assert found and len(found) == len(set(found)), found


def test_i_grafici_sono_davvero_mostrati_con_st_altair_chart(recorded):
    open_page(recorded)
    assert len(line_specs(recorded)) >= 2, f"grafici a linee registrati: {len(line_specs(recorded))}"
    assert len(bar_specs(recorded)) >= 2, f"grafici a barre registrati: {len(bar_specs(recorded))}"


def test_i_grafici_usano_il_tema_streamlit(recorded):
    open_page(recorded)
    assert recorded, "nessun grafico registrato"
    for call in recorded:
        assert call["kwargs"].get("theme", "streamlit") == "streamlit", call["kwargs"]


# ------------------------------------------------------ 3. varieta' di grafici


def test_c_e_un_grafico_a_linee_con_serie_e_uno_senza(recorded):
    open_page(recorded)
    lines = [layers_of(spec, "line")[0] for spec in line_specs(recorded)]
    with_series = [l for l in lines if len(color_values(l)) >= 2]
    without = [l for l in lines if not has_color_field(l)]
    assert with_series, "nessun line_chart con series (almeno 2 serie)"
    assert without, "nessun line_chart senza series"


def test_le_serie_hanno_l_etichetta_diretta(recorded):
    open_page(recorded)
    for spec in line_specs(recorded):
        line = layers_of(spec, "line")[0]
        names = color_values(line)
        if len(names) < 2:
            continue
        texts = set()
        for layer in layers_of(spec, "text"):
            name = layer.enc.get("text", {}).get("field")
            texts |= {str(r[name]) for r in layer.rows if name and name in r}
        assert names <= texts, f"serie senza etichetta diretta: {names - texts}"


def test_c_e_un_grafico_a_linee_con_asse_invertito_per_la_classifica(recorded):
    open_page(recorded)
    reversed_ = [
        spec for spec in line_specs(recorded)
        if layers_of(spec, "line")[0].enc.get("y", {}).get("scale", {}).get("reverse") is True
    ]
    assert reversed_, "nessun line_chart con reverse_y=True"


def test_c_e_un_grafico_a_linee_con_fascia_o_annotazioni(recorded):
    open_page(recorded)
    decorated = [
        spec for spec in line_specs(recorded)
        if layers_of(spec, "rect") or layers_of(spec, "rule")
    ]
    assert decorated, "nessun line_chart con band o annotations"


def test_c_e_un_grafico_a_barre_orizzontale(recorded):
    open_page(recorded)
    horizontal = [
        spec for spec in bar_specs(recorded)
        if layers_of(spec, "bar")[0].enc.get("x", {}).get("type") == "quantitative"
    ]
    assert horizontal, "nessun bar_chart orizzontale"


def test_c_e_un_grafico_a_barre_con_colore_per_segno(recorded):
    open_page(recorded)
    signed = [
        spec for spec in bar_specs(recorded)
        if has_color_field(layers_of(spec, "bar")[0])
    ]
    assert signed, "nessun bar_chart con color_by_sign=True"


def test_le_barre_senza_colore_per_segno_hanno_una_sola_tinta(recorded):
    open_page(recorded)
    plain = [spec for spec in bar_specs(recorded) if not has_color_field(layers_of(spec, "bar")[0])]
    assert plain, "nessun bar_chart a una sola tinta"


# ------------------------------------------------------ 4. testo alternativo


def test_ogni_grafico_ha_la_caption_del_summary_nel_suo_contenitore(recorded):
    at = open_page(recorded)
    shown = [
        c for c in chart_containers(at)
        if not any(
            isinstance(getattr(d, "key", None), str) and d.key.startswith("ds-state-")
            for d in descendants(c)
        )
    ]
    assert len(shown) >= 4, f"grafici mostrati: {[c.key for c in shown]}"
    assert len(shown) == len(recorded), (
        f"{len(recorded)} grafici registrati ma {len(shown)} contenitori con il grafico"
    )
    for container in shown:
        inner = descendants(container)
        assert inner and getattr(inner[-1], "type", None) == "caption", (
            f"{container.key}: manca la caption del summary come ultimo elemento"
        )
        assert inner[-1].value.strip(), f"{container.key}: summary vuoto"


def test_i_summary_dei_grafici_sono_tutti_diversi(recorded):
    at = open_page(recorded)
    summaries = []
    for container in chart_containers(at):
        inner = descendants(container)
        if inner and getattr(inner[-1], "type", None) == "caption":
            summaries.append(inner[-1].value)
    assert len(summaries) == len(set(summaries)), summaries


# ------------------------------------------------------ 5. analisi statica


def test_la_pagina_chiama_line_chart_almeno_due_volte():
    assert len(calls_named(parse(PAGE), "line_chart")) >= 2


def test_la_pagina_chiama_bar_chart_almeno_due_volte():
    assert len(calls_named(parse(PAGE), "bar_chart")) >= 2


@pytest.mark.parametrize("name", ["line_chart", "bar_chart"])
def test_ogni_chiamata_ha_summary(name):
    calls = calls_named(parse(PAGE), name)
    assert calls, f"nessuna chiamata a {name}"
    without = [c.lineno for c in calls if keyword(c, "summary") is None]
    assert not without, f"{name} senza summary= alle righe {without}"


@pytest.mark.parametrize("name", ["line_chart", "bar_chart"])
def test_i_summary_passano_da_t_e_non_sono_stringhe_letterali(name):
    calls = calls_named(parse(PAGE), name)
    assert calls, f"nessuna chiamata a {name}"
    offenders = []
    for call in calls:
        value = keyword(call, "summary")
        if value is None:
            continue
        if isinstance(value, ast.Constant):
            offenders.append((call.lineno, value.value))
        elif not any(isinstance(n, ast.Call) and call_name(n) == "t" for n in ast.walk(value)) \
                and not isinstance(value, (ast.Name, ast.Subscript, ast.Attribute)):
            offenders.append((call.lineno, ast.dump(value)))
    assert not offenders, f"summary non letti con t(...): {offenders}"


def test_i_testi_dei_summary_esistono_e_non_hanno_apostrofi():
    keys = []
    for name in ("line_chart", "bar_chart"):
        for call in calls_named(parse(PAGE), name):
            value = keyword(call, "summary")
            if isinstance(value, ast.Call) and call_name(value) == "t" and value.args:
                if isinstance(value.args[0], ast.Constant):
                    keys.append(value.args[0].value)
    assert keys, "nessun summary del tipo t('chiave')"
    for key in keys:
        text = t(key)
        assert text.strip(), key
        assert not APOSTROPHE_RE.search(text), (key, text)


def test_la_pagina_legge_i_sottotitoli_delle_sezioni_con_t():
    tree = parse(PAGE)
    used = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and call_name(node) == "subheader" and node.args:
            first = node.args[0]
            assert not isinstance(first, ast.Constant), f"sottotitolo letterale alla riga {node.lineno}"
            if isinstance(first, ast.Call) and call_name(first) == "t" and first.args:
                if isinstance(first.args[0], ast.Constant):
                    used.add(first.args[0].value)
    assert {"title.data_chart_line", "title.data_chart_bar"} <= used, used


def test_nessun_apostrofo_al_posto_dell_accento_nel_file_della_pagina():
    offenders = []
    for node in ast.walk(parse(PAGE)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for m in APOSTROPHE_RE.finditer(node.value):
                start = max(0, m.start() - 15)
                offenders.append(node.value[start:m.end() + 5])
    assert not offenders, offenders
