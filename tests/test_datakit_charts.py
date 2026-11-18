"""Test di `bar_chart` e `line_chart` in `datakit/charts.py` (fase rossa), con AppTest.

Due funzioni che mostrano grafici Altair con `st.altair_chart(chart,
theme="streamlit", width="stretch")`, dentro `st.container(key=f"ds-chart-{key}")`:

- `bar_chart(data, *, category, value, key, summary, horizontal=True,
  sort="descending", value_format="number", decimals=None, locale="it",
  color_by_sign=False, height=None, empty_message=None, state=None,
  state_message=None)`
- `line_chart(data, *, x, y, key, summary, series=None, x_type="date",
  value_format="number", decimals=None, locale="it", band=None,
  annotations=(), reverse_y=False, y_zero=False, height=None,
  empty_message=None, state=None, state_message=None)`

Come si legge il grafico (scelta documentata)
---------------------------------------------
AppTest 1.67 non espone gli elementi Vega-Lite con un'API utile, e un test non
puo' leggere il rendering. Come in `test_datakit_table.py` (che intercetta
`st.dataframe`), lo script di prova sostituisce `st.altair_chart` con un
involucro che registra gli argomenti e poi chiama la funzione vera (il
rendering reale con AppTest resta provato). Lo script ripristina sempre la
funzione originale e scrive il registro in un `st.text("CAP=<json>")` che il
test legge. Del grafico si registra `chart.to_dict()` (spec Vega-Lite).

Le asserzioni non dipendono da percorsi rigidi dello spec. Un piccolo
interprete lo attraversa e restituisce i "layer foglia" (un mark con il suo
encoding, ereditato dai genitori, e le sue righe di dati, da `datasets`):

- `bar_layer` / `line_layer` / `layers_of(spec, "text")` cercano per tipo di mark;
- il canale del valore e' quello di tipo `quantitative` (cosi' si riconosce
  l'orientamento senza fissare i nomi dei campi);
- l'ordine delle categorie e' calcolato dal `sort` dell'encoding come lo
  leggerebbe Vega-Lite (assente = alfabetico, `null` = ordine dei dati,
  lista, "-x", "ascending", {"field", "order"});
- i testi mostrati (etichette dirette, tooltip) si leggono dalle righe di dati
  del layer di testo/tooltip, cioe' sono stringhe formattate da Python con
  `datakit.formats`; il numero formattato da Vega (`format`) non e' ammesso.

Il modulo si importa dentro lo script di prova: se manca `datakit/charts.py`
lo script solleva e ogni test fallisce con l'eccezione dello script.
"""

import json
import re
import textwrap
from dataclasses import dataclass, field

import pytest
from streamlit.testing.v1 import AppTest

NBSP = " "
MISSING = object()
HEX_STRING_RE = re.compile(r"^#[0-9A-Fa-f]{3,8}$")

PRELUDE = '''
import contextlib
import datetime
import json

import pandas as pd
import streamlit as st

from datakit import formats
from datakit.charts import bar_chart, line_chart

bars = pd.DataFrame({
    "canale": ["Newsletter", "Social", "Ricerca"],
    "quota": [41.2, 28.5, 12.0],
})
# Ordine dei dati, alfabetico e per valore sono tutti diversi tra loro.
ordine = pd.DataFrame({
    "canale": ["Mela", "Zucca", "Banana", "Kiwi"],
    "quota": [30.0, 10.0, 50.0, 20.0],
})
variazioni = pd.DataFrame({
    "canale": ["Newsletter", "Social", "Ricerca", "Referral"],
    "quota": [3.2, -1.1, 0.5, -2.0],
})
giorni = pd.to_datetime(["2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04"])
linea = pd.DataFrame({"giorno": giorni, "utenti": [1200.0, 1350.4, 1100.0, 1500.2]})
percento = pd.DataFrame({"giorno": giorni, "utenti": [12.5, 13.4, 11.0, 15.2]})
migliaia = pd.DataFrame({"giorno": giorni, "utenti": [1000.0, 2500.0, 3100.0, 4000.0]})
categorie = pd.DataFrame({"giorno": ["Gen", "Feb", "Mar"], "utenti": [10.0, 12.0, 9.0]})
multi = pd.DataFrame({
    "giorno": list(giorni) * 3,
    "canale": ["Newsletter"] * 4 + ["Social"] * 4 + ["Ricerca"] * 4,
    "utenti": [120.0, 135.0, 110.0, 150.0, 80.0, 95.0, 90.0, 100.0, 200.0, 190.0, 210.0, 205.0],
})
con_buco = linea.copy()
con_buco.loc[2, "utenti"] = float("nan")


def many(n):
    return pd.DataFrame({
        "giorno": list(giorni) * n,
        "canale": [f"Serie {i}" for i in range(n) for _ in giorni],
        "utenti": [float(100 + 10 * i + j) for i in range(n) for j in range(len(giorni))],
    })


@contextlib.contextmanager
def capture():
    calls = []
    real = st.altair_chart

    def fake(*args, **kwargs):
        chart = args[0] if args else kwargs.get("altair_chart")
        calls.append((chart, args, kwargs))
        return real(*args, **kwargs)

    st.altair_chart = fake
    try:
        yield calls
    finally:
        st.altair_chart = real


def emit(calls):
    out = []
    for chart, args, kwargs in calls:
        simple = {
            k: v for k, v in kwargs.items()
            if isinstance(v, (str, int, float, bool, type(None)))
        }
        out.append({"spec": chart.to_dict(), "kwargs": simple, "n_args": len(args)})
    st.text("CAP=" + json.dumps(out, default=str))
'''


# --------------------------------------------------------------- helper


def build(body):
    inner = textwrap.indent(textwrap.dedent(body).strip("\n"), "    ")
    return PRELUDE + "\nwith capture() as calls:\n" + inner + "\n    emit(calls)\n"


def run(body):
    return AppTest.from_string(build(body), default_timeout=20).run()


