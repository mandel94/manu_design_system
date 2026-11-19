"""Test di `datakit/kpi.py` (fase rossa): il pezzo `kpi`.

`kpi(label, value, *, key, change=None, change_text=None, reference=None,
good="up", help=None, trend=None, state=None, state_message=None)` e'
costruito su `st.metric`. La variazione ha una direzione del bene: salire e'
bene con `good="up"`, scendere e' bene con `good="down"`. Freccia e colore
sono espliciti (mai solo colore, regola 14): il delta di `st.metric` e'
`change_text` e basta. Il `reference` (es. "sulla settimana precedente") non
sta nel delta, che nelle card strette verrebbe troncato: appare in una
`st.caption` sotto la metrica, dentro lo stesso contenitore, solo se c'e' anche
una variazione e non c'e' uno stato.

Come si legge `st.metric` in AppTest (Streamlit 1.67): `at.metric[i]` espone
`label`, `value`, `delta` e `help`; il colore e la freccia stanno nel proto
(`proto.color` e `proto.direction` sono enum, si traducono con `.Name(...)`).
Il metric non ha chiave: si trova dentro il contenitore `ds-kpi-<key>`.
"""

import textwrap

import pytest
from streamlit.proto.Metric_pb2 import Metric as MetricProto
from streamlit.testing.v1 import AppTest

STATES = ["loading", "empty", "error"]
DEFAULT_ERROR_MESSAGE = "Controlla la connessione e riprova."
DEFAULT_EMPTY_MESSAGE = "Prova a cambiare periodo o a togliere un filtro."


# --------------------------------------------------------------- helper


def run(body):
    """Esegue uno script di prova con gli import di rito e lo restituisce."""
    script = "import streamlit as st\nimport datakit\n" + textwrap.dedent(body)
    return AppTest.from_string(script, default_timeout=15).run()


def result(at):
    vals = [t.value for t in at.text if t.value.startswith("RESULT=")]
    assert len(vals) == 1, f"attesa una riga RESULT=, trovate {vals}"
    return vals[0][len("RESULT="):]


def has_key(at, key):
    try:
        at.get_by_key(key)
    except KeyError:
        return False
    return True


def kpi_script(label="Utenti attivi", value="12.480", **kwargs):
    """Script con una sola chiamata a `datakit.kpi(...)` e gli argomenti dati."""
    args = "".join(f", {name}={val!r}" for name, val in kwargs.items())
    return f"datakit.kpi({label!r}, {value!r}, key='k'{args})"


def one_metric(**kwargs):
    at = run(kpi_script(**kwargs))
    assert not at.exception, at.exception
    assert len(at.metric) == 1, f"attesa una metrica, trovate {len(at.metric)}"
    return at.metric[0]


def color_of(metric):
    return MetricProto.MetricColor.Name(metric.proto.color)


def direction_of(metric):
    return MetricProto.MetricDirection.Name(metric.proto.direction)


def texts_in(node):
    return [
        n.value
        for n in node
        if getattr(n, "type", None) in ("markdown", "caption", "text")
        and isinstance(getattr(n, "value", None), str)
    ]


def captions_in(node):
    return [
        n.value
        for n in node
        if getattr(n, "type", None) == "caption"
        and isinstance(getattr(n, "value", None), str)
    ]


def keys_in(node):
    return {getattr(n, "key", None) for n in node} - {None}


def has_border(node):
    return bool(node.proto.flex_container.border)


def raises_value_error(call):
    at = run(f"""
        try:
            {call}
        except ValueError:
            st.text("RESULT='ValueError'")
    """)
    assert not at.exception, at.exception
    return result(at) == "'ValueError'"


# ----------------------------------------------- 1. etichetta e valore


def test_mostra_etichetta_e_valore():
    metric = one_metric()
    assert metric.label == "Utenti attivi"
    assert metric.value == "12.480"


def test_il_metric_sta_dentro_il_contenitore_ds_kpi():
    at = run(kpi_script())
    assert not at.exception, at.exception
    assert has_key(at, "ds-kpi-k")
    assert len(at.get_by_key("ds-kpi-k").metric) == 1


def test_valore_none_mostra_il_testo_di_mancante_dei_formattatori():
    from datakit import formats

    metric = one_metric(value=None)
    assert metric.value == formats.number(None)
    assert metric.value == "n.d."


def test_help_passa_a_st_metric():
    metric = one_metric(help="Utenti con almeno una sessione")
    assert metric.help == "Utenti con almeno una sessione"


# ------------------------------------------------------------ 2. delta


def test_delta_senza_reference_e_solo_il_testo_della_variazione():
    metric = one_metric(change=3.2, change_text="+3,2%")
    assert metric.delta == "+3,2%"


