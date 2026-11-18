"""Test del colore dei testi e delle linee dei grafici nel tema scuro (fase rossa).

Difetto verificato nel browser: i layer di testo disegnati dal grafico (etichette
dirette delle barre, nome della serie a fine linea, testo delle annotazioni) e la
linea verticale delle annotazioni (mark `rule`) non hanno un colore proprio e
Vega-Lite li disegna in nero: su sfondo scuro spariscono (Streamlit colora solo
assi, titoli e legende).

Comportamento voluto
--------------------
- ogni layer foglia con mark `text` SENZA colore per campo (etichette dirette
  delle barre, testo delle annotazioni) ha un colore dato da un'espressione Vega
  che sceglie il colore a contrasto con lo sfondo del tema, con il segnale
  predefinito `background` e i nomi `black`/`white`, per esempio
  `contrast(background, 'black') > contrast(background, 'white') ? 'black' : 'white'`;
- il layer `rule` delle annotazioni ha lo stesso tipo di espressione;
- i testi che hanno gia' un colore per campo (nome della serie a fine linea)
  restano per campo; la band `rect` resta senza espressione di colore;
- nello spec nessun esadecimale `#RRGGBB`, e i nomi di colore sono solo
  `black` e `white`;
- l'espressione e' una sola costante nel modulo: in `datakit/charts.py` la
  stringa `contrast(background` compare una volta.

Il colore puo' stare nel mark (`color`/`fill`/`stroke`) o nell'encoding, come
`{"expr": ...}` o `{"value": {"expr": ...}}`: si accettano le forme equivalenti
che Altair 6 produce. Come in `test_datakit_charts.py`, lo script di prova
intercetta `st.altair_chart` e il test legge `chart.to_dict()`.
"""

import json
import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

CHARTS_SOURCE = Path(__file__).resolve().parent.parent / "datakit" / "charts.py"
HEX_COLOR_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
QUOTED_RE = re.compile(r"'([^']*)'|\"([^\"]*)\"")
WORD_RE = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
ALLOWED_COLOR_NAMES = {"black", "white"}
ALLOWED_IDENTIFIERS = {"contrast", "background"}

PRELUDE = '''
import contextlib
import datetime
import json

import pandas as pd
import streamlit as st

from datakit.charts import bar_chart, line_chart

bars = pd.DataFrame({
    "canale": ["Newsletter", "Social", "Ricerca"],
    "quota": [41.2, 28.5, 12.0],
})
variazioni = pd.DataFrame({
    "canale": ["Newsletter", "Social", "Ricerca", "Referral"],
    "quota": [3.2, -1.1, 0.5, -2.0],
})
giorni = pd.to_datetime(["2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04"])
linea = pd.DataFrame({"giorno": giorni, "utenti": [1200.0, 1350.4, 1100.0, 1500.2]})
categorie = pd.DataFrame({"giorno": ["Gen", "Feb", "Mar"], "utenti": [10.0, 12.0, 9.0]})
multi = pd.DataFrame({
    "giorno": list(giorni) * 3,
    "canale": ["Newsletter"] * 4 + ["Social"] * 4 + ["Ricerca"] * 4,
    "utenti": [120.0, 135.0, 110.0, 150.0, 80.0, 95.0, 90.0, 100.0, 200.0, 190.0, 210.0, 205.0],
})


@contextlib.contextmanager
def capture():
    calls = []
    real = st.altair_chart

    def fake(*args, **kwargs):
        chart = args[0] if args else kwargs.get("altair_chart")
        calls.append(chart)
        return real(*args, **kwargs)

    st.altair_chart = fake
    try:
        yield calls
    finally:
        st.altair_chart = real


def emit(calls):
    st.text("CAP=" + json.dumps([chart.to_dict() for chart in calls], default=str))
'''


# --------------------------------------------------------------- helper


def build(body):
    inner = textwrap.indent(textwrap.dedent(body).strip("\n"), "    ")
    return PRELUDE + "\nwith capture() as calls:\n" + inner + "\n    emit(calls)\n"


