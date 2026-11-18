"""Rifinitura di `bar_chart` (fase rossa): spazio per le etichette dirette negative.

Difetto verificato nel browser: in un grafico a barre con valori negativi
(es. `value_format="delta"`, `color_by_sign=True`, valori -11.5, -4.2, 5.3, 9.1,
17.3) l'etichetta della barra negativa, scritta oltre la punta della barra,
finisce sopra i nomi delle categorie perche' il dominio della scala del valore
termina esattamente al minimo: manca lo spazio per l'etichetta.

Come si legge lo spec: stesso approccio di `test_datakit_charts.py` (si
intercetta `st.altair_chart` e si registra `chart.to_dict()` in una riga
`CAP=<json>`), con un attraversamento minimo dello spec per trovare il layer
`bar` e l'encoding del canale quantitativo (il valore) ereditato dai genitori.

Criterio verificabile sullo spec: la scala del valore ha un `domain` esplicito
`[lo, hi]`.
- con valori misti: `lo < min(valori) < 0 < max(valori) < hi` (margine stretto);
- con valori tutti positivi: `lo == 0` (regola 12: le barre partono da zero) e
  `hi > max(valori)`.
Il test di regola 12 (nessun dominio che escluda 0) e' gia' in
`test_datakit_charts.py` e qui non si duplica.
"""

import json
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

