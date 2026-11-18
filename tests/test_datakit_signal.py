"""Test di `datakit/signal.py` (fase rossa): `Rule`, `evaluate`, `signal`.

- `Rule(when, text, tone, icon=None)`: dataclass immutabile; `when` e' un
  callable `valore -> bool`; `tone` in good, bad, warning, info, neutral.
- `evaluate(value, rules, default=None)`: la prima regola vera, altrimenti
  `default`; un TypeError di `when` (es. confronto con None) vale "falsa".
- `signal(value, rules, *, key, default=None)`: mostra `st.badge(text, icon,
  color)` dentro `st.container(key=f"ds-signal-{key}")` e restituisce la regola;
  se nessuna regola vale non mostra nulla (nemmeno il contenitore).

Come si legge un badge in AppTest (Streamlit 1.67): `st.badge` produce un
elemento markdown con corpo `:<colore>-badge[<icona> <testo>]`, quindi si
legge con `at.markdown`.

Nota: `datakit.signal` (la funzione esportata) nasconde il sotto-modulo
omonimo; i test importano il modulo con `from datakit.signal import ...`.
"""

import dataclasses
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

TONES = ["good", "bad", "warning", "info", "neutral"]
# tono -> (icona di default, colore del badge)
TONE_LOOK = {
    "good": (":material/check_circle:", "green"),
    "bad": (":material/cancel:", "red"),
    "warning": (":material/warning:", "orange"),
    "info": (":material/info:", "blue"),
    "neutral": (":material/remove:", "gray"),
}


# --------------------------------------------------------------- helper


def run(body):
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


def markdown_in(node):
    return [
        n.value
        for n in node
        if getattr(n, "type", None) == "markdown"
        and isinstance(getattr(n, "value", None), str)
    ]


def badges(at):
    """Corpi markdown che sono badge colorati (`:colore-badge[...]`)."""
    return [m.value for m in at.markdown if "-badge[" in m.value]


def rule_module():
    from datakit.signal import Rule, evaluate, signal

    return Rule, evaluate, signal


# ------------------------------------------------------------ 1. Rule


def test_rule_e_una_dataclass_con_i_campi_in_ordine():
    Rule, _, _ = rule_module()
    assert dataclasses.is_dataclass(Rule)
    names = [f.name for f in dataclasses.fields(Rule)]
    assert names[:4] == ["when", "text", "tone", "icon"]


def test_rule_si_crea_con_argomenti_posizionali():
    Rule, _, _ = rule_module()

    def piccolo(v):
        return v < 20

    rule = Rule(piccolo, "Campione piccolo", "warning")
    assert rule.when is piccolo
    assert rule.text == "Campione piccolo"
    assert rule.tone == "warning"


def test_rule_con_icona_esplicita_la_conserva():
    Rule, _, _ = rule_module()
    rule = Rule(lambda v: True, "Ok", "good", icon=":material/star:")
    assert rule.icon == ":material/star:"


def test_rule_e_immutabile():
    Rule, _, _ = rule_module()
    rule = Rule(lambda v: True, "Ok", "good")
    with pytest.raises(dataclasses.FrozenInstanceError):
        rule.text = "Altro"


@pytest.mark.parametrize("tone", TONES)
def test_rule_accetta_i_cinque_toni(tone):
    Rule, _, _ = rule_module()
    assert Rule(lambda v: True, "Testo", tone).tone == tone


@pytest.mark.parametrize("tone", ["rosso", "", "GOOD", None])
def test_rule_con_tono_non_valido_solleva_value_error_alla_creazione(tone):
    Rule, _, _ = rule_module()
    with pytest.raises(ValueError):
        Rule(lambda v: True, "Testo", tone)


# --------------------------------------------------------- 2. evaluate


def test_evaluate_restituisce_la_prima_regola_vera():
    Rule, evaluate, _ = rule_module()
    bassa = Rule(lambda v: v < 20, "Campione piccolo", "warning")
    alta = Rule(lambda v: v >= 20, "Campione affidabile", "good")
    assert evaluate(12, [bassa, alta]) is bassa
    assert evaluate(50, [bassa, alta]) is alta


def test_evaluate_rispetta_l_ordine_quando_piu_regole_valgono():
    Rule, evaluate, _ = rule_module()
    prima = Rule(lambda v: v > 0, "Positivo", "good")
    seconda = Rule(lambda v: v > 10, "Molto positivo", "good")
    assert evaluate(50, [prima, seconda]) is prima
    assert evaluate(50, [seconda, prima]) is seconda


def test_evaluate_senza_regole_vere_restituisce_none_di_default():
    Rule, evaluate, _ = rule_module()
    assert evaluate(5, [Rule(lambda v: v > 10, "Alto", "good")]) is None
    assert evaluate(5, []) is None


def test_evaluate_senza_regole_vere_restituisce_il_default_dato():
    Rule, evaluate, _ = rule_module()
    fallback = Rule(lambda v: True, "Nella norma", "neutral")
    assert evaluate(5, [Rule(lambda v: v > 10, "Alto", "good")], default=fallback) is fallback


def test_evaluate_non_usa_il_default_se_una_regola_vale():
    Rule, evaluate, _ = rule_module()
    alta = Rule(lambda v: v > 10, "Alto", "good")
    fallback = Rule(lambda v: True, "Nella norma", "neutral")
    assert evaluate(50, [alta], default=fallback) is alta


