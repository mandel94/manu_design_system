"""Periodi del datakit: preset e confronti, calcolati con la sola libreria standard.

Funzioni pure: date in ingresso, coppie (inizio, fine) inclusive in uscita.
"""

from datetime import date, datetime, timedelta

PRESETS = ("last_7_days", "last_28_days", "last_week", "this_month", "last_month")
_COMPARISONS = ("none", "previous", "last_year")


def _as_day(value: date) -> date:
    """Il valore come `date`; TypeError se non è una data."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raise TypeError(f"today non è una data: {value!r}")


def _check_order(start: date, end: date) -> None:
    if end < start:
        raise ValueError(f"la fine precede l'inizio: {start} > {end}")


def preset_range(preset: str, today: date) -> tuple[date, date]:
    """Inizio e fine (inclusivi) di un preset, rispetto al giorno `today`.

    La settimana va da lunedì a domenica; `today` può essere anche un datetime.
    """
    if preset not in PRESETS:
        raise ValueError(f"preset non valido: {preset!r} (ammessi: {', '.join(PRESETS)})")
    day = _as_day(today)
    if preset == "last_7_days":
        return day - timedelta(days=6), day
    if preset == "last_28_days":
        return day - timedelta(days=27), day
    if preset == "this_month":
        return day.replace(day=1), day
    if preset == "last_week":
        monday = day - timedelta(days=day.weekday())
        return monday - timedelta(days=7), monday - timedelta(days=1)
    last_day = day.replace(day=1) - timedelta(days=1)
    return last_day.replace(day=1), last_day


def previous_period(start: date, end: date) -> tuple[date, date]:
    """Periodo di pari durata che finisce il giorno prima di `start`."""
    _check_order(start, end)
    prev_end = start - timedelta(days=1)
    return prev_end - (end - start), prev_end


def _year_before(day: date) -> date:
    """Lo stesso giorno un anno prima; il 29 febbraio diventa il 28."""
    try:
        return day.replace(year=day.year - 1)
    except ValueError:
        return day.replace(year=day.year - 1, day=28)


def same_period_last_year(start: date, end: date) -> tuple[date, date]:
    """Le stesse date un anno prima; il 29 febbraio diventa il 28."""
    _check_order(start, end)
    return _year_before(start), _year_before(end)


def comparison_range(kind: str | None, start: date, end: date) -> tuple[date, date] | None:
    """Periodo di confronto: `none` (o None) nessuno, `previous` o `last_year`."""
    if kind is None or kind == "none":
        return None
    if kind == "previous":
        return previous_period(start, end)
    if kind == "last_year":
        return same_period_last_year(start, end)
    raise ValueError(f"confronto non valido: {kind!r} (ammessi: {', '.join(_COMPARISONS)})")