def captured(at):
    assert not at.exception, [e.value for e in at.exception]
    found = [t.value for t in at.text if t.value.startswith("CAP=")]
    assert len(found) == 1, f"attesa una riga CAP=, trovate {len(found)}"
    return json.loads(found[0][len("CAP="):])


def shot(body):
    """Esegue lo script e restituisce (at, registro delle chiamate a st.altair_chart)."""
    at = run(body)
    return at, captured(at)


def only_call(cap):
    assert len(cap) == 1, f"attesa una st.altair_chart, viste {len(cap)}"
    return cap[0]


def spec_of(body):
    _, cap = shot(body)
    return only_call(cap)["spec"]


def has_key(at, key):
    try:
        at.get_by_key(key)
    except KeyError:
        return False
    return True


def types_inside(at, key):
    """Tipi del contenitore e di tutti i suoi discendenti, in ordine di comparsa."""
    return [getattr(n, "type", None) for n in at.get_by_key(key)]


def keys_inside(at, key):
    return [getattr(n, "key", None) for n in at.get_by_key(key)]


def captions(at):
    return [c.value for c in at.caption]


def text_values(at, prefix):
    return [t.value[len(prefix):] for t in at.text if t.value.startswith(prefix)]


def error_of(call):
    """(tipo, messaggio) dell'eccezione sollevata da `call` (una riga), o None."""
    at = run(f"""
        try:
            {call}
        except Exception as exc:
            st.text(f"ERR={{type(exc).__name__}}|{{exc}}")
    """)
    assert not at.exception, [e.value for e in at.exception]
    found = text_values(at, "ERR=")
    if not found:
        return None
    kind, _, message = found[0].partition("|")
    return kind, message


def BAR(extra="", data="bars", key="t", summary="Quote per canale"):
    more = f", {extra}" if extra else ""
    return f'bar_chart({data}, category="canale", value="quota", key="{key}", summary="{summary}"{more})'


def LINE(extra="", data="linea", key="t", summary="Utenti al giorno"):
    more = f", {extra}" if extra else ""
    return f'line_chart({data}, x="giorno", y="utenti", key="{key}", summary="{summary}"{more})'


# ------------------------------------------- lettura dello spec Vega-Lite


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


def numbers(node):
    if isinstance(node, bool):
        return
    if isinstance(node, (int, float)):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from numbers(value)
    elif isinstance(node, list):
        for value in node:
            yield from numbers(value)


