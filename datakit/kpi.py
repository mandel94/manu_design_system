"""KPI del datakit: un indicatore con valore, variazione e andamento."""

from collections.abc import Sequence

import streamlit as st

from . import formats
from .states import data_state

_GOOD = ("up", "down")
_STATES = ("loading", "empty", "error")


def _delta_args(change, change_text, good):
    """Argomenti di `st.metric` per la variazione: testo, colore e freccia."""
    if change is None:
        return {}
    text = change_text
    if change == 0:
        return {"delta": text, "delta_color": "gray", "delta_arrow": "off"}
    rises = change > 0
    is_good = rises == (good == "up")
    return {
        "delta": text,
        "delta_color": "green" if is_good else "red",
        "delta_arrow": "up" if rises else "down",
    }


def kpi(
    label: str,
    value,
    *,
    key: str,
    change: float | None = None,
    change_text: str | None = None,
    reference: str | None = None,
    good: str = "up",
    help: str | None = None,
    trend: Sequence[float] | None = None,
    state: str | None = None,
    state_message: str | None = None,
) -> None:
    """Mostra un KPI con etichetta, valore e variazione, su `st.metric`.

    `good` dice se salire ("up") o scendere ("down") è un bene: decide il colore
    del delta, mentre la freccia segue sempre il segno di `change`. `reference`
    (es. "sulla settimana precedente") va in una didascalia sotto la variazione.
    Con `state`
    (loading, empty o error) mostra lo stato al posto del valore.
    """
    if good not in _GOOD:
        raise ValueError(f"good non valido: {good!r} (ammessi: {', '.join(_GOOD)})")
    if (change is None) != (change_text is None):
        raise ValueError("change e change_text vanno dati insieme")
    if state is not None and state not in _STATES:
        raise ValueError(f"state non valido: {state!r} (ammessi: {', '.join(_STATES)})")
    with st.container(border=True, key=f"ds-kpi-{key}"):
        if state is not None:
            st.caption(label)
            data_state(state, key=f"{key}__state", message=state_message, border=False)
        else:
            st.metric(
                label,
                formats.number(None) if value is None else value,
                help=help,
                chart_data=trend,
                chart_type="line",
                **_delta_args(change, change_text, good),
            )
            if reference and change is not None:
                # Il riferimento sta in una didascalia: nel delta verrebbe troncato.
                st.caption(reference)