def test_delta_con_reference_contiene_solo_il_testo_della_variazione():
    # Contratto cambiato: prima il delta era "+3,2% sulla settimana precedente".
    metric = one_metric(
        change=3.2, change_text="+3,2%", reference="sulla settimana precedente"
    )
    assert metric.delta == "+3,2%"


def test_con_reference_il_riferimento_e_una_caption_nel_contenitore():
    at = run(kpi_script(change=3.2, change_text="+3,2%", reference="sulla settimana precedente"))
    assert not at.exception, at.exception
    assert captions_in(at.get_by_key("ds-kpi-k")) == ["sulla settimana precedente"]


def test_la_caption_del_riferimento_viene_dopo_la_metrica():
    at = run(kpi_script(change=3.2, change_text="+3,2%", reference="sulla settimana precedente"))
    assert not at.exception, at.exception
    types = [getattr(n, "type", None) for n in at.get_by_key("ds-kpi-k")]
    assert "metric" in types and "caption" in types, types
    assert types.index("metric") < types.index("caption"), types


def test_senza_reference_non_c_e_nessuna_caption():
    at = run(kpi_script(change=3.2, change_text="+3,2%"))
    assert not at.exception, at.exception
    assert captions_in(at.get_by_key("ds-kpi-k")) == []


def test_reference_vuoto_non_produce_nessuna_caption():
    at = run(kpi_script(change=3.2, change_text="+3,2%", reference=""))
    assert not at.exception, at.exception
    assert captions_in(at.get_by_key("ds-kpi-k")) == []
    assert at.metric[0].delta == "+3,2%"


def test_reference_senza_change_non_produce_nessuna_caption():
    """Il riferimento senza variazione non ha senso: niente caption, niente delta."""
    at = run(kpi_script(reference="sulla settimana precedente"))
    assert not at.exception, at.exception
    assert captions_in(at.get_by_key("ds-kpi-k")) == []
    assert at.metric[0].delta == ""
    assert direction_of(at.metric[0]) == "NONE"


@pytest.mark.parametrize("state", STATES)
def test_con_uno_stato_il_riferimento_non_compare(state):
    at = run(
        kpi_script(
            state=state, change=3.2, change_text="+3,2%", reference="sulla settimana precedente"
        )
    )
    assert not at.exception, at.exception
    assert not any(
        "sulla settimana precedente" in v for v in texts_in(at.get_by_key("ds-kpi-k"))
    )


def test_senza_change_non_c_e_nessun_delta():
    metric = one_metric()
    assert metric.delta == ""
    assert direction_of(metric) == "NONE"


# change, good, colore atteso, direzione attesa
VERSO_DEL_BENE = [
    (3.2, "up", "GREEN", "UP"),      # sale, salire e' bene
    (-3.2, "up", "RED", "DOWN"),     # scende, salire e' bene
    (-3.2, "down", "GREEN", "DOWN"),  # scende, scendere e' bene
    (3.2, "down", "RED", "UP"),      # sale, scendere e' bene
    (0, "up", "GRAY", "NONE"),       # stabile
    (0, "down", "GRAY", "NONE"),     # stabile
]


@pytest.mark.parametrize("change, good, color, direction", VERSO_DEL_BENE)
def test_colore_e_freccia_seguono_il_verso_del_bene(change, good, color, direction):
    metric = one_metric(change=change, change_text="testo", good=good)
    assert color_of(metric) == color
    assert direction_of(metric) == direction


def test_la_freccia_segue_il_segno_anche_se_il_colore_e_rosso():
    """Regola 14: forma e colore dicono cose diverse (verso e giudizio)."""
    metric = one_metric(change=1, change_text="+1", good="down")
    assert direction_of(metric) == "UP"
    assert color_of(metric) == "RED"


def test_good_di_default_e_up():
    metric = one_metric(change=-2, change_text="-2")
    assert color_of(metric) == "RED"
    assert direction_of(metric) == "DOWN"


def test_la_variazione_zero_ha_delta_grigio_senza_freccia_ma_con_testo():
    # Contratto cambiato: prima il delta era "stabile sulla settimana precedente".
    at = run(kpi_script(change=0, change_text="stabile", reference="sulla settimana precedente"))
    assert not at.exception, at.exception
    metric = at.metric[0]
    assert metric.delta == "stabile"
    assert color_of(metric) == "GRAY"
    assert direction_of(metric) == "NONE"
    assert captions_in(at.get_by_key("ds-kpi-k")) == ["sulla settimana precedente"]


# --------------------------------------------------------- 3. ValueError


def test_good_non_valido_solleva_value_error():
    assert raises_value_error(
        "datakit.kpi('A', '1', key='k', change=1, change_text='+1', good='su')"
    )


