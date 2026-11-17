"""Campi di input del design system: testo, selezione e casella di spunta."""

from collections.abc import Callable, Sequence
from typing import Any

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

LOADING_TEXT = "Caricamento…"
EMPTY_TEXT = "Nessuna opzione disponibile"


def _field_container(key: str, error: str | None) -> DeltaGenerator:
    """Contenitore del campo: con chiave diversa se c'e' un errore da mostrare."""
    prefix = "ds-error" if error else "ds-field"
    return st.container(key=f"{prefix}-{key}")


def _show_error(error: str | None) -> None:
    """Messaggio di errore con icona e testo; il colore arriva dal tema."""
    if error:
        st.caption(f":red[:material/error: {error}]")


def text_field(
    label: str,
    *,
    key: str,
    value: str = "",
    placeholder: str | None = None,
    help: str | None = None,
    max_chars: int | None = None,
    required: bool = False,
    disabled: bool = False,
    loading: bool = False,
    error: str | None = None,
) -> str:
    """Campo di testo con stati di caricamento ed errore; restituisce il testo."""
    with _field_container(key, error):
        text = st.text_input(
            label,
            value=value,
            key=key,
            placeholder=LOADING_TEXT if loading else placeholder,
            help=help,
            max_chars=max_chars,
            disabled=disabled or loading,
            required=required,
        )
        _show_error(error)
    return text


def select(
    label: str,
    options: Sequence[Any],
    *,
    key: str,
    index: int = 0,
    format_func: Callable[[Any], str] = str,
    help: str | None = None,
    disabled: bool = False,
    loading: bool = False,
    empty_message: str = EMPTY_TEXT,
    error: str | None = None,
) -> Any:
    """Menu a tendina che restituisce l'opzione scelta, o None se non c'e' nulla da scegliere.

    Senza opzioni o in caricamento il menu e' disattivato e mostra un messaggio.
    """
    choices = list(options)
    with _field_container(key, error):
        if loading or not choices:
            chosen = st.selectbox(
                label,
                options=[],
                index=None,
                key=key,
                help=help,
                placeholder=LOADING_TEXT if loading else empty_message,
                disabled=True,
            )
        else:
            chosen = st.selectbox(
                label,
                options=choices,
                index=index,
                format_func=format_func,
                key=key,
                help=help,
                disabled=disabled,
            )
        _show_error(error)
    return chosen


def checkbox(
    label: str,
    *,
    key: str,
    value: bool = False,
    help: str | None = None,
    disabled: bool = False,
    error: str | None = None,
) -> bool:
    """Casella di spunta con messaggio di errore opzionale; restituisce lo stato."""
    with _field_container(key, error):
        checked = st.checkbox(
            label, value=value, key=key, help=help, disabled=disabled
        )
        _show_error(error)
    return checked