PRELUDE = '''
import contextlib
import json

import pandas as pd
import streamlit as st

from datakit.charts import bar_chart

misti = pd.DataFrame({
    "voce": ["Resi", "Sconti", "Newsletter", "Social", "Ricerca"],
    "delta": [-11.5, -4.2, 5.3, 9.1, 17.3],
})
positivi = pd.DataFrame({
    "voce": ["Newsletter", "Social", "Ricerca"],
    "delta": [41.2, 28.5, 12.0],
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

MIXED = [-11.5, -4.2, 5.3, 9.1, 17.3]
POSITIVE = [41.2, 28.5, 12.0]


# --------------------------------------------------------------- helper


def spec_of(call):
    body = "    " + textwrap.dedent(call).strip()
    script = PRELUDE + "\nwith capture() as calls:\n" + body + "\n    emit(calls)\n"
    at = AppTest.from_string(script, default_timeout=20).run()
    assert not at.exception, [e.value for e in at.exception]
    found = [t.value for t in at.text if t.value.startswith("CAP=")]
    assert len(found) == 1, f"attesa una riga CAP=, trovate {len(found)}"
    specs = json.loads(found[0][len("CAP="):])
    assert len(specs) == 1, f"attesa una st.altair_chart, viste {len(specs)}"
    return specs[0]


def bar_encoding(spec):
    """Encoding del primo mark `bar`, con quello dei genitori ereditato."""

    def visit(node, enc):
        if not isinstance(node, dict):
            return None
        enc = {**enc, **(node.get("encoding") or {})}
        mark = node.get("mark")
        kind = mark.get("type") if isinstance(mark, dict) else mark
        if kind == "bar":
            return enc
        for name in ("layer", "concat", "hconcat", "vconcat"):
            for child in node.get(name) or []:
                found = visit(child, enc)
                if found is not None:
                    return found
        return None

    enc = visit(spec, {})
    assert enc is not None, "nessun mark 'bar' nello spec"
    return enc


def value_scale(spec):
    """Scala del canale quantitativo (il valore) del layer delle barre."""
    enc = bar_encoding(spec)
    for channel in ("x", "y"):
        item = enc.get(channel)
        if isinstance(item, dict) and item.get("type") == "quantitative":
            return item.get("scale") or {}
    raise AssertionError(f"nessun canale quantitativo: {enc}")


def explicit_domain(spec):
    domain = value_scale(spec).get("domain")
    assert isinstance(domain, list) and len(domain) == 2, (
        f"la scala del valore deve avere un dominio esplicito [lo, hi] con margine: {value_scale(spec)}"
    )
    assert all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in domain), domain
    return domain


def bar(data, extra=""):
    more = f", {extra}" if extra else ""
    return (
        f'bar_chart({data}, category="voce", value="delta", key="t", '
        f'summary="Variazioni per voce"{more})'
    )


# ------------------------------------------- valori misti: margine ai lati


@pytest.mark.parametrize("horizontal", [True, False])
def test_con_negativi_e_positivi_il_dominio_lascia_margine_oltre_gli_estremi(horizontal):
    spec = spec_of(bar("misti", f'horizontal={horizontal}, value_format="delta", color_by_sign=True'))
    low, high = explicit_domain(spec)
    assert low < min(MIXED), f"manca spazio per l'etichetta negativa: dominio {[low, high]}"
    assert high > max(MIXED), f"manca spazio per l'etichetta positiva: dominio {[low, high]}"


@pytest.mark.parametrize("horizontal", [True, False])
def test_con_negativi_e_positivi_il_dominio_contiene_lo_zero_in_mezzo(horizontal):
    spec = spec_of(bar("misti", f'horizontal={horizontal}, value_format="delta", color_by_sign=True'))
    low, high = explicit_domain(spec)
    assert low < 0 < high, [low, high]


@pytest.mark.parametrize("horizontal", [True, False])
@pytest.mark.parametrize("sort", ["descending", "ascending", "none"])
def test_il_margine_c_e_con_ogni_ordinamento(sort, horizontal):
    spec = spec_of(bar("misti", f'sort="{sort}", horizontal={horizontal}, value_format="delta"'))
    low, high = explicit_domain(spec)
    assert low < min(MIXED) and high > max(MIXED), [low, high]


@pytest.mark.parametrize("horizontal", [True, False])
def test_il_margine_c_e_con_locale_en_e_negativi(horizontal):
    spec = spec_of(
        bar("misti", f'locale="en", horizontal={horizontal}, value_format="delta", color_by_sign=True')
    )
    low, high = explicit_domain(spec)
    assert low < min(MIXED) < 0 < max(MIXED) < high, [low, high]


def test_il_margine_c_e_anche_con_sort_e_locale_en_insieme():
    spec = spec_of(bar("misti", 'sort="ascending", locale="en", value_format="delta"'))
    low, high = explicit_domain(spec)
    assert low < min(MIXED) < 0 < max(MIXED) < high, [low, high]


def test_il_margine_non_e_enorme():
    """Un margine ragionevole: il dominio resta entro il doppio dell'intervallo dei dati."""
    spec = spec_of(bar("misti", 'value_format="delta"'))
    low, high = explicit_domain(spec)
    span = max(MIXED) - min(MIXED)
    assert high - low <= 2 * span, [low, high]


# ------------------------------------- valori tutti positivi: da zero (r. 12)


@pytest.mark.parametrize("horizontal", [True, False])
def test_con_soli_positivi_il_dominio_parte_da_zero_e_lascia_margine_in_alto(horizontal):
    spec = spec_of(bar("positivi", f'horizontal={horizontal}, value_format="percent"'))
    low, high = explicit_domain(spec)
    assert low == 0, f"le barre devono partire da zero: dominio {[low, high]}"
    assert high > max(POSITIVE), f"manca spazio per l'etichetta della barra piu' lunga: {[low, high]}"


@pytest.mark.parametrize("horizontal", [True, False])
@pytest.mark.parametrize("sort", ["descending", "ascending", "none"])
def test_con_soli_positivi_lo_zero_resta_con_ogni_ordinamento(sort, horizontal):
    spec = spec_of(bar("positivi", f'sort="{sort}", horizontal={horizontal}'))
    low, high = explicit_domain(spec)
    assert low == 0 and high > max(POSITIVE), [low, high]


def test_con_soli_positivi_e_locale_en_lo_zero_resta():
    spec = spec_of(bar("positivi", 'locale="en", value_format="percent"'))
    low, high = explicit_domain(spec)
    assert low == 0 and high > max(POSITIVE), [low, high]