def all_dicts(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from all_dicts(value)
    elif isinstance(node, list):
        for value in node:
            yield from all_dicts(value)


def struct_dicts(node):
    """Come `all_dicts`, ma senza entrare nei dati (`data`, `datasets`)."""
    if isinstance(node, dict):
        yield node
        for key, value in node.items():
            if key in ("datasets", "data"):
                continue
            yield from struct_dicts(value)
    elif isinstance(node, list):
        for value in node:
            yield from struct_dicts(value)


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
    """Un `Layer` per ogni mark dello spec, con encoding, dati e trasformazioni ereditati."""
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
            found.append(Layer(
                _kind(node["mark"]), node["mark"], enc, _rows(spec, data), transform, node,
            ))

    visit(spec, {}, None, [])
    return found


def layers_of(spec, kind):
    return [layer for layer in leaves(spec) if layer.kind == kind]


def first_layer(spec, kind):
    found = layers_of(spec, kind)
    assert found, f"nessun mark {kind!r} nello spec (mark presenti: {[l.kind for l in leaves(spec)]})"
    return found[0]


def bar_layer(spec):
    return first_layer(spec, "bar")


def line_layer(spec):
    return first_layer(spec, "line")


def value_channel(layer):
    """"x" o "y": il canale quantitativo del mark bar (da cui l'orientamento)."""
    for channel in ("x", "y"):
        enc = layer.enc.get(channel)
        if isinstance(enc, dict) and enc.get("type") == "quantitative":
            return channel
    raise AssertionError(f"nessun canale quantitativo: {layer.enc}")


def category_channel(layer):
    return "y" if value_channel(layer) == "x" else "x"


def label_texts(layer):
    """Testi che un layer di testo mostra: dal campo `text` sulle sue righe, o letterali."""
    found = set()
    enc = layer.enc.get("text")
    if isinstance(enc, dict):
        name = enc.get("field")
        if name:
            found |= {str(r[name]) for r in layer.rows if r.get(name) is not None}
        for key in ("value", "datum"):
            if isinstance(enc.get(key), str):
                found.add(enc[key])
    if isinstance(layer.mark, dict) and isinstance(layer.mark.get("text"), str):
        found.add(layer.mark["text"])
    for step in layer.transform:
        found |= set(strings(step))
    return found


def all_labels(spec):
    found = set()
    for layer in layers_of(spec, "text"):
        found |= label_texts(layer)
    return found


def tooltip_fields(layer):
    tip = layer.enc.get("tooltip")
    items = tip if isinstance(tip, list) else ([tip] if tip else [])
    return [i["field"] for i in items if isinstance(i, dict) and i.get("field")]


def category_order(layer):
    """Ordine delle categorie (primo = in alto/a sinistra) secondo il `sort` dell'asse."""
    channel = category_channel(layer)
    value = value_channel(layer)
    category_field = layer.enc[channel]["field"]
    value_field = layer.enc[value]["field"]
    data_order = []
    for row in layer.rows:
        if row[category_field] not in data_order:
            data_order.append(row[category_field])
    by_field = lambda name: {r[category_field]: r[name] for r in layer.rows}  # noqa: E731
    sort = layer.enc[channel].get("sort", MISSING)
    if sort is MISSING:
        return sorted(data_order)  # default di Vega-Lite: alfabetico
    if sort is None:
        return data_order
    if isinstance(sort, list):
        return sort
    if isinstance(sort, str):
        if sort in ("ascending", "descending"):
            return sorted(data_order, reverse=sort == "descending")
        name = layer.enc[sort.lstrip("-")]["field"]
        values = by_field(name)
        return sorted(data_order, key=lambda c: values[c], reverse=sort.startswith("-"))
    if isinstance(sort, dict):
        if "field" in sort:
            name = sort["field"]
        elif "encoding" in sort:
            name = layer.enc[sort["encoding"]]["field"]
        else:
            name = value_field
        values = by_field(name)
        return sorted(data_order, key=lambda c: values[c], reverse=sort.get("order") == "descending")
    raise AssertionError(f"sort non interpretabile: {sort!r}")


def heights(spec):
    return [
        d["height"] for d in struct_dicts(spec)
        if isinstance(d.get("height"), (int, float)) and not isinstance(d.get("height"), bool)
    ]


def mentions_date(layer, iso):
    """Il layer nomina la data ISO (stringa, o DateTime con year/month/date)."""
    year, month, day = (int(p) for p in iso.split("-"))
    haystack = [layer.node, layer.rows, layer.enc]
    if any(s.startswith(iso) for s in strings(haystack)):
        return True
    return any(
        d.get("year") == year and d.get("month") in (month, "nov") and d.get("date") == day
        for d in all_dicts(haystack)
    )


# =================================================================== BARRE


# -------------------------------------------------- 1. rendering di base


def test_il_grafico_a_barre_si_renderizza_senza_eccezioni():
    at = run(BAR())
    assert not at.exception, [e.value for e in at.exception]


def test_il_grafico_a_barre_chiama_una_sola_st_altair_chart():
    _, cap = shot(BAR())
    only_call(cap)


def test_il_grafico_usa_il_tema_streamlit_e_la_larghezza_piena():
    _, cap = shot(BAR())
    kwargs = only_call(cap)["kwargs"]
    assert kwargs.get("theme", "streamlit") == "streamlit", kwargs
    assert kwargs.get("width") == "stretch", kwargs
    assert "use_container_width" not in kwargs, "use_container_width e' deprecato"


def test_il_grafico_a_barre_ha_un_mark_bar():
    bar_layer(spec_of(BAR()))


def test_le_barre_non_hanno_colori_esadecimali_nello_spec():
    spec = spec_of(BAR("color_by_sign=True", data="variazioni"))
    assert not [s for s in strings(spec) if HEX_STRING_RE.match(s)]


def test_il_grafico_a_barre_non_modifica_il_dataframe_dell_utente():
    at = run(f"""
        before = bars.copy(deep=True)
        {BAR()}
        st.text(f"SAME={{bars.equals(before) and list(bars.columns) == list(before.columns)}}")
    """)
    assert not at.exception, [e.value for e in at.exception]
    assert text_values(at, "SAME=") == ["True"]


# ---------------------------------------------------------- 2. orientamento


def test_le_barre_sono_orizzontali_di_default():
    layer = bar_layer(spec_of(BAR()))
    assert value_channel(layer) == "x"
    assert layer.enc["y"]["type"] in ("nominal", "ordinal")


def test_horizontal_false_da_barre_verticali():
    layer = bar_layer(spec_of(BAR("horizontal=False")))
    assert value_channel(layer) == "y"
    assert layer.enc["x"]["type"] in ("nominal", "ordinal")


def test_horizontal_true_esplicito_e_come_il_default():
    layer = bar_layer(spec_of(BAR("horizontal=True")))
    assert value_channel(layer) == "x"


# ------------------------------------------------------------ 3. ordinamento


EXPECTED_ORDERS = {
    "descending": ["Banana", "Mela", "Kiwi", "Zucca"],
    "ascending": ["Zucca", "Kiwi", "Mela", "Banana"],
    "none": ["Mela", "Zucca", "Banana", "Kiwi"],
}


@pytest.mark.parametrize("horizontal", [True, False])
@pytest.mark.parametrize("sort", list(EXPECTED_ORDERS))
def test_sort_ordina_le_categorie_sull_asse_delle_categorie(sort, horizontal):
    spec = spec_of(BAR(f'sort="{sort}", horizontal={horizontal}', data="ordine"))
    assert category_order(bar_layer(spec)) == EXPECTED_ORDERS[sort]


def test_senza_sort_l_ordine_e_decrescente_per_valore():
    spec = spec_of(BAR(data="ordine"))
    assert category_order(bar_layer(spec)) == EXPECTED_ORDERS["descending"]


# ------------------------------------------------- 4. regola 12: da zero


def _assert_scale_includes_zero(spec):
    checked = 0
    for node in struct_dicts(spec):
        scale = node.get("scale")
        if not isinstance(scale, dict):
            continue
        checked += 1
        assert scale.get("zero") is not False, f"scala con zero: false: {scale}"
        domain = scale.get("domain")
        if isinstance(domain, list) and len(domain) == 2 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in domain
        ):
            assert min(domain) <= 0 <= max(domain), f"dominio che non include 0: {domain}"
    return checked


@pytest.mark.parametrize("horizontal", [True, False])
@pytest.mark.parametrize("data", ["bars", "variazioni"])
def test_le_barre_partono_da_zero_con_valori_positivi_e_con_negativi(data, horizontal):
    spec = spec_of(BAR(f'horizontal={horizontal}, value_format="number"', data=data))
    bar_layer(spec)
    _assert_scale_includes_zero(spec)


def test_i_valori_negativi_restano_negativi_nei_dati_del_grafico():
    layer = bar_layer(spec_of(BAR(data="variazioni")))
    name = layer.enc[value_channel(layer)]["field"]
    values = sorted(r[name] for r in layer.rows)
    assert values == [-2.0, -1.1, 0.5, 3.2]


# ------------------------------------------------------ 5. etichette dirette


def test_ogni_barra_ha_il_valore_formattato_scritto_accanto_in_it():
    spec = spec_of(BAR('value_format="percent"'))
    assert layers_of(spec, "text"), "manca il layer di testo con le etichette dirette"
    assert {"41,2%", "28,5%", "12,0%"} <= all_labels(spec)


