"""Template dashboard: titolo, controlli, KPI, sezioni e riga di fonte in una chiamata.

È uno scheletro di pagina senza contenuto specifico: compone solo pezzi del
datakit e non ha stato proprio. Chi lo usa passa le funzioni che disegnano
controlli, KPI e sezioni.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import streamlit as st

import datakit

_STATES = ("loading", "empty", "error", "partial")
# Con questi stati al posto del contenuto c'è solo lo stato dei dati.
_NO_CONTENT = ("loading", "empty", "error")
_SPANS = ("full", "half")
_MAX_KPIS = 4


@dataclass(frozen=True)
class Section:
    """Una sezione del dashboard: chiave, titolo, funzione che disegna e larghezza.

    `render` riceve il valore restituito dai controlli. `span` è full (tutta la
    larghezza) o half (mezza larghezza: due sezioni half di fila stanno affiancate).
    """

    key: str
    title: str
    render: Callable[[Any], None]
    description: str | None = None
    span: str = "full"


def _check_state(state) -> None:
    if state is not None and state not in _STATES:
        raise ValueError(f"state non valido: {state!r} (ammessi: {', '.join(_STATES)})")


def _check(title, key, source, kpis, sections, warnings, state) -> None:
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title non può essere vuoto")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("key non può essere vuota")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("source non può essere vuota")
    if not callable(state):
        _check_state(state)
    if len(kpis) > _MAX_KPIS:
        raise ValueError(f"kpis ha troppi elementi: {len(kpis)} (massimo {_MAX_KPIS})")
    if isinstance(warnings, str):
        raise TypeError("warnings è una sequenza di testi, non una stringa")
    keys = [section.key for section in sections]
    repeated = sorted({name for name in keys if keys.count(name) > 1})
    if repeated:
        raise ValueError(f"key di sezione doppie: {', '.join(map(repr, repeated))}")
    for section in sections:
        if not isinstance(section.title, str) or not section.title.strip():
            raise ValueError(f"title della sezione {section.key!r} non può essere vuoto")
        if section.span not in _SPANS:
            raise ValueError(
                f"span non valido: {section.span!r} nella sezione {section.key!r} "
                f"(ammessi: {', '.join(_SPANS)})"
            )


def _rows(sections: Sequence[Section]) -> list[tuple[Section, ...]]:
    """Raggruppa le sezioni in righe: le half consecutive a coppie, le full da sole."""
    rows: list[tuple[Section, ...]] = []
    pending: list[Section] = []
    for section in sections:
        if section.span == "half":
            pending.append(section)
            if len(pending) == 2:
                rows.append(tuple(pending))
                pending = []
        else:
            if pending:
                rows.append(tuple(pending))
                pending = []
            rows.append((section,))
    if pending:
        rows.append(tuple(pending))
    return rows


def _show_section(key: str, section: Section, ctx: Any) -> None:
    with st.container(key=f"ds-dashboard-{key}-section-{section.key}"):
        st.subheader(section.title)
        if section.description:
            st.caption(section.description)
        section.render(ctx)


def dashboard(
    title: str,
    *,
    key: str,
    source: str,
    description: str | None = None,
    controls: Callable[[], Any] | None = None,
    kpis: Sequence[Callable[[Any], None]] = (),
    sections: Sequence[Section] = (),
    updated: str | None = None,
    warnings: Sequence[str] = (),
    state: str | Callable[[Any], str | None] | None = None,
    state_message: str | None = None,
) -> Any:
    """Compone una pagina di dati e restituisce il valore dei controlli (`ctx`).

    Ordine: titolo, descrizione, controlli, stato dei dati, KPI (al massimo 4),
    sezioni e riga di fonte. `controls` è una funzione senza argomenti che
    mostra i controlli e restituisce `ctx`; ogni KPI e ogni `Section.render`
    ricevono `ctx`. Con `state` loading, empty o error al posto di KPI e sezioni
    c'è solo lo stato; con partial lo stato sta sopra al contenuto. I controlli e
    la riga di fonte compaiono sempre. `state` può essere anche una funzione che
    riceve `ctx` e restituisce lo stato (o None): serve quando lo stato dipende
    dai valori dei controlli, per esempio nessun dato con quel periodo.
    """
    kpis = tuple(kpis)
    sections = tuple(sections)
    _check(title, key, source, kpis, sections, warnings, state)
    ctx = None
    with st.container(key=f"ds-dashboard-{key}"):
        st.title(title)
        if description:
            st.caption(description)
        if controls is not None:
            with st.container(key=f"ds-dashboard-{key}-controls"):
                ctx = controls()
        if callable(state):
            state = state(ctx)
            _check_state(state)
        if state is not None:
            datakit.data_state(state, key=f"{key}__state", message=state_message)
        if state not in _NO_CONTENT:
            if kpis:
                with st.container(key=f"ds-dashboard-{key}-kpis"):
                    for column, render in zip(st.columns(len(kpis)), kpis):
                        with column:
                            render(ctx)
            for row in _rows(sections):
                if len(row) == 1 and row[0].span == "full":
                    _show_section(key, row[0], ctx)
                else:
                    for column, section in zip(st.columns(2), row):
                        with column:
                            _show_section(key, section, ctx)
        datakit.source_line(
            key=f"{key}__source", source=source, updated=updated, warnings=warnings
        )
    return ctx