def spec_of(body):
    at = AppTest.from_string(build(body), default_timeout=20).run()
    assert not at.exception, [e.value for e in at.exception]
    found = [t.value for t in at.text if t.value.startswith("CAP=")]
    assert len(found) == 1, f"attesa una riga CAP=, trovate {len(found)}"
    specs = json.loads(found[0][len("CAP="):])
    assert len(specs) == 1, f"attesa una st.altair_chart, viste {len(specs)}"
    return specs[0]


def BAR(extra="", data="bars"):
    more = f", {extra}" if extra else ""
    return f'bar_chart({data}, category="canale", value="quota", key="t", summary="Quote"{more})'


def LINE(extra="", data="linea"):
    more = f", {extra}" if extra else ""
    return f'line_chart({data}, x="giorno", y="utenti", key="t", summary="Utenti"{more})'


NOTE = 'annotations=[(datetime.date(2026, 11, 3), "Lancio")]'
SERIES = 'series="canale"'


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


@dataclass
class Layer:
    kind: str
    mark: object
    enc: dict
    node: dict = field(repr=False)


def _kind(mark):
    if isinstance(mark, str):
        return mark
    if isinstance(mark, dict):
        return mark.get("type")
    return None


def leaves(spec):
    """Un `Layer` per ogni mark dello spec, con l'encoding ereditato dai genitori."""
    found = []

    def visit(node, enc):
        if not isinstance(node, dict):
            return
        enc = {**enc, **(node.get("encoding") or {})}
        children = None
        for name in ("layer", "concat", "hconcat", "vconcat"):
            if isinstance(node.get(name), list):
                children = node[name]
        if children is not None:
            for child in children:
                visit(child, enc)
        elif "mark" in node:
            found.append(Layer(_kind(node["mark"]), node["mark"], enc, node))

    visit(spec, {})
    return found


def layers_of(spec, kind):
    return [layer for layer in leaves(spec) if layer.kind == kind]


def expr_of(value):
    """La stringa dell'espressione Vega in `{"expr": ...}` o `{"value": {"expr": ...}}`."""
    if isinstance(value, dict):
        if isinstance(value.get("expr"), str):
            return value["expr"]
        inner = value.get("value")
        if isinstance(inner, dict) and isinstance(inner.get("expr"), str):
            return inner["expr"]
    return None


def color_exprs(layer, channels):
    """Le espressioni di colore del layer, nel mark o nell'encoding, sui `channels` dati."""
    sources = [layer.enc]
    if isinstance(layer.mark, dict):
        sources.append(layer.mark)
    found = []
    for source in sources:
        for channel in channels:
            expr = expr_of(source.get(channel))
            if expr is not None:
                found.append(expr)
    return found


def has_field_color(layer):
    color = layer.enc.get("color")
    return isinstance(color, dict) and bool(color.get("field"))


def plain_text_layers(spec):
    """I layer di testo senza colore per campo: etichette delle barre, testo delle annotazioni."""
    return [layer for layer in layers_of(spec, "text") if not has_field_color(layer)]


def assert_contrast_expr(expr):
    for needle in ("background", "contrast(", "black", "white"):
        assert needle in expr, f"nell'espressione di colore manca {needle!r}: {expr!r}"


def all_chart_exprs(spec):
    """Tutte le espressioni di colore dei layer di testo senza campo e dei layer rule."""
    found = []
    for layer in plain_text_layers(spec):
        found += color_exprs(layer, ("color", "fill"))
    for layer in layers_of(spec, "rule"):
        found += color_exprs(layer, ("color", "stroke"))
    return found


# ---------------------------------------------------------------- casi