def test_le_etichette_dirette_in_en_usano_il_punto_decimale():
    spec = spec_of(BAR('value_format="percent", locale="en"'))
    assert {"41.2%", "28.5%", "12.0%"} <= all_labels(spec)


def test_il_locale_di_default_e_it():
    default = all_labels(spec_of(BAR('value_format="percent"')))
    explicit = all_labels(spec_of(BAR('value_format="percent", locale="it"')))
    assert default == explicit


def test_decimals_arriva_al_formattatore():
    percent = all_labels(spec_of(BAR('value_format="percent", decimals=0')))
    assert {"41%", "29%", "12%"} <= percent
    number = all_labels(spec_of(BAR('value_format="number", decimals=2')))
    assert {"41,20", "28,50", "12,00"} <= number


def test_decimals_non_rompe_i_formattatori_che_non_lo_accettano():
    at = run(f"""
        {BAR('value_format="compact", decimals=2', key="c")}
        {BAR('value_format="duration", decimals=1', key="d")}
    """)
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("locale", ["it", "en"])
@pytest.mark.parametrize("value_format", ["number", "percent", "delta", "compact", "currency", "duration"])
def test_le_etichette_sono_quelle_del_formattatore_del_datakit(value_format, locale):
    at = run(f"""
        expected = [formats.{value_format}(v, locale="{locale}") for v in bars["quota"]]
        {BAR(f'value_format="{value_format}", locale="{locale}"')}
        st.text("EXPECTED=" + json.dumps(expected))
    """)
    cap = captured(at)
    (expected,) = [json.loads(v) for v in text_values(at, "EXPECTED=")]
    labels = all_labels(only_call(cap)["spec"])
    assert set(expected) <= labels, f"attese {expected}, etichette {sorted(labels)}"


def test_la_valuta_usa_lo_spazio_non_separabile_in_it():
    spec = spec_of(BAR('value_format="currency"'))
    assert f"41,20{NBSP}€" in all_labels(spec)


# --------------------------------------------------------------- 6. colore


def test_senza_color_by_sign_c_e_una_sola_tinta_per_tutte_le_barre():
    for data in ("bars", "variazioni"):
        layer = bar_layer(spec_of(BAR(data=data)))
        color = layer.enc.get("color")
        assert not (isinstance(color, dict) and color.get("field")), (
            f"colore per campo senza color_by_sign: {color}"
        )


def test_color_by_sign_false_esplicito_e_come_il_default():
    layer = bar_layer(spec_of(BAR("color_by_sign=False", data="variazioni")))
    color = layer.enc.get("color")
    assert not (isinstance(color, dict) and color.get("field")), color


def test_color_by_sign_da_due_valori_distinti_a_positive_e_negative():
    layer = bar_layer(spec_of(BAR('color_by_sign=True, value_format="delta"', data="variazioni")))
    color = layer.enc.get("color")
    assert isinstance(color, dict) and color.get("field"), f"nessun campo di colore: {color}"
    color_field = color["field"]
    value_field = layer.enc[value_channel(layer)]["field"]
    if not any(color_field in r for r in layer.rows):
        produced = {step.get("as") for step in layer.transform if isinstance(step, dict)}
        assert color_field in produced, f"il campo di colore {color_field!r} non esiste nei dati"
        return
    positive = {r[color_field] for r in layer.rows if r[value_field] > 0}
    negative = {r[color_field] for r in layer.rows if r[value_field] < 0}
    assert positive and negative
    assert positive.isdisjoint(negative), "positive e negative hanno lo stesso valore di colore"
    assert len(positive | negative) >= 2


def test_con_color_by_sign_il_segno_e_leggibile_nelle_etichette():
    spec = spec_of(BAR('color_by_sign=True, value_format="delta"', data="variazioni"))
    labels = all_labels(spec)
    assert {"+3,2%", "-1,1%", "+0,5%", "-2,0%"} <= labels, sorted(labels)
    assert any(s.startswith("+") for s in labels)
    assert any(s.startswith("-") for s in labels)


# --------------------------------------------------------------- 7. tooltip


@pytest.mark.parametrize("horizontal", [True, False])
def test_il_tooltip_ha_la_categoria_e_il_valore_formattato(horizontal):
    spec = spec_of(BAR(f'value_format="percent", horizontal={horizontal}'))
    formatted = {"41,2%", "28,5%", "12,0%"}
    layer = bar_layer(spec)
    category_field = layer.enc[category_channel(layer)]["field"]
    category_ok = any(category_field in tooltip_fields(l) for l in leaves(spec))
    value_ok = any(
        formatted <= {str(r.get(name)) for r in l.rows}
        for l in leaves(spec)
        for name in tooltip_fields(l)
        if name != category_field
    )
    assert category_ok, "il tooltip non ha il campo della categoria"
    assert value_ok, "il tooltip non ha un campo con il valore formattato"


# ----------------------------------------------- 8. contenitore, chiave, summary


def test_il_grafico_sta_nel_contenitore_ds_chart_key():
    at = run(BAR())
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-chart-t")


def test_la_chiave_cambia_il_nome_del_contenitore():
    at = run(BAR(key="altra"))
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-chart-altra")
    assert not has_key(at, "ds-chart-t")


def test_due_grafici_con_chiavi_diverse_hanno_due_contenitori():
    at = run(f"""
        {BAR(key="a")}
        {BAR(key="b")}
    """)
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-chart-a") and has_key(at, "ds-chart-b")


def test_il_summary_e_una_caption_sotto_il_grafico_dentro_il_contenitore():
    at = run(BAR(summary="Newsletter in testa con il 41,2%"))
    assert not at.exception, [e.value for e in at.exception]
    assert "Newsletter in testa con il 41,2%" in captions(at)
    inside = types_inside(at, "ds-chart-t")
    assert inside[-1] == "caption", inside
    assert len(inside) >= 3 and inside[1] != "caption", f"il grafico deve stare prima: {inside}"


def test_il_summary_cambia_con_il_parametro():
    at = run(BAR(summary="Un altro riassunto"))
    assert "Un altro riassunto" in captions(at)
    assert "Quote per canale" not in captions(at)