def test_change_senza_change_text_solleva_value_error():
    assert raises_value_error("datakit.kpi('A', '1', key='k', change=3.2)")


def test_change_zero_senza_change_text_solleva_value_error():
    """Zero e' un valore dato: conta il confronto con None, non la falsita'."""
    assert raises_value_error("datakit.kpi('A', '1', key='k', change=0)")


def test_change_text_senza_change_solleva_value_error():
    assert raises_value_error("datakit.kpi('A', '1', key='k', change_text='+3,2%')")


@pytest.mark.parametrize("state", ["partial", "boh"])
def test_state_non_valido_solleva_value_error(state):
    assert raises_value_error(f"datakit.kpi('A', '1', key='k', state={state!r})")


# ----------------------------------------------------------- 4. trend


def test_trend_mostra_una_sparkline_a_linea():
    metric = one_metric(trend=[1, 2, 3, 5])
    assert list(metric.proto.chart_data) == [1.0, 2.0, 3.0, 5.0]
    assert MetricProto.ChartType.Name(metric.proto.chart_type) == "LINE"


def test_senza_trend_non_c_e_nessun_grafico():
    metric = one_metric()
    assert len(metric.proto.chart_data) == 0


# ------------------------------------------------------------ 5. stati


@pytest.mark.parametrize("state", STATES)
def test_con_uno_stato_non_c_e_il_metric_ma_un_contenitore_con_bordo(state):
    at = run(kpi_script(state=state))
    assert not at.exception, at.exception
    assert len(at.metric) == 0
    assert has_key(at, "ds-kpi-k")
    assert has_border(at.get_by_key("ds-kpi-k"))


@pytest.mark.parametrize("state", STATES)
def test_con_uno_stato_mostra_l_etichetta_e_non_il_valore(state):
    at = run(kpi_script(state=state))
    assert not at.exception, at.exception
    block = at.get_by_key("ds-kpi-k")
    shown = texts_in(block)
    assert any("Utenti attivi" in v for v in shown), shown
    assert not any("12.480" in v for v in shown), shown


@pytest.mark.parametrize("state", STATES)
def test_con_uno_stato_usa_data_state_senza_bordo_e_con_chiave_derivata(state):
    at = run(kpi_script(state=state))
    assert not at.exception, at.exception
    inner_key = f"ds-state-{state}-k__state"
    assert has_key(at, inner_key)
    assert inner_key in keys_in(at.get_by_key("ds-kpi-k"))
    assert not has_border(at.get_by_key(inner_key))


def test_in_stato_di_errore_il_messaggio_di_default_e_quello_di_data_state():
    at = run(kpi_script(state="error"))
    assert not at.exception, at.exception
    assert any(DEFAULT_ERROR_MESSAGE in c for c in captions_in(at.get_by_key("ds-kpi-k")))


def test_in_stato_vuoto_il_messaggio_di_default_e_quello_di_data_state():
    at = run(kpi_script(state="empty"))
    assert not at.exception, at.exception
    assert any(DEFAULT_EMPTY_MESSAGE in c for c in captions_in(at.get_by_key("ds-kpi-k")))


def test_state_message_sostituisce_il_messaggio_di_default():
    at = run(kpi_script(state="error", state_message="Fonte non raggiungibile."))
    assert not at.exception, at.exception
    shown = captions_in(at.get_by_key("ds-kpi-k"))
    assert any("Fonte non raggiungibile." in c for c in shown), shown
    assert not any(DEFAULT_ERROR_MESSAGE in c for c in shown), shown


def test_con_uno_stato_variazione_e_trend_vengono_ignorati_senza_errori():
    at = run(
        kpi_script(
            state="error", change=3.2, change_text="+3,2%", reference="sulla settimana precedente",
            trend=[1, 2, 3],
        )
    )
    assert not at.exception, at.exception
    assert len(at.metric) == 0
    assert not any("+3,2%" in v for v in texts_in(at.get_by_key("ds-kpi-k")))


def test_piu_kpi_con_chiavi_diverse_convivono():
    at = run("""
        datakit.kpi("Utenti attivi", "12.480", key="a", change=3.2, change_text="+3,2%")
        datakit.kpi("Engagement", "41,2%", key="b", change=-1.1, change_text="-1,1 pt")
        datakit.kpi("Durata media", "1:48 min", key="c", state="loading")
    """)
    assert not at.exception, at.exception
    assert len(at.metric) == 2
    assert [m.label for m in at.metric] == ["Utenti attivi", "Engagement"]
    for key in ("a", "b", "c"):
        assert has_key(at, f"ds-kpi-{key}")
