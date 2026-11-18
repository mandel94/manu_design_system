"""Formattatori del datakit: numeri, variazioni, valuta, durate, date e periodi.

Funzioni pure, solo libreria standard. `locale` e' "it" (default) o "en".
Arrotondamento "half up" sulla rappresentazione decimale (2.675 -> 2,68);
mai "-0". Un valore mancante (None, NaN, infinito) diventa il testo di mancante.
"""

import datetime
import math
import numbers
from decimal import ROUND_HALF_UP, Context, Decimal

_LOCALES = ("it", "en")
_TEXT = {
    "it": {
        "missing": "n.d.",
        "stable": "stabile",
        "points": "pt",
        "months": ("gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"),
    },
    "en": {
        "missing": "n/a",
        "stable": "stable",
        "points": "pp",
        "months": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    },
}
_NBSP = " "
_SWAP_SEPARATORS = str.maketrans({",": ".", ".": ","})
# Precisione ampia: anche i float piu' grandi si arrotondano senza errori.
_CONTEXT = Context(prec=400)


def _check_locale(locale):
    if locale not in _LOCALES:
        raise ValueError(f"locale non valido: {locale!r} (ammessi: {', '.join(_LOCALES)})")


def _is_missing(value):
    return value is None or (isinstance(value, float) and not math.isfinite(value))


def _decimal(value):
    """Il valore come Decimal; None se mancante; TypeError se non numerico."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise TypeError(f"valore non numerico: {value!r}")
    if isinstance(value, numbers.Integral):
        return Decimal(int(value))
    number = float(value)
    if not math.isfinite(number):
        return None
    return Decimal(str(number))


def _round(value, decimals):
    return value.quantize(
        Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP, context=_CONTEXT
    )


def _group(value, locale):
    """Testo di un Decimal non negativo con i separatori della lingua."""
    text = format(value, ",f")
    return text.translate(_SWAP_SEPARATORS) if locale == "it" else text


def _unsigned(value, decimals, locale, compact=False):
    """Coppia (negativo, testo senza segno) del numero arrotondato."""
    if compact:
        magnitude = abs(value)
        rounded = _round(magnitude, 0)
        unit = ""
        if rounded >= 1000:
            rounded = _round(magnitude.scaleb(-3, _CONTEXT), 1)
            unit = "k"
            if rounded >= 1000:
                rounded = _round(magnitude.scaleb(-6, _CONTEXT), 1)
                unit = "M"
        return value < 0 and rounded != 0, _group(rounded, locale) + unit
    rounded = _round(value, decimals)
    return rounded < 0, _group(abs(rounded), locale)


def _delta(value, decimals, locale, suffix=""):
    """Variazione con segno sempre presente; "stabile" se arrotonda a zero."""
    _check_locale(locale)
    number = _decimal(value)
    if number is None:
        return _TEXT[locale]["missing"]
    rounded = _round(number, decimals)
    if rounded == 0:
        return _TEXT[locale]["stable"]
    sign = "+" if rounded > 0 else "-"
    return sign + _group(abs(rounded), locale) + suffix


def number(value, decimals=0, locale="it"):
    """Numero con separatori della lingua (1.234,56 oppure 1,234.56)."""
    _check_locale(locale)
    parsed = _decimal(value)
    if parsed is None:
        return _TEXT[locale]["missing"]
    negative, text = _unsigned(parsed, decimals, locale)
    return ("-" if negative else "") + text


def compact(value, locale="it"):
    """Numero abbreviato con un decimale: 950, 229,5k, 1,2M."""
    _check_locale(locale)
    parsed = _decimal(value)
    if parsed is None:
        return _TEXT[locale]["missing"]
    negative, text = _unsigned(parsed, 0, locale, compact=True)
    return ("-" if negative else "") + text


def percent(value, decimals=1, locale="it"):
    """Percentuale: il valore e' gia' in percentuale, senza spazio prima del %."""
    _check_locale(locale)
    parsed = _decimal(value)
    if parsed is None:
        return _TEXT[locale]["missing"]
    negative, text = _unsigned(parsed, decimals, locale)
    return ("-" if negative else "") + text + "%"


def delta(value, decimals=1, locale="it"):
    """Variazione percentuale con segno: +3,2% oppure -1,1%."""
    return _delta(value, decimals, locale, "%")


def delta_points(value, decimals=1, locale="it"):
    """Variazione in punti percentuali: +3,2 pt (it) oppure +3.2 pp (en)."""
    _check_locale(locale)
    return _delta(value, decimals, locale, " " + _TEXT[locale]["points"])


def delta_number(value, decimals=0, locale="it"):
    """Variazione assoluta con segno: +6 oppure -1.234."""
    return _delta(value, decimals, locale)


def currency(value, decimals=2, locale="it", compact=False):
    """Importo in euro: 1.234,56 € (it, spazio non separabile) o €1,234.56 (en)."""
    _check_locale(locale)
    parsed = _decimal(value)
    if parsed is None:
        return _TEXT[locale]["missing"]
    negative, text = _unsigned(parsed, decimals, locale, compact=compact)
    sign = "-" if negative else ""
    if locale == "it":
        return f"{sign}{text}{_NBSP}€"
    return f"{sign}€{text}"


def duration(value, locale="it"):
    """Durata da secondi: 48 s, 1:48 min, 1:02:03 h (uguale nelle due lingue)."""
    _check_locale(locale)
    parsed = _decimal(value)
    if parsed is None:
        return _TEXT[locale]["missing"]
    if parsed < 0:
        raise ValueError(f"durata negativa: {value!r}")
    seconds = int(_round(parsed, 0))
    if seconds < 60:
        return f"{seconds} s"
    minutes, seconds = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}:{seconds:02d} min"
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d} h"


def _as_date(value):
    """Il valore come `date`; None se mancante; TypeError se non e' una data."""
    if _is_missing(value):
        return None
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    raise TypeError(f"valore non e' una data: {value!r}")


def date(value, locale="it"):
    """Data: 16/11/2026 (it) oppure 2026-11-16 (en)."""
    _check_locale(locale)
    day = _as_date(value)
    if day is None:
        return _TEXT[locale]["missing"]
    if locale == "it":
        return f"{day.day:02d}/{day.month:02d}/{day.year:04d}"
    return f"{day.year:04d}-{day.month:02d}-{day.day:02d}"


def period(start, end, locale="it"):
    """Periodo compatto: 10-16 nov 2026, 28 ott-3 nov 2026, 16 nov 2026."""
    _check_locale(locale)
    first, last = _as_date(start), _as_date(end)
    if first is None or last is None:
        return _TEXT[locale]["missing"]
    if last < first:
        raise ValueError(f"la fine precede l'inizio: {first} > {last}")
    months = _TEXT[locale]["months"]
    month_a, month_b = months[first.month - 1], months[last.month - 1]
    if first == last:
        return f"{first.day} {month_a} {first.year}"
    if first.year != last.year:
        return f"{first.day} {month_a} {first.year}-{last.day} {month_b} {last.year}"
    if first.month != last.month:
        return f"{first.day} {month_a}-{last.day} {month_b} {last.year}"
    return f"{first.day}-{last.day} {month_a} {last.year}"
