"""Test di `datakit/states.py` (fase rossa): `data_state` e `DEFAULT_TEXTS`.

`data_state(kind, *, key, title=None, message=None, action_label=None,
border=True)` mostra uno stato dei dati (caricamento, vuoto, errore, parziale)
dentro `st.container(key=f"ds-state-{kind}-{key}", border=border)`: una riga
con icona e titolo in grassetto, sotto il messaggio come caption. Con
`action_label` aggiunge un pulsante secondario del core (`<key>__action`) e
restituisce True quando viene premuto.

Si usa `AppTest.from_string`: i valori restituiti si leggono con
`st.text("RESULT=<repr>")`. I moduli del progetto si importano dentro gli
script e dentro i test (non a livello di file) cosi' ogni test fallisce da
solo se la funzionalita' manca.
"""

import re
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

KINDS = ["loading", "empty", "error", "partial"]
ICONS = {
    "loading": ":material/progress_activity:",
    "empty": ":material/inbox:",
    "error": ":material/error:",
    "partial": ":material/warning:",
}
# Testi di default attesi (registro "tu", accenti veri).
EXPECTED_DEFAULTS = {
    "loading": ("Caricamento dei dati…", None),
    "empty": (
        "Nessun dato per questo periodo",
        "Prova a cambiare periodo o a togliere un filtro.",
    ),
    "error": ("Non riesco a caricare i dati", "Controlla la connessione e riprova."),
    "partial": (
        "Dati incompleti",
        "Alcuni dati mancano: i totali possono essere più bassi del reale.",
    ),
}
APOSTROPHE_RE = re.compile(r"[A-Za-zàèéìòù]'(?=\s|$|[.,;:!?])")
FORBIDDEN_WORDS = [
    "soluzione", "soluzioni", "esperienza", "esperienze", "innovativo",
    "innovativa", "potente", "potenti", "intuitivo", "intuitiva",
    "ottimizzare", "scopri", "semplicemente", "oops",
]


# --------------------------------------------------------------- helper


def run(body):
    """Esegue uno script di prova con gli import di rito e lo restituisce."""
    script = "import streamlit as st\nimport datakit\n" + textwrap.dedent(body)
    return AppTest.from_string(script, default_timeout=15).run()


def result(at):
    """Valore (repr) scritto dallo script con `st.text("RESULT=...")`."""
    vals = [t.value for t in at.text if t.value.startswith("RESULT=")]
    assert len(vals) == 1, f"attesa una riga RESULT=, trovate {vals}"
    return vals[0][len("RESULT="):]


def has_key(at, key):
    """Vero se nell'albero esiste un elemento/contenitore con questa chiave."""
    try:
        at.get_by_key(key)
    except KeyError:
        return False
    return True


def texts_in(node):
    """Testi (markdown, caption, text) dentro un contenitore, in ordine."""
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


def state_block(kind, extra=""):
    """Esegue `data_state(kind, key="k", ...)` e restituisce (at, contenitore)."""
    at = run(f'datakit.data_state("{kind}", key="k"{extra})')
    assert not at.exception, at.exception
    return at, at.get_by_key(f"ds-state-{kind}-k")


# ------------------------------------------------------- 1. DEFAULT_TEXTS


def default_texts():
    from datakit.states import DEFAULT_TEXTS

    return DEFAULT_TEXTS


def test_default_texts_ha_i_quattro_stati_con_titolo():
    texts = default_texts()
    assert set(texts) == set(KINDS)
    for kind in KINDS:
        assert texts[kind]["title"], kind


@pytest.mark.parametrize("kind", KINDS)
def test_default_texts_ha_i_testi_attesi(kind):
    title, message = EXPECTED_DEFAULTS[kind]
    entry = default_texts()[kind]
    assert entry["title"] == title
    assert (entry.get("message") or None) == message


@pytest.mark.parametrize("kind", KINDS)
def test_default_texts_rispettano_il_microcopy(kind):
    entry = default_texts()[kind]
    title = entry["title"]
    message = entry.get("message") or ""
    assert len(title) <= 50, f"titolo lungo {len(title)}"
    assert len(message) <= 120, f"messaggio lungo {len(message)}"
    for text in (title, message):
        assert not APOSTROPHE_RE.search(text), f"apostrofo al posto dell'accento: {text!r}"
        assert "!" not in text, text
        lowered = text.lower()
        for word in FORBIDDEN_WORDS:
            assert not re.search(rf"\b{word}\b", lowered), f"parola vietata {word!r} in {text!r}"
    assert title[0].isupper(), f"il titolo non inizia con la maiuscola: {title!r}"
    assert not title.endswith("."), f"il titolo finisce con il punto: {title!r}"


def test_il_messaggio_di_loading_e_assente():
    assert not (default_texts()["loading"].get("message") or "")


# ------------------------------------------- 2. testi mostrati nel pezzo


@pytest.mark.parametrize("kind", KINDS)
def test_senza_testi_passati_mostra_titolo_e_messaggio_di_default(kind):
    title, message = EXPECTED_DEFAULTS[kind]
    at, block = state_block(kind)
    assert any(title in v for v in texts_in(block)), texts_in(block)
    if message:
        assert any(message in c for c in captions_in(block)), captions_in(block)
    else:
        assert captions_in(block) == []