# --------------------------------------------------------------- 9. altezza


def test_height_passa_al_grafico():
    assert 240 in heights(spec_of(BAR("height=240")))
    assert 360 in heights(spec_of(BAR("height=360")))


def test_height_passa_anche_con_le_barre_verticali():
    assert 240 in heights(spec_of(BAR("height=240, horizontal=False")))


# ------------------------------------------------------- 10. tabella vuota


EMPTY_BAR = "bars.iloc[0:0]"


def test_il_dataframe_vuoto_non_mostra_il_grafico_ma_lo_stato_vuoto():
    at, cap = shot(BAR(data=EMPTY_BAR))
    assert cap == []
    assert has_key(at, "ds-state-empty-t__state")


def test_lo_stato_vuoto_sta_dentro_il_contenitore_del_grafico():
    at = run(BAR(data=EMPTY_BAR))
    assert not at.exception, [e.value for e in at.exception]
    assert "ds-state-empty-t__state" in keys_inside(at, "ds-chart-t")


def test_il_grafico_vuoto_usa_il_messaggio_di_default_del_kind():
    from datakit.states import DEFAULT_TEXTS

    at = run(BAR(data=EMPTY_BAR))
    assert not at.exception, [e.value for e in at.exception]
    assert DEFAULT_TEXTS["empty"]["message"] in captions(at)


def test_il_grafico_vuoto_usa_empty_message_quando_c_e():
    from datakit.states import DEFAULT_TEXTS

    at = run(BAR('empty_message="Nessun canale per questi filtri"', data=EMPTY_BAR))
    assert not at.exception, [e.value for e in at.exception]
    assert "Nessun canale per questi filtri" in captions(at)
    assert DEFAULT_TEXTS["empty"]["message"] not in captions(at)


def test_con_il_grafico_vuoto_il_summary_non_c_e():
    at = run(BAR(summary="Riassunto che non deve comparire", data=EMPTY_BAR))
    assert not at.exception, [e.value for e in at.exception]
    assert "Riassunto che non deve comparire" not in captions(at)


# ---------------------------------------------------------------- 11. stati


@pytest.mark.parametrize("state", ["loading", "error"])
def test_con_state_mostra_solo_lo_stato_al_posto_del_grafico(state):
    at, cap = shot(BAR(f'state="{state}"'))
    assert cap == []
    assert has_key(at, f"ds-state-{state}-t__state")
    assert f"ds-state-{state}-t__state" in keys_inside(at, "ds-chart-t")


@pytest.mark.parametrize("state", ["loading", "error"])
def test_con_state_il_summary_non_c_e(state):
    at = run(BAR(f'state="{state}"', summary="Riassunto che non deve comparire"))
    assert not at.exception, [e.value for e in at.exception]
    assert "Riassunto che non deve comparire" not in captions(at)


def test_state_loading_usa_il_titolo_di_default():
    from datakit.states import DEFAULT_TEXTS

    at = run(BAR('state="loading"'))
    assert not at.exception, [e.value for e in at.exception]
    title = DEFAULT_TEXTS["loading"]["title"]
    assert any(title in m.value for m in at.markdown), [m.value for m in at.markdown]


def test_state_message_arriva_allo_stato():
    at = run(BAR('state="error", state_message="Il server non risponde"'))
    assert not at.exception, [e.value for e in at.exception]
    assert "Il server non risponde" in captions(at)


def test_senza_state_il_grafico_si_vede_normalmente():
    at, cap = shot(BAR("state=None"))
    only_call(cap)
    for kind in ("loading", "error", "empty"):
        assert not has_key(at, f"ds-state-{kind}-t__state")


# ------------------------------------------------------------ 12. validazione


BAR_ERRORS = [
    pytest.param(
        'bar_chart([{"canale": "a"}], category="canale", value="quota", key="t", summary="x")',
        "TypeError", None, id="dati-non-dataframe",
    ),
    pytest.param(
        'bar_chart(bars, category="inesistente", value="quota", key="t", summary="x")',
        "KeyError", "inesistente", id="categoria-assente",
    ),
    pytest.param(
        'bar_chart(bars, category="canale", value="mancante", key="t", summary="x")',
        "KeyError", "mancante", id="valore-assente",
    ),
    pytest.param(
        'bar_chart(bars, category="canale", value="quota", key="t")',
        "TypeError", "summary", id="summary-obbligatorio",
    ),
    pytest.param(
        'bar_chart(bars, category="canale", value="quota", key="t", summary="")',
        "ValueError", None, id="summary-vuoto",
    ),
    pytest.param(BAR('value_format="boh"'), "ValueError", None, id="value_format-non-valido"),
    pytest.param(BAR('sort="boh"'), "ValueError", None, id="sort-non-valido"),
    pytest.param(BAR('locale="fr"'), "ValueError", None, id="locale-non-valido"),
    pytest.param(BAR('state="boh"'), "ValueError", None, id="state-non-valido"),
    pytest.param(BAR('state="empty"'), "ValueError", None, id="state-empty-non-ammesso"),
    pytest.param(BAR('state="partial"'), "ValueError", None, id="state-partial-non-ammesso"),
]


@pytest.mark.parametrize("call, kind, needle", BAR_ERRORS)
def test_bar_chart_valida_gli_argomenti(call, kind, needle):
    found = error_of(call)
    assert found is not None, "nessuna eccezione"
    assert found[0] == kind, found
    if needle:
        assert needle in found[1], found


def test_value_format_non_valido_elenca_i_valori_ammessi():
    found = error_of(BAR('value_format="boh"'))
    assert found is not None and found[0] == "ValueError", found
    for name in ("number", "percent", "delta", "compact", "currency", "duration"):
        assert name in found[1], found


# ==================================================================== LINEE


# -------------------------------------------------- 13. rendering di base


def test_il_grafico_a_linee_si_renderizza_senza_eccezioni():
    at = run(LINE())
    assert not at.exception, [e.value for e in at.exception]


