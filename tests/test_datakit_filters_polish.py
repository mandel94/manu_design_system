"""Rifinitura di `datakit/filters.py` (fase rossa): segnaposto italiano del multiselect.

Difetto verificato nel browser: il multiselect di `filter_bar` mostra il
segnaposto inglese di Streamlit "Choose options". Voluto: una costante di
modulo `MULTISELECT_PLACEHOLDER` (italiana) usata quando il `Filter` non ha un
proprio `placeholder`; se il `Filter` ne ha uno, vince quello. La costante si
legge a runtime, quindi si puo' sovrascrivere sul modulo.

Come si legge il segnaposto: `st.multiselect` scrive `proto.placeholder`
(vuoto se `None`, e in tal caso il frontend mostra "Choose options"), e
`at.multiselect[0].proto.placeholder` lo espone in AppTest.
"""

import importlib
import re
import textwrap

from streamlit.testing.v1 import AppTest

SCRIPT = """
import streamlit as st
from datakit.filters import Filter, filter_bar

filter_bar("f", [{filter_expr}])
"""
PLAIN = 'Filter("tags", "Etichette", kind="multiselect", options=("nuovo", "saldo"))'
WITH_PLACEHOLDER = (
    'Filter("tags", "Etichette", kind="multiselect", options=("nuovo", "saldo"), placeholder="Scegli")'
)


def filters_module():
    return importlib.import_module("datakit.filters")


def multiselect_placeholder(filter_expr):
    script = textwrap.dedent(SCRIPT).format(filter_expr=filter_expr)
    at = AppTest.from_string(script, default_timeout=15).run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.multiselect) == 1
    return at.multiselect[0].proto.placeholder


# ------------------------------------------------------------- la costante


def test_la_costante_del_segnaposto_e_una_stringa_non_vuota():
    value = filters_module().MULTISELECT_PLACEHOLDER
    assert isinstance(value, str) and value.strip()


def test_il_segnaposto_e_italiano_e_parla_di_voci():
    assert "voci" in filters_module().MULTISELECT_PLACEHOLDER


def test_il_segnaposto_inizia_con_la_maiuscola():
    value = filters_module().MULTISELECT_PLACEHOLDER
    assert value[0].isupper(), value


def test_il_segnaposto_e_breve():
    assert len(filters_module().MULTISELECT_PLACEHOLDER) <= 40


def test_il_segnaposto_non_usa_l_apostrofo_al_posto_dell_accento():
    value = filters_module().MULTISELECT_PLACEHOLDER
    assert not re.search(r"[A-Za-z]['`]", value), value
    assert "Choose options" not in value


# ------------------------------------------------- uso nel multiselect


def test_il_multiselect_senza_placeholder_mostra_la_costante():
    assert multiselect_placeholder(PLAIN) == filters_module().MULTISELECT_PLACEHOLDER


def test_il_multiselect_non_mostra_il_segnaposto_inglese_di_streamlit():
    shown = multiselect_placeholder(PLAIN)
    assert shown, "segnaposto vuoto: il frontend mostrerebbe 'Choose options'"
    assert shown != "Choose options"


def test_il_placeholder_del_filtro_ha_la_precedenza_sulla_costante():
    shown = multiselect_placeholder(WITH_PLACEHOLDER)
    assert shown == "Scegli"
    assert shown != filters_module().MULTISELECT_PLACEHOLDER


def test_la_costante_e_letta_a_runtime_e_si_puo_sovrascrivere(monkeypatch):
    module = filters_module()
    monkeypatch.setattr(module, "MULTISELECT_PLACEHOLDER", "Scegli le voci che ti servono")
    assert multiselect_placeholder(PLAIN) == "Scegli le voci che ti servono"


def test_la_sovrascrittura_non_cambia_il_placeholder_esplicito_del_filtro(monkeypatch):
    module = filters_module()
    monkeypatch.setattr(module, "MULTISELECT_PLACEHOLDER", "Altro testo")
    assert multiselect_placeholder(WITH_PLACEHOLDER) == "Scegli"
