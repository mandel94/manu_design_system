"""Stati dei dati del datakit: caricamento, vuoto, errore e parziale."""

import streamlit as st

from core import button

# Testi di default (registro "tu"); si possono sovrascrivere dal modulo.
DEFAULT_TEXTS = {
    "loading": {"title": "Caricamento dei dati…"},
    "empty": {
        "title": "Nessun dato per questo periodo",
        "message": "Prova a cambiare periodo o a togliere un filtro.",
    },
    "error": {
        "title": "Non riesco a caricare i dati",
        "message": "Controlla la connessione e riprova.",
    },
    "partial": {
        "title": "Dati incompleti",
        "message": "Alcuni dati mancano: i totali possono essere più bassi del reale.",
    },
}

_KINDS = ("loading", "empty", "error", "partial")
_ICONS = {
    "loading": ":material/progress_activity:",
    "empty": ":material/inbox:",
    "error": ":material/error:",
    "partial": ":material/warning:",
}
# Solo errore e parziale hanno un colore; gli altri restano neutri.
_COLORS = {"error": "red", "partial": "orange"}


def data_state(
    kind: str,
    *,
    key: str,
    title: str | None = None,
    message: str | None = None,
    action_label: str | None = None,
    border: bool = True,
) -> bool:
    """Mostra uno stato dei dati con icona, titolo e messaggio.

    `kind` è loading, empty, error o partial. Con `action_label` aggiunge un
    pulsante secondario (non in loading) e restituisce True al click.
    """
    if kind not in _KINDS:
        raise ValueError(f"stato non valido: {kind!r} (ammessi: {', '.join(_KINDS)})")
    defaults = DEFAULT_TEXTS[kind]
    shown_title = title if title is not None else defaults["title"]
    shown_message = message if message is not None else defaults.get("message")
    heading = f"{_ICONS[kind]} **{shown_title}**"
    if kind in _COLORS:
        heading = f":{_COLORS[kind]}[{heading}]"
    clicked = False
    with st.container(border=border, key=f"ds-state-{kind}-{key}"):
        st.markdown(heading)
        if shown_message:
            st.caption(shown_message)
        if action_label and kind != "loading":
            clicked = button(action_label, key=f"{key}__action", variant="secondary")
    return clicked