def test_il_grafico_a_linee_usa_il_tema_streamlit_e_la_larghezza_piena():
    _, cap = shot(LINE())
    kwargs = only_call(cap)["kwargs"]
    assert kwargs.get("theme", "streamlit") == "streamlit", kwargs
    assert kwargs.get("width") == "stretch", kwargs
    assert "use_container_width" not in kwargs


def test_il_grafico_a_linee_ha_un_mark_line_con_i_punti():
    layer = line_layer(spec_of(LINE()))
    assert isinstance(layer.mark, dict) and layer.mark.get("point"), (
        f"il mark line deve avere point=True (marcatori, regola 14): {layer.mark}"
    )


def test_le_linee_non_hanno_colori_esadecimali_nello_spec():
    spec = spec_of(LINE('series="canale", band=(100, 200)', data="multi"))
    assert not [s for s in strings(spec) if HEX_STRING_RE.match(s)]


def test_il_grafico_a_linee_non_modifica_il_dataframe_dell_utente():
    at = run(f"""
        before = multi.copy(deep=True)
        {LINE('series="canale"', data="multi")}
        st.text(f"SAME={{multi.equals(before) and list(multi.columns) == list(before.columns)}}")
    """)
    assert not at.exception, [e.value for e in at.exception]
    assert text_values(at, "SAME=") == ["True"]


# ---------------------------------------------------------------- 14. x_type


def test_x_type_di_default_e_un_asse_temporale():
    assert line_layer(spec_of(LINE())).enc["x"]["type"] == "temporal"


def test_x_type_date_esplicito_e_temporale():
    assert line_layer(spec_of(LINE('x_type="date"'))).enc["x"]["type"] == "temporal"


def test_x_type_category_e_un_asse_ordinale():
    layer = line_layer(spec_of(LINE('x_type="category"', data="categorie")))
    assert layer.enc["x"]["type"] == "ordinal"


def test_x_type_non_valido_solleva_value_error():
    found = error_of(LINE('x_type="boh"'))
    assert found is not None and found[0] == "ValueError", found


# ----------------------------------------------------------------- 15. serie


SERIES_NAMES = {"Newsletter", "Social", "Ricerca"}


def test_senza_series_c_e_una_linea_sola_senza_colore_per_campo():
    layer = line_layer(spec_of(LINE()))
    color = layer.enc.get("color")
    assert not (isinstance(color, dict) and color.get("field")), color


def test_con_series_c_e_un_colore_per_serie():
    layer = line_layer(spec_of(LINE('series="canale"', data="multi")))
    color = layer.enc.get("color")
    assert isinstance(color, dict) and color.get("field"), f"nessun colore per serie: {color}"
    assert {r[color["field"]] for r in layer.rows} == SERIES_NAMES


def test_con_series_i_dati_della_linea_hanno_tutti_i_punti():
    layer = line_layer(spec_of(LINE('series="canale"', data="multi")))
    assert len(layer.rows) == 12


def test_ogni_linea_ha_l_etichetta_diretta_con_il_nome_della_serie():
    spec = spec_of(LINE('series="canale"', data="multi"))
    assert layers_of(spec, "text"), "manca il layer di testo con le etichette dirette"
    assert SERIES_NAMES <= all_labels(spec), sorted(all_labels(spec))


def test_l_etichetta_diretta_sta_alla_fine_della_linea():
    """Con righe statiche il testo sta sull'ultimo punto di ogni serie.

    Se l'etichetta e' ottenuta con una trasformazione (filtro, finestra) la
    posizione non si valuta senza Vega e il layer e' accettato com'e'.
    """
    spec = spec_of(LINE('series="canale"', data="multi"))
    line = line_layer(spec)
    series_field = line.enc["color"]["field"]
    x_line = line.enc["x"]["field"]
    last = {}
    for row in line.rows:
        day = str(row[x_line])[:10]
        last[row[series_field]] = max(day, last.get(row[series_field], ""))
    checked = 0
    for layer in layers_of(spec, "text"):
        name = layer.enc.get("text", {}).get("field")
        if not name or layer.transform:
            continue
        x_text = layer.enc["x"]["field"]
        for row in layer.rows:
            if row.get(name) in last:
                checked += 1
                assert str(row[x_text])[:10] == last[row[name]], (
                    f"l'etichetta di {row[name]!r} non e' sull'ultimo punto: {row}"
                )
    if checked == 0:
        assert any(l.transform for l in layers_of(spec, "text")), (
            "le etichette non hanno righe proprie ne' una trasformazione"
        )


def test_con_sei_serie_il_grafico_si_mostra():
    at, cap = shot(LINE('series="canale"', data="many(6)"))
    only_call(cap)


def test_con_piu_di_sei_serie_solleva_value_error():
    found = error_of(LINE('series="canale"', data="many(7)"))
    assert found is not None, "nessuna eccezione"
    assert found[0] == "ValueError", found


def test_series_assente_dai_dati_solleva_key_error_con_il_nome():
    found = error_of(LINE('series="inesistente"'))
    assert found is not None, "nessuna eccezione"
    assert found[0] == "KeyError", found
    assert "inesistente" in found[1]


# --------------------------------------------------- 16. asse y: scala e formato


def test_y_non_parte_da_zero_di_default():
    layer = line_layer(spec_of(LINE()))
    assert layer.enc["y"].get("scale", {}).get("zero") is False


def test_y_zero_true_forza_lo_zero():
    layer = line_layer(spec_of(LINE("y_zero=True")))
    assert layer.enc["y"].get("scale", {}).get("zero") is True


def test_y_zero_false_esplicito_e_come_il_default():
    layer = line_layer(spec_of(LINE("y_zero=False")))
    assert layer.enc["y"].get("scale", {}).get("zero") is False


def test_reverse_y_inverte_la_scala_y():
    layer = line_layer(spec_of(LINE("reverse_y=True")))
    assert layer.enc["y"].get("scale", {}).get("reverse") is True


