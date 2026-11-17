"""Bottone del design system."""

from collections.abc import Callable

import streamlit as st

_VARIANTS = ("primary", "secondary", "tertiary", "danger")
_LOADING_ICON = ":material/progress_activity:"


def _check_variant(variant: str) -> None:
    if variant not in _VARIANTS:
        raise ValueError(f"variante non valida: {variant!r} (ammesse: {_VARIANTS})")


def _streamlit_button(
    label: str,
    key: str,
    kind: str,
    disabled: bool,
    icon: str | None,
    help: str | None,
    on_click: Callable[[], None] | None,
) -> bool:
    return st.button(
        label,
        key=key,
        type=kind,
        disabled=disabled,
        icon=icon,
        help=help,
        on_click=on_click,
    )


def button(
    label: str,
    *,
    key: str,
    variant: str = "primary",
    disabled: bool = False,
    loading: bool = False,
    icon: str | None = None,
    help: str | None = None,
    on_click: Callable[[], None] | None = None,
) -> bool:
    """Mostra un bottone e dice se e' stato cliccato in questa esecuzione.

    Le varianti sono primary, secondary, tertiary e danger. In caricamento il
    bottone e' disattivato e mostra un'icona di avanzamento.
    """
    _check_variant(variant)
    kind = "secondary" if variant == "danger" else variant
    inactive = disabled or loading
    shown_icon = _LOADING_ICON if loading else icon
    if variant not in ("primary", "danger"):
        return _streamlit_button(label, key, kind, inactive, shown_icon, help, on_click)
    with st.container(key=f"ds-{variant}-{key}", width="content"):
        return _streamlit_button(label, key, kind, inactive, shown_icon, help, on_click)