def test_evaluate_tratta_un_type_error_come_regola_falsa():
    Rule, evaluate, _ = rule_module()
    confronto = Rule(lambda v: v > 10, "Alto", "good")  # con None: TypeError
    mancante = Rule(lambda v: v is None, "Dato mancante", "info")
    assert evaluate(None, [confronto, mancante]) is mancante


def test_evaluate_con_type_error_e_nessuna_altra_regola_restituisce_none():
    Rule, evaluate, _ = rule_module()
    assert evaluate(None, [Rule(lambda v: v > 10, "Alto", "good")]) is None


def test_evaluate_accetta_una_tupla_di_regole():
    Rule, evaluate, _ = rule_module()
    regola = Rule(lambda v: v == 1, "Uno", "info")
    assert evaluate(1, (regola,)) is regola


# ------------------------------------------------------------ 3. signal


RULES_SCRIPT = """
    rules = [
        datakit.Rule(lambda v: v < 20, "Campione piccolo", "warning"),
        datakit.Rule(lambda v: v >= 20, "Campione affidabile", "good"),
    ]
    rule = datakit.signal({value}, rules, key="s")
    st.text(f"RESULT={{rule.text if rule else None!r}}")
"""


def test_signal_mostra_il_badge_della_regola_che_vale_e_la_restituisce():
    at = run(RULES_SCRIPT.format(value=12))
    assert not at.exception, at.exception
    assert result(at) == "'Campione piccolo'"
    assert badges(at) == [":orange-badge[:material/warning: Campione piccolo]"]


def test_signal_con_un_altro_valore_sceglie_un_altra_regola():
    at = run(RULES_SCRIPT.format(value=50))
    assert not at.exception, at.exception
    assert result(at) == "'Campione affidabile'"
    assert badges(at) == [":green-badge[:material/check_circle: Campione affidabile]"]


def test_signal_mette_il_badge_nel_contenitore_ds_signal_key():
    at = run(RULES_SCRIPT.format(value=12))
    assert not at.exception, at.exception
    assert has_key(at, "ds-signal-s")
    inside = markdown_in(at.get_by_key("ds-signal-s"))
    assert any("Campione piccolo" in v for v in inside), inside


@pytest.mark.parametrize("tone", TONES)
def test_signal_ogni_tono_ha_icona_e_colore_di_default(tone):
    icon, color = TONE_LOOK[tone]
    at = run(f"""
        rule = datakit.Rule(lambda v: True, "Testo", {tone!r})
        datakit.signal(1, [rule], key="s")
    """)
    assert not at.exception, at.exception
    assert badges(at) == [f":{color}-badge[{icon} Testo]"]


def test_signal_l_icona_esplicita_sostituisce_quella_di_default():
    at = run("""
        rule = datakit.Rule(lambda v: True, "Nuovo", "good", icon=":material/star:")
        datakit.signal(1, [rule], key="s")
    """)
    assert not at.exception, at.exception
    assert badges(at) == [":green-badge[:material/star: Nuovo]"]


def test_signal_senza_regole_vere_non_mostra_nulla_nemmeno_il_contenitore():
    at = run("""
        rules = [datakit.Rule(lambda v: v > 100, "Enorme", "good")]
        rule = datakit.signal(5, rules, key="s")
        st.text(f"RESULT={rule!r}")
    """)
    assert not at.exception, at.exception
    assert result(at) == "None"
    assert badges(at) == []
    assert not has_key(at, "ds-signal-s")


def test_signal_con_valore_none_e_confronti_numerici_non_solleva_e_non_mostra_nulla():
    at = run("""
        rules = [datakit.Rule(lambda v: v > 100, "Enorme", "good")]
        rule = datakit.signal(None, rules, key="s")
        st.text(f"RESULT={rule!r}")
    """)
    assert not at.exception, at.exception
    assert result(at) == "None"
    assert not has_key(at, "ds-signal-s")


def test_signal_mostra_la_regola_di_default_quando_nessuna_vale():
    at = run("""
        rules = [datakit.Rule(lambda v: v > 100, "Enorme", "good")]
        fallback = datakit.Rule(lambda v: True, "Nella norma", "neutral")
        rule = datakit.signal(5, rules, key="s", default=fallback)
        st.text(f"RESULT={rule.text!r}")
    """)
    assert not at.exception, at.exception
    assert result(at) == "'Nella norma'"
    assert badges(at) == [":gray-badge[:material/remove: Nella norma]"]
    assert has_key(at, "ds-signal-s")


def test_signal_mostra_un_solo_badge_anche_se_piu_regole_valgono():
    at = run("""
        rules = [
            datakit.Rule(lambda v: v > 0, "Positivo", "good"),
            datakit.Rule(lambda v: v > 10, "Molto positivo", "good"),
        ]
        datakit.signal(50, rules, key="s")
    """)
    assert not at.exception, at.exception
    assert badges(at) == [":green-badge[:material/check_circle: Positivo]"]


def test_signal_non_e_mai_solo_colore_il_testo_c_e_sempre():
    """Regola 14: ogni badge ha icona e testo, qualunque sia il tono."""
    for tone in TONES:
        at = run(f"""
            datakit.signal(
                1, [datakit.Rule(lambda v: True, "Spiegazione", {tone!r})], key="s"
            )
        """)
        assert not at.exception, at.exception
        (body,) = badges(at)
        assert ":material/" in body, body
        assert "Spiegazione" in body, body