def test_reverse_y_di_default_non_inverte():
    layer = line_layer(spec_of(LINE()))
    assert layer.enc["y"].get("scale", {}).get("reverse") is not True


def test_reverse_y_e_y_zero_insieme_si_combinano():
    scale = line_layer(spec_of(LINE("reverse_y=True, y_zero=True"))).enc["y"]["scale"]
    assert scale.get("reverse") is True and scale.get("zero") is True


def _y_axis(spec):
    return [layer.enc["y"].get("axis") for layer in leaves(spec) if isinstance(layer.enc.get("y"), dict)]


def test_le_etichette_dell_asse_y_sono_formattate_e_cambiano_con_la_lingua():
    axis_it = _y_axis(spec_of(LINE('locale="it"', data="migliaia")))
    axis_en = _y_axis(spec_of(LINE('locale="en"', data="migliaia")))
    line_axis = [a for a in axis_it if isinstance(a, dict)]
    assert any(set(a) & {"labelExpr", "format", "values"} for a in line_axis), (
        f"l'asse y non ha etichette formattate (labelExpr, format o values): {axis_it}"
    )
    assert json.dumps(axis_it, sort_keys=True) != json.dumps(axis_en, sort_keys=True), (
        "l'asse y e' uguale in italiano e in inglese"
    )


# ------------------------------------------------------------ 17. fascia


def test_band_aggiunge_un_rettangolo_tra_i_due_valori_sull_asse_y():
    spec = spec_of(LINE("band=(1200, 1400)"))
    rects = layers_of(spec, "rect")
    assert rects, "nessun layer rect per la fascia"
    layer = rects[0]
    assert {"y", "y2"} <= set(layer.enc), f"la fascia deve usare y e y2: {sorted(layer.enc)}"
    found = set(numbers([layer.node, layer.rows, layer.enc]))
    assert 1200 in found and 1400 in found, found


def test_senza_band_non_c_e_nessun_rettangolo():
    assert layers_of(spec_of(LINE()), "rect") == []


def test_con_band_la_linea_resta_con_tutti_i_suoi_punti():
    layer = line_layer(spec_of(LINE("band=(1200, 1400)")))
    assert len(layer.rows) == 4
    assert layer.enc["x"]["type"] == "temporal"


@pytest.mark.parametrize("band", ['("a", 2)', "(5, 1)", '(1, "b")'])
def test_band_non_valida_solleva_value_error(band):
    found = error_of(LINE(f"band={band}"))
    assert found is not None, "nessuna eccezione"
    assert found[0] == "ValueError", found


# ------------------------------------------------------- 18. annotazioni


def test_senza_annotations_non_ci_sono_linee_verticali():
    assert layers_of(spec_of(LINE()), "rule") == []


def test_un_annotazione_ha_la_linea_verticale_e_il_testo():
    spec = spec_of(LINE('annotations=[(datetime.date(2026, 11, 3), "Lancio")]'))
    rules = layers_of(spec, "rule")
    assert rules, "nessun layer rule per l'annotazione"
    assert any(mentions_date(rule, "2026-11-03") for rule in rules), "la regola non e' sulla data"
    assert layers_of(spec, "text"), "nessun layer di testo per l'annotazione"
    assert "Lancio" in all_labels(spec), sorted(all_labels(spec))


def test_piu_annotazioni_hanno_ognuna_il_proprio_testo():
    spec = spec_of(LINE("""annotations=[
        (datetime.date(2026, 11, 2), "Evento A"),
        (datetime.date(2026, 11, 4), "Evento B"),
    ]"""))
    assert {"Evento A", "Evento B"} <= all_labels(spec)
    rules = layers_of(spec, "rule")
    assert any(mentions_date(r, "2026-11-02") for r in rules)
    assert any(mentions_date(r, "2026-11-04") for r in rules)


def test_le_annotazioni_accettano_una_tupla_di_coppie():
    spec = spec_of(LINE('annotations=((datetime.date(2026, 11, 3), "Lancio"),)'))
    assert "Lancio" in all_labels(spec)


def test_annotazione_con_asse_a_categorie():
    spec = spec_of(LINE('x_type="category", annotations=[("Feb", "Uscita")]', data="categorie"))
    assert layers_of(spec, "rule"), "nessun layer rule"
    assert "Uscita" in all_labels(spec)
    rule = layers_of(spec, "rule")[0]
    assert "Feb" in set(strings([rule.node, rule.rows, rule.enc]))


def test_un_testo_di_annotazione_vuoto_solleva_value_error():
    found = error_of(LINE('annotations=[(datetime.date(2026, 11, 3), "")]'))
    assert found is not None, "nessuna eccezione"
    assert found[0] == "ValueError", found


def test_una_stringa_nuda_al_posto_della_sequenza_solleva_type_error():
    found = error_of(LINE('annotations="Lancio"'))
    assert found is not None, "nessuna eccezione"
    assert found[0] == "TypeError", found


# ---------------------------------------------------------------- 19. tooltip


def test_il_tooltip_ha_x_e_valore_formattato():
    spec = spec_of(LINE('value_format="percent"', data="percento"))
    formatted = {"12,5%", "13,4%", "11,0%", "15,2%"}
    x_field = line_layer(spec).enc["x"]["field"]
    assert any(x_field in tooltip_fields(l) for l in leaves(spec)), "il tooltip non ha x"
    assert any(
        formatted <= {str(r.get(name)) for r in l.rows}
        for l in leaves(spec)
        for name in tooltip_fields(l)
        if name != x_field
    ), "il tooltip non ha un campo con il valore formattato"


def test_il_tooltip_ha_anche_la_serie_quando_c_e():
    spec = spec_of(LINE('series="canale"', data="multi"))
    series_field = line_layer(spec).enc["color"]["field"]
    assert any(series_field in tooltip_fields(l) for l in leaves(spec)), "il tooltip non ha la serie"


# -------------------------------------------------------- 20. valori mancanti