BAR_CASES = [
    pytest.param(BAR(f"horizontal={h}", data=d), id=f"barre-{'orizzontali' if h else 'verticali'}-{d}")
    for h in (True, False)
    for d in ("bars", "variazioni")
]
# Barre positive e negative insieme danno due layer di testo: entrambi vanno coperti.
LINE_NOTE_CASES = [
    pytest.param(LINE(NOTE), id="linea-senza-series-con-annotations"),
    pytest.param(LINE(f"{SERIES}, {NOTE}", data="multi"), id="linea-con-series-con-annotations"),
    pytest.param(
        LINE('x_type="category", annotations=[("Feb", "Uscita")]', data="categorie"),
        id="linea-categorie-con-annotations",
    ),
    pytest.param(LINE(f"band=(1200, 1400), {NOTE}"), id="linea-con-band-e-annotations"),
]
TEXT_CASES = BAR_CASES + LINE_NOTE_CASES


# ------------------------------------- testi senza colore per campo: espressione


@pytest.mark.parametrize("call", TEXT_CASES)
def test_i_layer_di_testo_senza_colore_per_campo_hanno_un_colore_a_contrasto(call):
    spec = spec_of(call)
    layers = plain_text_layers(spec)
    assert layers, "nessun layer di testo senza colore per campo: niente da verificare"
    for layer in layers:
        exprs = color_exprs(layer, ("color", "fill"))
        assert exprs, (
            f"il layer di testo non ha un colore come espressione (resta nero sul tema scuro): "
            f"mark={layer.mark}, encoding colore={layer.enc.get('color')}"
        )
        for expr in exprs:
            assert_contrast_expr(expr)


def test_le_barre_con_valori_positivi_e_negativi_colorano_entrambi_i_layer_di_testo():
    spec = spec_of(BAR(data="variazioni"))
    layers = plain_text_layers(spec)
    assert len(layers) == 2, f"attesi i due layer di testo (positivi e negativi): {len(layers)}"
    assert all(color_exprs(layer, ("color", "fill")) for layer in layers)


# --------------------------------------------- linea verticale delle annotazioni


@pytest.mark.parametrize("call", LINE_NOTE_CASES)
def test_la_linea_verticale_delle_annotazioni_ha_un_colore_a_contrasto(call):
    rules = layers_of(spec_of(call), "rule")
    assert rules, "nessun layer rule per l'annotazione"
    for layer in rules:
        exprs = color_exprs(layer, ("color", "stroke"))
        assert exprs, (
            f"la linea verticale non ha un colore come espressione (resta nera sul tema scuro): "
            f"mark={layer.mark}, encoding={layer.enc.get('color')}"
        )
        for expr in exprs:
            assert_contrast_expr(expr)


# ------------------------ cio' che non va toccato: campo per la serie, band senza


def test_il_nome_della_serie_a_fine_linea_resta_con_il_colore_per_campo():
    spec = spec_of(LINE(f"{SERIES}, {NOTE}", data="multi"))
    by_field = [layer for layer in layers_of(spec, "text") if has_field_color(layer)]
    assert by_field, "manca il layer di testo con il nome della serie colorato per campo"
    for layer in by_field:
        assert not color_exprs(layer, ("color", "fill", "stroke")), (
            f"il testo della serie non va toccato: {layer.mark}, {layer.enc.get('color')}"
        )
    # Lo stesso grafico, per le annotazioni, ha invece il colore a contrasto.
    assert all_chart_exprs(spec), "le annotazioni non hanno il colore a contrasto"


def test_con_series_senza_annotations_il_nome_della_serie_resta_per_campo_e_non_ci_sono_altri_testi():
    spec = spec_of(LINE(SERIES, data="multi"))
    texts = layers_of(spec, "text")
    assert texts, "manca il layer di testo con il nome della serie"
    assert all(has_field_color(layer) for layer in texts)
    assert not [e for layer in texts for e in color_exprs(layer, ("color", "fill", "stroke"))]
    assert layers_of(spec, "rule") == []


