"""Tabella del datakit: un DataFrame con colonne formattate, stati e download CSV."""

from collections.abc import Sequence
from dataclasses import dataclass

import pandas as pd
import streamlit as st

from . import formats
from .signal import Rule, evaluate
from .states import data_state

_KINDS = (
    "text", "number", "percent", "delta", "delta_points",
    "currency", "compact", "duration", "date", "signal",
)
_STATES = ("loading", "error")
# kind -> formattatore con `decimals`; gli altri kind non hanno decimali.
_WITH_DECIMALS = {
    "number": formats.number,
    "percent": formats.percent,
    "delta": formats.delta,
    "delta_points": formats.delta_points,
    "currency": formats.currency,
}
_WITHOUT_DECIMALS = {
    "compact": formats.compact,
    "duration": formats.duration,
    "date": formats.date,
}
# I numeri stanno a destra; con i valori formattati serve dirlo in modo esplicito.
_RIGHT = tuple(_WITH_DECIMALS) + ("compact", "duration")
# Simbolo di testo per tono: il segnale non è mai solo colore.
_SYMBOLS = {
    "good": "✓",
    "bad": "✗",
    "warning": "⚠",
    "info": "ℹ",
    "neutral": "–",
}


@dataclass(frozen=True)
class Column:
    """Colonna di una tabella: nome nei dati, etichetta mostrata e tipo di valore.

    `kind` è text, number, percent, delta, delta_points, currency, compact,
    duration, date o signal. `decimals` cambia i decimali dei kind che li hanno.
    Il kind signal richiede `rules` e solo lui le accetta. `label` vale `name`
    se manca.
    """

    name: str
    label: str | None = None
    kind: str = "text"
    decimals: int | None = None
    rules: Sequence[Rule] | None = None
    help: str | None = None

    def __post_init__(self):
        if not self.name:
            raise ValueError("name non può essere vuoto")
        if self.kind not in _KINDS:
            raise ValueError(f"kind non valido: {self.kind!r} (ammessi: {', '.join(_KINDS)})")
        if self.kind == "signal" and not self.rules:
            raise ValueError("il kind signal richiede rules")
        if self.kind != "signal" and self.rules is not None:
            raise ValueError("rules è ammesso solo con il kind signal")
        if self.label is None:
            object.__setattr__(self, "label", self.name)


def _is_missing(value):
    return pd.api.types.is_scalar(value) and bool(pd.isna(value))


def format_value(value, column: Column, locale: str = "it") -> str:
    """Restituisce il testo di una cella, con i formattatori di `datakit.formats`.

    Un valore mancante diventa il testo di mancante della lingua. Per il kind
    signal il testo è quello della prima regola vera, preceduto da un simbolo
    per tono; senza regola vera è una stringa vuota.
    """
    if column.kind == "signal":
        rule = evaluate(value, column.rules)
        if rule is None:
            return ""
        return f"{_SYMBOLS[rule.tone]} {rule.text}"
    if _is_missing(value):
        return formats.number(None, locale=locale)
    if column.kind == "text":
        return str(value)
    if column.kind in _WITH_DECIMALS:
        extra = {} if column.decimals is None else {"decimals": column.decimals}
        return _WITH_DECIMALS[column.kind](value, locale=locale, **extra)
    return _WITHOUT_DECIMALS[column.kind](value, locale=locale)


def _select(data, columns):
    """Le sole colonne elencate, nell'ordine di `columns` e con indice nuovo."""
    if not isinstance(data, pd.DataFrame):
        raise TypeError(f"data deve essere un DataFrame, non {type(data).__name__}")
    names = [column.name for column in columns]
    if len(set(names)) != len(names):
        raise ValueError(f"nomi di colonna doppi: {names}")
    missing = [name for name in names if name not in data.columns]
    if missing:
        raise KeyError(f"colonne assenti nei dati: {', '.join(map(str, missing))}")
    return data[names].reset_index(drop=True)


def to_csv(data: pd.DataFrame, columns: Sequence[Column]) -> str:
    """Restituisce il CSV dei soli dati mostrati: label come intestazioni, valori grezzi."""
    shown = _select(data, columns)
    return shown.set_axis([column.label for column in columns], axis=1).to_csv(index=False)


def data_table(
    data: pd.DataFrame,
    columns: Sequence[Column],
    *,
    key: str,
    locale: str = "it",
    empty_message: str | None = None,
    height: int | None = None,
    download_label: str | None = None,
    download_name: str = "dati.csv",
    state: str | None = None,
    state_message: str | None = None,
) -> None:
    """Mostra un DataFrame con `st.dataframe`, con i valori formattati per colonna.

    I valori restano numeri, quindi l'ordinamento è numerico. Senza righe mostra
    lo stato vuoto; con `state` (loading o error) mostra solo lo stato. Con
    `download_label` aggiunge il pulsante che scarica il CSV dei dati mostrati.
    """
    if state is not None and state not in _STATES:
        raise ValueError(f"state non valido: {state!r} (ammessi: {', '.join(_STATES)})")
    shown = _select(data, columns) if state is None else None
    with st.container(key=f"ds-table-{key}"):
        if shown is None:
            data_state(state, key=f"{key}__state", message=state_message)
        elif len(shown) == 0:
            data_state("empty", key=f"{key}__state", message=empty_message)
        else:
            formatters = {
                column.name: lambda value, column=column: format_value(value, column, locale)
                for column in columns
            }
            config = {
                column.name: st.column_config.Column(
                    column.label,
                    help=column.help,
                    alignment="right" if column.kind in _RIGHT else None,
                )
                for column in columns
            }
            options = {"hide_index": True, "column_config": config}
            if height is not None:
                options["height"] = height
            st.dataframe(shown.style.format(formatters), **options)
            if download_label:
                st.download_button(
                    download_label,
                    to_csv(data, columns),
                    file_name=download_name,
                    mime="text/csv",
                    key=f"{key}__download",
                )
