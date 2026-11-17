"""Scheda (card) del design system."""

from collections.abc import Iterator
from contextlib import contextmanager

import streamlit as st
from streamlit.delta_generator import DeltaGenerator


@contextmanager
def card(
    *,
    key: str,
    title: str | None = None,
    description: str | None = None,
) -> Iterator[DeltaGenerator]:
    """Contenitore con bordo, titolo e descrizione opzionali; si usa con `with`."""
    with st.container(border=True, key=f"ds-card-{key}") as container:
        if title:
            st.subheader(title, anchor=False)
        if description:
            st.caption(description)
        yield container
