"""Filtro periodo del datakit: preset, periodo personalizzato e confronto.

Usa i pezzi del core e le funzioni pure di `periods`; non definisce stili.
"""

from dataclasses import dataclass
from datetime import date

import streamlit as st

from core import select

from . import formats
from .periods import PRESETS, comparison_range, preset_range

# Testi di default (registro "tu"); `labels` li sovrascrive voce per voce.
DEFAULT_LABELS = {
    "last_7_days": "Ultimi 7 giorni",
    "last_28_days": "Ultime 4 settimane",
    "last_week": "Settimana scorsa",
    "this_month": "Questo mese",
    "last_month": "Mese scorso",
    "custom": "Periodo personalizzato",
}
COMPARE_LABELS = {
    "none": "Nessun confronto",
    "previous": "Periodo precedente",
    "last_year": "Stesso periodo dell'anno scorso",
}
PERIOD_LABEL = "Periodo"
COMPARE_LABEL = "Confronto"

_CUSTOM = "custom"
_COMPARE_KINDS = tuple(COMPARE_LABELS)


@dataclass(frozen=True)
class PeriodSelection:
    """Periodo scelto e, se richiesto, periodo di confronto (date inclusive)."""

    start: date
    end: date
    preset: str
    compare: str
    compare_start: date | None
    compare_end: date | None

    def label(self, locale: str = "it") -> str:
        """Il periodo scelto come testo compatto, ad esempio 10-16 nov 2026."""
        return formats.period(self.start, self.end, locale)

    def compare_label(self, locale: str = "it") -> str | None:
        """Il periodo di confronto come testo compatto; None se non c'è confronto."""
        if self.compare_start is None or self.compare_end is None:
            return None
        return formats.period(self.compare_start, self.compare_end, locale)


def _check_options(presets, default, compare_options, default_compare) -> None:
    unknown = [name for name in presets if name not in PRESETS]
    if unknown:
        raise ValueError(f"preset non validi: {unknown} (ammessi: {', '.join(PRESETS)})")
    if default not in presets:
        raise ValueError(f"default non valido: {default!r} (ammessi: {', '.join(presets)})")
    unknown = [name for name in compare_options if name not in _COMPARE_KINDS]
    if unknown:
        raise ValueError(
            f"confronti non validi: {unknown} (ammessi: {', '.join(_COMPARE_KINDS)})"
        )
    if default_compare not in compare_options:
        raise ValueError(
            f"default_compare non valido: {default_compare!r} "
            f"(ammessi: {', '.join(compare_options)})"
        )


def period_selector(
    key: str,
    *,
    today: date | None = None,
    presets=PRESETS,
    default: str = "last_7_days",
    compare_options=_COMPARE_KINDS,
    default_compare: str = "previous",
    labels: dict[str, str] | None = None,
) -> PeriodSelection:
    """Mostra il filtro periodo e restituisce la selezione fatta.

    Il menu del periodo offre i `presets` e "custom" (intervallo di date, che
    parte dall'ultimo preset scelto). Il menu del confronto compare solo con più
    di una opzione in `compare_options`. `today` vale oggi se manca.
    """
    presets = tuple(presets)
    compare_options = tuple(compare_options)
    _check_options(presets, default, compare_options, default_compare)
    day = today if today is not None else date.today()
    names = {**DEFAULT_LABELS, **COMPARE_LABELS, **(labels or {})}
    last_range_key = f"{key}__last_range"

    with st.container(key=f"ds-period-{key}"):
        choices = [*presets, _CUSTOM]
        preset = select(
            PERIOD_LABEL,
            choices,
            key=f"{key}__preset",
            index=choices.index(default),
            format_func=names.__getitem__,
        )
        if len(compare_options) > 1:
            compare = select(
                COMPARE_LABEL,
                list(compare_options),
                key=f"{key}__compare",
                index=compare_options.index(default_compare),
                format_func=names.__getitem__,
            )
        else:
            compare = compare_options[0]

        if preset == _CUSTOM:
            start, end = st.session_state.get(last_range_key) or preset_range(default, day)
            picked = st.date_input(
                names[_CUSTOM],
                value=(start, end),
                key=f"{key}__range",
                label_visibility="collapsed",
            )
            if picked:
                start, end = picked[0], picked[-1]
        else:
            start, end = preset_range(preset, day)
            st.session_state[last_range_key] = (start, end)

    compared = comparison_range(compare, start, end)
    compare_start, compare_end = compared if compared else (None, None)
    return PeriodSelection(start, end, preset, compare, compare_start, compare_end)
