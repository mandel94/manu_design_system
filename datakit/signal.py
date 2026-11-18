"""Segnali del datakit: regole che trasformano un valore in un badge."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import streamlit as st

# tono -> (icona di default, colore del badge)
_LOOK = {
    "good": (":material/check_circle:", "green"),
    "bad": (":material/cancel:", "red"),
    "warning": (":material/warning:", "orange"),
    "info": (":material/info:", "blue"),
    "neutral": (":material/remove:", "gray"),
}


@dataclass(frozen=True)
class Rule:
    """Regola: se `when(valore)` è vera, il segnale mostra `text` con il tono dato.

    `tone` è good, bad, warning, info o neutral; `icon` sostituisce quella di default.
    """

    when: Callable[[Any], bool]
    text: str
    tone: str
    icon: str | None = None

    def __post_init__(self):
        if self.tone not in _LOOK:
            raise ValueError(f"tono non valido: {self.tone!r} (ammessi: {', '.join(_LOOK)})")


def evaluate(value: Any, rules: Sequence[Rule], default: Rule | None = None) -> Rule | None:
    """Restituisce la prima regola vera per il valore, altrimenti `default`.

    Un TypeError dentro `when` (per esempio il confronto con None) vale "falsa".
    """
    for rule in rules:
        try:
            if rule.when(value):
                return rule
        except TypeError:
            continue
    return default


def signal(
    value: Any,
    rules: Sequence[Rule],
    *,
    key: str,
    default: Rule | None = None,
) -> Rule | None:
    """Mostra il badge della prima regola vera e la restituisce.

    Se nessuna regola vale (e non c'è `default`) non mostra nulla.
    """
    rule = evaluate(value, rules, default)
    if rule is None:
        return None
    icon, color = _LOOK[rule.tone]
    with st.container(key=f"ds-signal-{key}"):
        st.badge(rule.text, icon=rule.icon or icon, color=color)
    return rule