def test_un_valore_mancante_non_diventa_zero_e_non_e_interpolato():
    layer = line_layer(spec_of(LINE(data="con_buco")))
    name = layer.enc["y"]["field"]
    present = [r[name] for r in layer.rows if r.get(name) is not None]
    assert 0 not in present and 0.0 not in present, f"un mancante e' diventato 0: {present}"
    assert sorted(present) == [1200.0, 1350.4, 1500.2], present


def test_il_buco_non_impedisce_di_mostrare_il_grafico():
    at, cap = shot(LINE(data="con_buco"))
    only_call(cap)


# ---------------------------------------------- 21. contenitore, chiave, summary


def test_il_grafico_a_linee_sta_nel_contenitore_ds_chart_key():
    at = run(LINE())
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-chart-t")


def test_due_grafici_a_linee_con_chiavi_diverse_hanno_due_contenitori():
    at = run(f"""
        {LINE(key="a")}
        {LINE(key="b")}
    """)
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-chart-a") and has_key(at, "ds-chart-b")


def test_il_summary_delle_linee_e_una_caption_sotto_il_grafico():
    at = run(LINE(summary="Gli utenti salgono dal 1 al 4 novembre"))
    assert not at.exception, [e.value for e in at.exception]
    assert "Gli utenti salgono dal 1 al 4 novembre" in captions(at)
    inside = types_inside(at, "ds-chart-t")
    assert inside[-1] == "caption", inside
    assert len(inside) >= 3 and inside[1] != "caption", inside


def test_height_passa_al_grafico_a_linee():
    assert 240 in heights(spec_of(LINE("height=240")))
    assert 360 in heights(spec_of(LINE('height=360, series="canale"', data="multi")))


def test_height_passa_anche_con_fascia_e_annotazioni():
    spec = spec_of(LINE('height=300, band=(1200, 1400), annotations=[(datetime.date(2026, 11, 3), "Lancio")]'))
    assert 300 in heights(spec)


# --------------------------------------------------- 22. tabella vuota e stati


EMPTY_LINE = "linea.iloc[0:0]"


def test_il_dataframe_vuoto_non_mostra_le_linee_ma_lo_stato_vuoto():
    at, cap = shot(LINE(data=EMPTY_LINE))
    assert cap == []
    assert "ds-state-empty-t__state" in keys_inside(at, "ds-chart-t")


def test_le_linee_vuote_usano_empty_message_e_non_hanno_summary():
    at = run(LINE('empty_message="Nessun dato per il periodo"', data=EMPTY_LINE, summary="Riassunto nascosto"))
    assert not at.exception, [e.value for e in at.exception]
    assert "Nessun dato per il periodo" in captions(at)
    assert "Riassunto nascosto" not in captions(at)


@pytest.mark.parametrize("state", ["loading", "error"])
def test_con_state_le_linee_mostrano_solo_lo_stato(state):
    at, cap = shot(LINE(f'state="{state}", state_message="Messaggio dello stato"', summary="Riassunto nascosto"))
    assert cap == []
    assert f"ds-state-{state}-t__state" in keys_inside(at, "ds-chart-t")
    assert "Messaggio dello stato" in captions(at)
    assert "Riassunto nascosto" not in captions(at)


# ------------------------------------------------------------ 23. etichette


def test_i_numeri_del_tooltip_delle_linee_seguono_la_lingua():
    spec_en = spec_of(LINE('value_format="percent", locale="en"', data="percento"))
    formatted = {"12.5%", "13.4%", "11.0%", "15.2%"}
    assert any(
        formatted <= {str(r.get(name)) for r in l.rows}
        for l in leaves(spec_en)
        for name in tooltip_fields(l)
    ), "il tooltip in inglese non ha i valori con il punto decimale"


# ------------------------------------------------------------ 24. validazione


LINE_ERRORS = [
    pytest.param(
        'line_chart([{"giorno": 1}], x="giorno", y="utenti", key="t", summary="x")',
        "TypeError", None, id="dati-non-dataframe",
    ),
    pytest.param(
        'line_chart(linea, x="inesistente", y="utenti", key="t", summary="x")',
        "KeyError", "inesistente", id="x-assente",
    ),
    pytest.param(
        'line_chart(linea, x="giorno", y="mancante", key="t", summary="x")',
        "KeyError", "mancante", id="y-assente",
    ),
    pytest.param(
        'line_chart(linea, x="giorno", y="utenti", key="t")',
        "TypeError", "summary", id="summary-obbligatorio",
    ),
    pytest.param(
        'line_chart(linea, x="giorno", y="utenti", key="t", summary="")',
        "ValueError", None, id="summary-vuoto",
    ),
    pytest.param(LINE('value_format="boh"'), "ValueError", None, id="value_format-non-valido"),
    pytest.param(LINE('locale="fr"'), "ValueError", None, id="locale-non-valido"),
    pytest.param(LINE('state="boh"'), "ValueError", None, id="state-non-valido"),
    pytest.param(LINE('state="empty"'), "ValueError", None, id="state-empty-non-ammesso"),
    pytest.param(LINE('state="partial"'), "ValueError", None, id="state-partial-non-ammesso"),
]


@pytest.mark.parametrize("call, kind, needle", LINE_ERRORS)
def test_line_chart_valida_gli_argomenti(call, kind, needle):
    found = error_of(call)
    assert found is not None, "nessuna eccezione"
    assert found[0] == kind, found
    if needle:
        assert needle in found[1], found


def test_line_chart_value_format_non_valido_elenca_i_valori_ammessi():
    found = error_of(LINE('value_format="boh"'))
    assert found is not None and found[0] == "ValueError", found
    for name in ("number", "percent", "delta", "compact", "currency", "duration"):
        assert name in found[1], found


@pytest.mark.parametrize("value_format", ["number", "percent", "delta", "compact", "currency", "duration"])
def test_ogni_value_format_ammesso_mostra_il_grafico_a_linee(value_format):
    at, cap = shot(LINE(f'value_format="{value_format}"'))
    only_call(cap)