def test_la_band_resta_senza_espressione_di_colore():
    spec = spec_of(LINE(f"band=(1200, 1400), {NOTE}"))
    rects = layers_of(spec, "rect")
    assert rects, "manca il layer rect della band"
    for layer in rects:
        assert not color_exprs(layer, ("color", "fill", "stroke")), (
            f"la band non va toccata: {layer.mark}"
        )
    # Nello stesso grafico, annotazioni e testi hanno invece il colore a contrasto.
    assert all_chart_exprs(spec), "le annotazioni non hanno il colore a contrasto"


# --------------------------------------------- niente esadecimali, solo black/white


@pytest.mark.parametrize("call", TEXT_CASES + [
    pytest.param(BAR("color_by_sign=True", data="variazioni"), id="barre-color-by-sign"),
])
def test_nello_spec_non_ci_sono_esadecimali(call):
    spec = spec_of(call)
    assert all_chart_exprs(spec), "nessun colore a contrasto nello spec: il controllo sarebbe vuoto"
    hexes = [s for s in strings(spec) if HEX_COLOR_RE.search(s)]
    assert not hexes, f"colori esadecimali nello spec: {hexes}"


@pytest.mark.parametrize("call", TEXT_CASES)
def test_i_nomi_di_colore_usati_sono_solo_black_e_white(call):
    exprs = all_chart_exprs(spec_of(call))
    assert exprs, "nessuna espressione di colore nello spec"
    for expr in exprs:
        quoted = {a or b for a, b in QUOTED_RE.findall(expr)}
        assert quoted == ALLOWED_COLOR_NAMES, f"nomi di colore tra apici: {quoted} in {expr!r}"
        outside = set(WORD_RE.findall(QUOTED_RE.sub("", expr)))
        assert outside <= ALLOWED_IDENTIFIERS, (
            f"identificatori inattesi nell'espressione: {outside - ALLOWED_IDENTIFIERS} in {expr!r}"
        )


@pytest.mark.parametrize("call", TEXT_CASES)
def test_nessun_testo_o_regola_usa_un_colore_a_stringa_fissa(call):
    spec = spec_of(call)
    assert all_chart_exprs(spec), "nessuna espressione di colore nello spec"
    for layer in plain_text_layers(spec) + layers_of(spec, "rule"):
        sources = [layer.enc]
        if isinstance(layer.mark, dict):
            sources.append(layer.mark)
        for source in sources:
            for channel in ("color", "fill", "stroke"):
                value = source.get(channel)
                assert not isinstance(value, str), (
                    f"{channel} fisso a stringa nel layer {layer.kind}: {value!r}"
                )
                if isinstance(value, dict) and isinstance(value.get("value"), str):
                    pytest.fail(f"{channel} fisso a stringa nel layer {layer.kind}: {value}")


# ------------------------------------------------- un'unica espressione condivisa


@pytest.mark.parametrize("call", TEXT_CASES)
def test_l_espressione_e_identica_tra_tutti_i_layer(call):
    exprs = all_chart_exprs(spec_of(call))
    assert exprs, "nessuna espressione di colore nello spec"
    assert len(set(exprs)) == 1, f"espressioni diverse tra i layer: {sorted(set(exprs))}"


def test_l_espressione_e_identica_tra_barre_e_linee():
    bar = set(all_chart_exprs(spec_of(BAR(data="variazioni"))))
    line = set(all_chart_exprs(spec_of(LINE(f"{SERIES}, {NOTE}", data="multi"))))
    assert len(bar) == 1 and len(line) == 1, (bar, line)
    assert bar == line, "barre e linee usano espressioni di colore diverse"


def test_nel_sorgente_l_espressione_e_definita_una_volta_e_senza_esadecimali():
    source = CHARTS_SOURCE.read_text(encoding="utf-8")
    # L'espressione contiene `contrast(background` due volte (nero e bianco):
    # una sola definizione significa una sola occorrenza della prima meta'.
    needle = "contrast(background, 'black')"
    assert source.count(needle) == 1, (
        f"attesa una sola definizione di {needle!r} in datakit/charts.py, "
        f"trovate {source.count(needle)}"
    )
    assert not HEX_COLOR_RE.search(source), "esadecimale nel sorgente di datakit/charts.py"
