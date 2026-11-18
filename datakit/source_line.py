"""Riga di fonte del datakit: da dove arrivano i dati, quando e con quali avvertenze."""

from collections.abc import Sequence

import streamlit as st

# Etichette della riga; si possono sovrascrivere dal modulo.
SOURCE_LABEL = "Fonte"
UPDATED_LABEL = "Aggiornato"

_SEPARATOR = " · "


def source_line(
    *,
    key: str,
    source: str | None = None,
    updated: str | None = None,
    warnings: Sequence[str] = (),
) -> None:
    """Mostra fonte e aggiornamento su una riga, poi una riga per ogni avvertenza.

    Se non c'è nulla da mostrare non crea il contenitore.
    """
    if isinstance(warnings, str):
        raise TypeError("warnings è una sequenza di testi, non una stringa")
    parts = []
    if source:
        parts.append(f"{SOURCE_LABEL}: {source}")
    if updated:
        parts.append(f"{UPDATED_LABEL} {updated}")
    if not parts and not warnings:
        return
    with st.container(key=f"ds-source-{key}"):
        if parts:
            st.caption(_SEPARATOR.join(parts))
        for warning in warnings:
            st.caption(f":orange[:material/warning: {warning}]")
