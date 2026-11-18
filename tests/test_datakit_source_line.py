"""Test di `datakit/source_line.py` (fase rossa): il pezzo `source_line`.

`source_line(*, key, source=None, updated=None, warnings=())` mostra, dentro
`st.container(key=f"ds-source-{key}")`, una riga caption con le parti presenti
unite da " · " ("Fonte: GA4 · Aggiornato alle 07:30") e una caption per ogni
avvertenza (`:orange[:material/warning: <testo>]`). Se non c'e' nulla da
mostrare il contenitore non viene creato. `SOURCE_LABEL` e `UPDATED_LABEL`
sono costanti del modulo, sovrascrivibili.

Nota: `datakit.source_line` (la funzione esportata) nasconde il sotto-modulo
omonimo; i test importano il modulo con `importlib.import_module`.
"""

import importlib
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

SEPARATOR = " · "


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


def captions_in(node):
    return [
        n.value
        for n in node
        if getattr(n, "type", None) == "caption"
        and isinstance(getattr(n, "value", None), str)
    ]


def line(**kwargs):
    """Esegue `source_line(key="k", ...)` e restituisce le caption del contenitore."""
    args = "".join(f", {name}={val!r}" for name, val in kwargs.items())
    at = run(f"datakit.source_line(key='k'{args})")
    assert not at.exception, at.exception
    return captions_in(at.get_by_key("ds-source-k"))


def warning(text):
    return f":orange[:material/warning: {text}]"


# -------------------------------------------------------- 1. costanti


def test_le_costanti_delle_etichette_hanno_i_valori_attesi():
    module = importlib.import_module("datakit.source_line")
    assert module.SOURCE_LABEL == "Fonte"
    assert module.UPDATED_LABEL == "Aggiornato"


def test_le_etichette_sono_sovrascrivibili_dal_modulo(monkeypatch):
    module = importlib.import_module("datakit.source_line")
    monkeypatch.setattr(module, "SOURCE_LABEL", "Source")
    monkeypatch.setattr(module, "UPDATED_LABEL", "Updated")
    assert line(source="GA4", updated="at 07:30") == [f"Source: GA4{SEPARATOR}Updated at 07:30"]


# -------------------------------------------------- 2. riga fonte e ora


def test_fonte_e_aggiornamento_stanno_in_una_sola_riga_unita_da_punto_centrale():
    assert line(source="GA4", updated="alle 07:30") == [
        f"Fonte: GA4{SEPARATOR}Aggiornato alle 07:30"
    ]


def test_solo_la_fonte():
    assert line(source="GA4") == ["Fonte: GA4"]


def test_solo_l_aggiornamento():
    assert line(updated="alle 07:30") == ["Aggiornato alle 07:30"]


def test_il_contenitore_ha_la_chiave_ds_source_key():
    at = run("datakit.source_line(key='k', source='GA4')")
    assert not at.exception, at.exception
    assert has_key(at, "ds-source-k")


# ------------------------------------------------------ 3. avvertenze


def test_ogni_avvertenza_e_una_caption_arancione_con_icona():
    captions = line(warnings=["18 articoli tolti per traffico anomalo", "Dati parziali"])
    assert captions == [
        warning("18 articoli tolti per traffico anomalo"),
        warning("Dati parziali"),
    ]


def test_le_avvertenze_accettano_una_tupla():
    assert line(warnings=("Dati parziali",)) == [warning("Dati parziali")]


def test_la_riga_di_fonte_precede_le_avvertenze():
    captions = line(source="GA4", updated="alle 07:30", warnings=["Dati parziali"])
    assert captions == [
        f"Fonte: GA4{SEPARATOR}Aggiornato alle 07:30",
        warning("Dati parziali"),
    ]


def test_con_avvertenze_vuote_nessuna_avvertenza():
    captions = line(source="GA4", warnings=[])
    assert captions == ["Fonte: GA4"]
    assert not any(":material/warning:" in c for c in captions)


def test_senza_riga_di_fonte_restano_solo_le_avvertenze():
    captions = line(warnings=["Dati parziali"])
    assert captions == [warning("Dati parziali")]


def test_una_stringa_nuda_al_posto_della_sequenza_solleva_type_error():
    at = run("""
        try:
            datakit.source_line(key="k", source="GA4", warnings="Dati parziali")
        except TypeError:
            st.text("RESULT='TypeError'")
    """)
    assert not at.exception, at.exception
    assert result(at) == "'TypeError'"


# ------------------------------------------------- 4. niente da mostrare


def test_senza_nulla_da_mostrare_il_contenitore_non_viene_creato():
    at = run("datakit.source_line(key='k')")
    assert not at.exception, at.exception
    assert not has_key(at, "ds-source-k")
    assert len(at.caption) == 0


def test_con_avvertenze_vuote_e_nient_altro_il_contenitore_non_viene_creato():
    at = run("datakit.source_line(key='k', warnings=())")
    assert not at.exception, at.exception
    assert not has_key(at, "ds-source-k")
    assert len(at.caption) == 0


@pytest.mark.parametrize("kwargs", ["source='GA4'", "updated='alle 07:30'", "warnings=['Dati parziali']"])
def test_basta_una_parte_perche_il_contenitore_esista(kwargs):
    at = run(f"datakit.source_line(key='k', {kwargs})")
    assert not at.exception, at.exception
    assert has_key(at, "ds-source-k")
