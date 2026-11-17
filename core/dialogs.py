"""Finestra di conferma del design system."""

import streamlit as st

from .buttons import button


def _close(key: str) -> None:
    st.session_state[f"{key}__open"] = False


def _finish(key: str, confirmed: bool) -> None:
    """Chiude la finestra, registra l'esito se confermato e rilancia lo script."""
    st.session_state[f"{key}__open"] = False
    if confirmed:
        st.session_state[f"{key}__result"] = True
    st.rerun()


def _open_dialog(
    key: str,
    title: str,
    message: str,
    confirm_label: str,
    cancel_label: str,
    destructive: bool,
) -> None:
    def close_on_dismiss() -> None:
        _close(key)

    @st.dialog(title, on_dismiss=close_on_dismiss)
    def show() -> None:
        st.markdown(message)
        confirm_variant = "danger" if destructive else "primary"
        if button(confirm_label, key=f"{key}__confirm", variant=confirm_variant):
            _finish(key, True)
        if button(cancel_label, key=f"{key}__cancel", variant="secondary"):
            _finish(key, False)

    show()


def confirm_dialog(
    key: str,
    *,
    trigger_label: str,
    title: str,
    message: str,
    confirm_label: str = "Conferma",
    cancel_label: str = "Annulla",
    destructive: bool = False,
) -> bool:
    """Bottone che apre una finestra di conferma; restituisce True una sola volta.

    Torna True solo nell'esecuzione successiva alla conferma. Annullare o chiudere
    la finestra con la X o con Esc equivale ad annullare.
    """
    variant = "danger" if destructive else "secondary"
    if button(trigger_label, key=key, variant=variant):
        st.session_state[f"{key}__open"] = True
    if st.session_state.get(f"{key}__open"):
        _open_dialog(key, title, message, confirm_label, cancel_label, destructive)
    return bool(st.session_state.pop(f"{key}__result", False))
