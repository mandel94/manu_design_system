"""Barra dei filtri del datakit: ricerca, selezione, selezione multipla e interruttore.

Usa i pezzi del core e i widget nativi; non definisce stili.
"""

from dataclasses import dataclass
from functools import partial
from typing import Any

import streamlit as st

from core import button, checkbox, select, text_field

# Testi di default (registro "tu"); si possono cambiare dai parametri di filter_bar.
ALL_LABEL = "Tutte"
RESET_LABEL = "Azzera i filtri"
MULTISELECT_PLACEHOLDER = "Scegli una o più voci"

_KINDS = ("select", "multiselect", "search", "toggle")


@dataclass(frozen=True)
class Filter:
    """Un filtro della barra: nome, etichetta, tipo, opzioni e valore di partenza.

    `kind` è select, multiselect, search o toggle; select e multiselect
    richiedono `options`.
    """

    name: str
    label: str
    kind: str = "select"
    options: tuple = ()
    default: Any = None
    placeholder: str | None = None
    help: str | None = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("il nome del filtro non può essere vuoto")
        if self.kind not in _KINDS:
            raise ValueError(f"tipo non valido: {self.kind!r} (ammessi: {', '.join(_KINDS)})")
        if self.kind in ("select", "multiselect") and not self.options:
            raise ValueError(f"il filtro {self.name!r} ({self.kind}) richiede delle opzioni")


def _rest_value(item: Filter) -> Any:
    """Valore a riposo del filtro: quello che restituisce quando non filtra."""
    if item.kind == "multiselect":
        return list(item.default or ())
    if item.kind == "search":
        return item.default or ""
    if item.kind == "toggle":
        return bool(item.default)
    return item.default


def _is_active(item: Filter, value: Any) -> bool:
    if item.kind == "multiselect":
        return set(value) != set(_rest_value(item))
    return value != _rest_value(item)


def _show(item: Filter, widget_key: str, all_label: str) -> Any:
    """Mostra il widget del filtro e restituisce il suo valore."""
    if item.kind == "select":
        choices = [all_label, *item.options]
        index = 0 if item.default is None else choices.index(item.default)
        chosen = select(item.label, choices, key=widget_key, index=index, help=item.help)
        return None if chosen == all_label else chosen
    if item.kind == "multiselect":
        return st.multiselect(
            item.label,
            item.options,
            default=_rest_value(item),
            key=widget_key,
            help=item.help,
            placeholder=item.placeholder or MULTISELECT_PLACEHOLDER,
        )
    if item.kind == "search":
        return text_field(
            item.label,
            key=widget_key,
            value=_rest_value(item),
            placeholder=item.placeholder,
            help=item.help,
        )
    return checkbox(item.label, key=widget_key, value=_rest_value(item), help=item.help)


def _reset(resting: dict[str, Any]) -> None:
    """Riporta i widget ai valori a riposo (si chiama dal click sul pulsante)."""
    for widget_key, value in resting.items():
        st.session_state[widget_key] = value


def filter_bar(
    key: str,
    filters: list[Filter] | tuple[Filter, ...],
    *,
    all_label: str = ALL_LABEL,
    reset_label: str = RESET_LABEL,
) -> dict[str, Any]:
    """Mostra una riga di filtri e restituisce i valori scelti per nome.

    Se almeno un filtro è diverso dal suo default compaiono il conteggio dei
    filtri attivi e il pulsante per azzerarli. I valori sono None (select su
    `all_label`), lista (multiselect), testo (search) o bool (toggle).
    """
    if not filters:
        raise ValueError("serve almeno un filtro")
    names = [item.name for item in filters]
    for name in names:
        if names.count(name) > 1:
            raise ValueError(f"nome del filtro doppio: {name!r}")

    values: dict[str, Any] = {}
    resting: dict[str, Any] = {}
    with st.container(key=f"ds-filters-{key}"):
        for column, item in zip(st.columns(len(filters)), filters):
            widget_key = f"{key}__{item.name}"
            with column:
                values[item.name] = _show(item, widget_key, all_label)
            rest = _rest_value(item)
            resting[widget_key] = all_label if item.kind == "select" and rest is None else rest
        active = sum(_is_active(item, values[item.name]) for item in filters)
        if active:
            st.caption("1 filtro attivo" if active == 1 else f"{active} filtri attivi")
            button(
                reset_label,
                key=f"{key}__reset",
                variant="tertiary",
                on_click=partial(_reset, resting),
            )
    return values