def test_titolo_e_messaggio_passati_sostituiscono_i_default():
    at = run("""
        datakit.data_state(
            "empty", key="k", title="Niente ordini", message="Nessun ordine questa settimana."
        )
    """)
    assert not at.exception, at.exception
    block = at.get_by_key("ds-state-empty-k")
    assert any("Niente ordini" in v for v in texts_in(block))
    assert any("Nessun ordine questa settimana." in c for c in captions_in(block))
    everything = " ".join(texts_in(block))
    assert "Nessun dato per questo periodo" not in everything
    assert "Prova a cambiare periodo" not in everything


def test_il_messaggio_passato_compare_anche_in_loading():
    at = run("""
        datakit.data_state("loading", key="k", message="Un attimo, preparo i numeri.")
    """)
    assert not at.exception, at.exception
    block = at.get_by_key("ds-state-loading-k")
    assert any("Un attimo, preparo i numeri." in c for c in captions_in(block))


def test_i_testi_di_default_sono_sovrascrivibili_dal_modulo(monkeypatch):
    import importlib

    states = importlib.import_module("datakit.states")
    monkeypatch.setitem(states.DEFAULT_TEXTS["error"], "title", "Dati non disponibili")
    at, block = state_block("error")
    assert any("Dati non disponibili" in v for v in texts_in(block))


# --------------------------------------------- 3. icona, grassetto, colore


@pytest.mark.parametrize("kind", KINDS)
def test_l_icona_c_e_sempre(kind):
    at, block = state_block(kind)
    assert any(ICONS[kind] in v for v in texts_in(block)), texts_in(block)


@pytest.mark.parametrize("kind", KINDS)
def test_il_titolo_e_in_grassetto(kind):
    title = EXPECTED_DEFAULTS[kind][0]
    at, block = state_block(kind)
    rows = [v for v in texts_in(block) if title in v]
    assert rows, texts_in(block)
    assert any("**" in v for v in rows), rows


def test_il_titolo_dell_errore_e_rosso():
    at, block = state_block("error")
    rows = [v for v in texts_in(block) if EXPECTED_DEFAULTS["error"][0] in v]
    assert any(":red[" in v for v in rows), rows


def test_il_titolo_di_partial_e_arancione():
    at, block = state_block("partial")
    rows = [v for v in texts_in(block) if EXPECTED_DEFAULTS["partial"][0] in v]
    assert any(":orange[" in v for v in rows), rows


@pytest.mark.parametrize("kind", ["loading", "empty"])
def test_loading_e_empty_non_usano_rosso_ne_arancione(kind):
    at, block = state_block(kind)
    everything = " ".join(texts_in(block))
    assert ":red[" not in everything
    assert ":orange[" not in everything


# ------------------------------------------------- 4. contenitore e bordo


@pytest.mark.parametrize("kind", KINDS)
def test_il_contenitore_ha_la_chiave_ds_state_kind_key(kind):
    at = run(f'datakit.data_state("{kind}", key="k")')
    assert not at.exception, at.exception
    assert has_key(at, f"ds-state-{kind}-k")


def test_altre_chiavi_di_stato_non_compaiono():
    at = run('datakit.data_state("error", key="k")')
    assert not at.exception, at.exception
    assert not has_key(at, "ds-state-loading-k")
    assert not has_key(at, "ds-state-empty-k")


def test_il_bordo_e_attivo_di_default():
    at, block = state_block("empty")
    assert has_border(block)


def test_il_bordo_si_puo_togliere():
    at, block = state_block("empty", ", border=False")
    assert not has_border(block)


# ------------------------------------------------------------ 5. ValueError


def test_kind_non_valido_solleva_value_error_che_elenca_i_valori_ammessi():
    at = run("""
        try:
            datakit.data_state("arcobaleno", key="k")
        except ValueError as e:
            st.text(f"RESULT={str(e)!r}")
    """)
    assert not at.exception, at.exception
    message = result(at)
    for kind in KINDS:
        assert kind in message, message


# --------------------------------------------------------------- 6. azione


def test_senza_action_label_restituisce_false_e_non_mostra_pulsanti():
    at = run("""
        clicked = datakit.data_state("error", key="k")
        st.text(f"RESULT={clicked!r}")
    """)
    assert not at.exception, at.exception
    assert result(at) == "False"
    assert len(at.button) == 0


@pytest.mark.parametrize("kind", ["empty", "error", "partial"])
def test_con_action_label_mostra_un_pulsante_secondario_dentro_il_contenitore(kind):
    at = run(f"""
        clicked = datakit.data_state("{kind}", key="k", action_label="Riprova")
        st.text(f"RESULT={{clicked!r}}")
    """)
    assert not at.exception, at.exception
    button = at.button(key="k__action")
    assert button.label == "Riprova"
    assert button.proto.type == "secondary"
    assert "k__action" in keys_in(at.get_by_key(f"ds-state-{kind}-k"))
    assert result(at) == "False"


def test_il_click_sull_azione_restituisce_true_solo_nel_run_del_click():
    at = run("""
        clicked = datakit.data_state("error", key="k", action_label="Riprova")
        st.text(f"RESULT={clicked!r}")
    """)
    assert result(at) == "False"
    at.button(key="k__action").click().run()
    assert not at.exception, at.exception
    assert result(at) == "True"
    at.run()
    assert result(at) == "False"


def test_in_loading_il_pulsante_non_c_e_mai_anche_con_action_label():
    at = run("""
        clicked = datakit.data_state("loading", key="k", action_label="Riprova")
        st.text(f"RESULT={clicked!r}")
    """)
    assert not at.exception, at.exception
    assert not has_key(at, "k__action")
    assert len(at.button) == 0
    assert result(at) == "False"
