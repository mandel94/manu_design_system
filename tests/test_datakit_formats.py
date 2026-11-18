"""Test di `datakit/formats.py` (fase rossa, fetta 4a).

Descrivono il comportamento voluto dei formattatori del datakit: funzioni pure,
con `locale` "it" (default) o "en"; valori mancanti con il loro testo; arrotondamento
"half up" sulla rappresentazione decimale; mai "-0".

Il modulo si importa dentro i test (non a livello di file) cosi' ogni test fallisce
da solo se la funzionalita' manca.
"""

import datetime
import importlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FORMATS_PY = ROOT / "datakit" / "formats.py"
INIT_PY = ROOT / "datakit" / "__init__.py"

NBSP = " "
MISSING = {"it": "n.d.", "en": "n/a"}
STABLE = {"it": "stabile", "en": "stable"}
LOCALES = ["it", "en"]

# Funzioni con un solo valore in ingresso e un esempio valido per ciascuna.
NUMERIC_FUNCTIONS = [
    "number",
    "compact",
    "percent",
    "delta",
    "delta_points",
    "delta_number",
    "currency",
    "duration",
]
ONE_VALUE_FUNCTIONS = NUMERIC_FUNCTIONS + ["date"]
SAMPLE = {
    "number": 1234.5,
    "compact": 12345,
    "percent": 3.2,
    "delta": 3.2,
    "delta_points": 3.2,
    "delta_number": 6,
    "currency": 1234.5,
    "duration": 48,
    "date": datetime.date(2026, 11, 16),
}


# --------------------------------------------------------------- helper


def fm():
    """Importa il modulo di produzione al momento dell'uso."""
    return importlib.import_module("datakit.formats")


def call(name, *args, **kwargs):
    return getattr(fm(), name)(*args, **kwargs)


D = datetime.date


# -------------------------------------------------- pacchetto e modulo


def test_datakit_e_un_pacchetto_con_init():
    assert INIT_PY.is_file(), "manca datakit/__init__.py"


def test_formats_espone_tutte_le_funzioni():
    module = fm()
    for name in ONE_VALUE_FUNCTIONS + ["period"]:
        assert callable(getattr(module, name, None)), f"manca datakit.formats.{name}"


def test_formats_non_importa_streamlit_ne_core():
    """Regola 2: il formattatore e' puro, usa solo gli strati sotto."""
    assert FORMATS_PY.is_file(), "manca datakit/formats.py"
    source = FORMATS_PY.read_text(encoding="utf-8")
    assert "import streamlit" not in source
    assert "from streamlit" not in source
    assert "from core" not in source
    assert "import core" not in source


# ----------------------------------------------- locale non valido


@pytest.mark.parametrize("locale", ["fr", "IT", ""])
@pytest.mark.parametrize("name", ONE_VALUE_FUNCTIONS)
def test_locale_non_valido_solleva_value_error_che_nomina_i_valori_ammessi(name, locale):
    with pytest.raises(ValueError) as info:
        call(name, SAMPLE[name], locale=locale)
    message = str(info.value)
    assert re.search(r"\bit\b", message), message
    assert re.search(r"\ben\b", message), message


@pytest.mark.parametrize("locale", ["fr", "IT", ""])
def test_locale_non_valido_in_period_solleva_value_error(locale):
    with pytest.raises(ValueError) as info:
        call("period", D(2026, 11, 10), D(2026, 11, 16), locale=locale)
    message = str(info.value)
    assert re.search(r"\bit\b", message), message
    assert re.search(r"\ben\b", message), message


def test_il_locale_di_default_e_italiano():
    assert call("number", 1234.5, 1) == call("number", 1234.5, 1, locale="it")
    assert call("date", D(2026, 11, 16)) == "16/11/2026"
    assert call("duration", 48) == "48 s"


# --------------------------------------------------- valori mancanti


@pytest.mark.parametrize("value", [None, float("nan"), float("inf"), float("-inf")])
@pytest.mark.parametrize("locale", LOCALES)
@pytest.mark.parametrize("name", ONE_VALUE_FUNCTIONS)
def test_valore_mancante_restituisce_il_testo_di_mancante(name, locale, value):
    assert call(name, value, locale=locale) == MISSING[locale]


@pytest.mark.parametrize("locale", LOCALES)
def test_valore_mancante_in_currency_compatta(locale):
    assert call("currency", None, locale=locale, compact=True) == MISSING[locale]
    assert call("currency", float("nan"), locale=locale, compact=True) == MISSING[locale]


@pytest.mark.parametrize("locale", LOCALES)
@pytest.mark.parametrize(
    "start, end",
    [
        (None, D(2026, 11, 16)),
        (D(2026, 11, 10), None),
        (None, None),
    ],
)
def test_period_con_estremo_mancante_restituisce_il_testo_di_mancante(locale, start, end):
    assert call("period", start, end, locale=locale) == MISSING[locale]


# ------------------------------------------------- valore non numerico


@pytest.mark.parametrize("value", ["12", "abc", [1], {"a": 1}])
@pytest.mark.parametrize("name", NUMERIC_FUNCTIONS)
def test_valore_non_numerico_solleva_type_error(name, value):
    with pytest.raises(TypeError):
        call(name, value)


@pytest.mark.parametrize("value", ["2026-11-16", 20261116, 1.5, [2026, 11, 16]])
def test_date_con_valore_non_data_solleva_type_error(value):
    with pytest.raises(TypeError):
        call("date", value)


@pytest.mark.parametrize(
    "start, end",
    [
        ("2026-11-10", D(2026, 11, 16)),
        (D(2026, 11, 10), "2026-11-16"),
        (20261110, 20261116),
    ],
)
def test_period_con_valore_non_data_solleva_type_error(start, end):
    with pytest.raises(TypeError):
        call("period", start, end)


# ------------------------------------------------------------ number


@pytest.mark.parametrize(
    "args, expected_it, expected_en",
    [
        ((1234.56, 2), "1.234,56", "1,234.56"),
        ((1234.5, 1), "1.234,5", "1,234.5"),
        ((1234,), "1.234", "1,234"),
        ((1000,), "1.000", "1,000"),
        ((999,), "999", "999"),
        ((1234567,), "1.234.567", "1,234,567"),
        ((1234567.891, 2), "1.234.567,89", "1,234,567.89"),
        ((5,), "5", "5"),
        ((5, 2), "5,00", "5.00"),
        ((0,), "0", "0"),
        ((-1234.5, 1), "-1.234,5", "-1,234.5"),
        ((-7,), "-7", "-7"),
        ((999.5,), "1.000", "1,000"),
    ],
)
def test_number_formato_per_lingua(args, expected_it, expected_en):
    assert call("number", *args, locale="it") == expected_it
    assert call("number", *args, locale="en") == expected_en


def test_number_decimali_di_default_zero():
    assert call("number", 12.4) == "12"


@pytest.mark.parametrize(
    "value, decimals, expected",
    [
        (2.5, 0, "3"),
        (0.5, 0, "1"),
        (1.5, 0, "2"),
        (3.5, 0, "4"),
        (0.125, 2, "0,13"),
        (2.675, 2, "2,68"),
        (1.005, 2, "1,01"),
        (0.35, 1, "0,4"),
    ],
)
def test_number_arrotonda_half_up_e_non_a_pari(value, decimals, expected):
    assert call("number", value, decimals) == expected


@pytest.mark.parametrize(
    "value, decimals, expected",
    [
        (-0.4, 0, "0"),
        (-0.0, 0, "0"),
        (-0.004, 2, "0,00"),
        (0.001, 2, "0,00"),
    ],
)
def test_number_mai_meno_zero(value, decimals, expected):
    assert call("number", value, decimals) == expected


# ----------------------------------------------------------- compact


@pytest.mark.parametrize(
    "value, expected_it, expected_en",
    [
        (0, "0", "0"),
        (950, "950", "950"),
        (999, "999", "999"),
        (1000, "1,0k", "1.0k"),
        (1234, "1,2k", "1.2k"),
        (12000, "12,0k", "12.0k"),
        (229500, "229,5k", "229.5k"),
        (999949, "999,9k", "999.9k"),
        (1000000, "1,0M", "1.0M"),
        (1234567, "1,2M", "1.2M"),
        (12345678, "12,3M", "12.3M"),
        (-950, "-950", "-950"),
        (-229500, "-229,5k", "-229.5k"),
        (-1234567, "-1,2M", "-1.2M"),
    ],
)
def test_compact_formato_per_lingua(value, expected_it, expected_en):
    assert call("compact", value, locale="it") == expected_it
    assert call("compact", value, locale="en") == expected_en


def test_compact_usa_k_minuscola_e_m_maiuscola():
    assert call("compact", 5000).endswith("k")
    assert call("compact", 5_000_000).endswith("M")


@pytest.mark.parametrize(
    "value, expected_it, expected_en",
    [
        (999950, "1,0M", "1.0M"),
        (999999, "1,0M", "1.0M"),
        (-999950, "-1,0M", "-1.0M"),
    ],
)
def test_compact_il_riporto_passa_da_k_a_m(value, expected_it, expected_en):
    assert call("compact", value, locale="it") == expected_it
    assert call("compact", value, locale="en") == expected_en


@pytest.mark.parametrize(
    "value, expected",
    [
        (1250, "1,3k"),
        (1050, "1,1k"),
        (1_250_000, "1,3M"),
    ],
)
def test_compact_arrotonda_half_up(value, expected):
    assert call("compact", value) == expected


def test_compact_mai_meno_zero():
    assert call("compact", -0.4) == "0"


# ----------------------------------------------------------- percent


@pytest.mark.parametrize(
    "args, expected_it, expected_en",
    [
        ((3.2,), "3,2%", "3.2%"),
        ((41.25, 1), "41,3%", "41.3%"),
        ((0.36, 2), "0,36%", "0.36%"),
        ((100, 0), "100%", "100%"),
        ((0,), "0,0%", "0.0%"),
        ((-3.2,), "-3,2%", "-3.2%"),
        ((0.05,), "0,1%", "0.1%"),
        ((-0.04,), "0,0%", "0.0%"),
    ],
)
def test_percent_formato_per_lingua(args, expected_it, expected_en):
    assert call("percent", *args, locale="it") == expected_it
    assert call("percent", *args, locale="en") == expected_en


def test_percent_il_valore_e_gia_in_percentuale_e_senza_spazio():
    result = call("percent", 0.5)
    assert result == "0,5%"
    assert " " not in result and NBSP not in result


# ------------------------------------------------------------- delta


@pytest.mark.parametrize(
    "args, expected_it, expected_en",
    [
        ((3.2,), "+3,2%", "+3.2%"),
        ((-1.1,), "-1,1%", "-1.1%"),
        ((12, 0), "+12%", "+12%"),
        ((0.05,), "+0,1%", "+0.1%"),
        ((0.04, 2), "+0,04%", "+0.04%"),
        ((-0.04, 2), "-0,04%", "-0.04%"),
    ],
)
def test_delta_ha_sempre_il_segno(args, expected_it, expected_en):
    assert call("delta", *args, locale="it") == expected_it
    assert call("delta", *args, locale="en") == expected_en


@pytest.mark.parametrize("value", [0, 0.0, -0.0, 0.04, -0.04])
@pytest.mark.parametrize("locale", LOCALES)
def test_delta_zero_dopo_l_arrotondamento_e_stabile(locale, value):
    assert call("delta", value, locale=locale) == STABLE[locale]


def test_delta_il_meno_e_il_trattino_ascii():
    assert call("delta", -1.1).startswith("-")
    assert not call("delta", -1.1).startswith("−")


# ------------------------------------------------------ delta_points


@pytest.mark.parametrize(
    "args, expected_it, expected_en",
    [
        ((-1.1,), "-1,1 pt", "-1.1 pp"),
        ((3.2,), "+3,2 pt", "+3.2 pp"),
        ((12, 0), "+12 pt", "+12 pp"),
        ((0.05,), "+0,1 pt", "+0.1 pp"),
    ],
)
def test_delta_points_ha_segno_e_unita(args, expected_it, expected_en):
    assert call("delta_points", *args, locale="it") == expected_it
    assert call("delta_points", *args, locale="en") == expected_en


def test_delta_points_usa_lo_spazio_normale():
    assert " " in call("delta_points", 2.0)
    assert NBSP not in call("delta_points", 2.0)


@pytest.mark.parametrize("value", [0, -0.0, 0.04, -0.04])
@pytest.mark.parametrize("locale", LOCALES)
def test_delta_points_zero_dopo_l_arrotondamento_e_stabile(locale, value):
    assert call("delta_points", value, locale=locale) == STABLE[locale]


# ------------------------------------------------------ delta_number


@pytest.mark.parametrize(
    "args, expected_it, expected_en",
    [
        ((6,), "+6", "+6"),
        ((-1,), "-1", "-1"),
        ((-1234,), "-1.234", "-1,234"),
        ((1234,), "+1.234", "+1,234"),
        ((2.5,), "+3", "+3"),
        ((1.5, 1), "+1,5", "+1.5"),
    ],
)
def test_delta_number_ha_sempre_il_segno(args, expected_it, expected_en):
    assert call("delta_number", *args, locale="it") == expected_it
    assert call("delta_number", *args, locale="en") == expected_en


@pytest.mark.parametrize("args", [(0,), (0.4,), (-0.4,), (0.04, 1)])
@pytest.mark.parametrize("locale", LOCALES)
def test_delta_number_zero_dopo_l_arrotondamento_e_stabile(locale, args):
    assert call("delta_number", *args, locale=locale) == STABLE[locale]


# ---------------------------------------------------------- currency


@pytest.mark.parametrize(
    "args, expected_it, expected_en",
    [
        ((1234.56,), f"1.234,56{NBSP}€", "€1,234.56"),
        ((1234, 0), f"1.234{NBSP}€", "€1,234"),
        ((0,), f"0,00{NBSP}€", "€0.00"),
        ((-1234,), f"-1.234,00{NBSP}€", "-€1,234.00"),
        ((-0.001,), f"0,00{NBSP}€", "€0.00"),
        ((2.675,), f"2,68{NBSP}€", "€2.68"),
    ],
)
def test_currency_formato_per_lingua(args, expected_it, expected_en):
    assert call("currency", *args, locale="it") == expected_it
    assert call("currency", *args, locale="en") == expected_en


def test_currency_it_usa_lo_spazio_non_separabile():
    result = call("currency", 10)
    assert result.endswith(f"{NBSP}€")
    assert " €" not in result


@pytest.mark.parametrize(
    "value, expected_it, expected_en",
    [
        (563000, f"563,0k{NBSP}€", "€563.0k"),
        (1200000, f"1,2M{NBSP}€", "€1.2M"),
        (950, f"950{NBSP}€", "€950"),
        (-563000, f"-563,0k{NBSP}€", "-€563.0k"),
        (999950, f"1,0M{NBSP}€", "€1.0M"),
    ],
)
def test_currency_compatta_usa_la_logica_di_compact(value, expected_it, expected_en):
    assert call("currency", value, locale="it", compact=True) == expected_it
    assert call("currency", value, locale="en", compact=True) == expected_en


def test_currency_compact_si_puo_passare_in_posizione():
    assert call("currency", 563000, 2, "en", True) == "€563.0k"


def test_currency_compact_di_default_e_falso():
    assert call("currency", 563000, locale="en") == "€563,000.00"


# ---------------------------------------------------------- duration


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (0, "0 s"),
        (48, "48 s"),
        (59, "59 s"),
        (60, "1:00 min"),
        (108, "1:48 min"),
        (725, "12:05 min"),
        (3599, "59:59 min"),
        (3600, "1:00:00 h"),
        (3723, "1:02:03 h"),
        (36000, "10:00:00 h"),
    ],
)
@pytest.mark.parametrize("locale", LOCALES)
def test_duration_formato_uguale_nelle_due_lingue(locale, seconds, expected):
    assert call("duration", seconds, locale=locale) == expected


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (0.4, "0 s"),
        (48.5, "49 s"),
        (59.5, "1:00 min"),
        (3599.5, "1:00:00 h"),
    ],
)
def test_duration_arrotonda_ai_secondi_interi_half_up(seconds, expected):
    assert call("duration", seconds) == expected


@pytest.mark.parametrize("seconds", [-1, -3600, -0.6])
@pytest.mark.parametrize("locale", LOCALES)
def test_duration_negativa_solleva_value_error(locale, seconds):
    with pytest.raises(ValueError):
        call("duration", seconds, locale=locale)


# -------------------------------------------------------------- date


@pytest.mark.parametrize(
    "value, expected_it, expected_en",
    [
        (D(2026, 11, 16), "16/11/2026", "2026-11-16"),
        (D(2026, 1, 5), "05/01/2026", "2026-01-05"),
        (datetime.datetime(2026, 11, 16, 13, 45, 7), "16/11/2026", "2026-11-16"),
    ],
)
def test_date_formato_per_lingua(value, expected_it, expected_en):
    assert call("date", value, locale="it") == expected_it
    assert call("date", value, locale="en") == expected_en


# ------------------------------------------------------------ period

IT_MONTHS = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]
EN_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@pytest.mark.parametrize(
    "start, end, expected_it, expected_en",
    [
        (D(2026, 11, 10), D(2026, 11, 16), "10-16 nov 2026", "10-16 Nov 2026"),
        (D(2026, 11, 1), D(2026, 11, 5), "1-5 nov 2026", "1-5 Nov 2026"),
        (D(2026, 10, 28), D(2026, 11, 3), "28 ott-3 nov 2026", "28 Oct-3 Nov 2026"),
        (D(2026, 12, 28), D(2027, 1, 3), "28 dic 2026-3 gen 2027", "28 Dec 2026-3 Jan 2027"),
        (D(2025, 11, 10), D(2026, 11, 16), "10 nov 2025-16 nov 2026", "10 Nov 2025-16 Nov 2026"),
        (D(2026, 11, 16), D(2026, 11, 16), "16 nov 2026", "16 Nov 2026"),
        (
            datetime.datetime(2026, 11, 10, 8, 0),
            datetime.datetime(2026, 11, 16, 18, 30),
            "10-16 nov 2026",
            "10-16 Nov 2026",
        ),
    ],
)
def test_period_formato_per_lingua(start, end, expected_it, expected_en):
    assert call("period", start, end, locale="it") == expected_it
    assert call("period", start, end, locale="en") == expected_en


@pytest.mark.parametrize("month", range(1, 13))
def test_period_abbreviazioni_dei_mesi(month):
    day = D(2026, month, 5)
    assert call("period", day, day, locale="it") == f"5 {IT_MONTHS[month - 1]} 2026"
    assert call("period", day, day, locale="en") == f"5 {EN_MONTHS[month - 1]} 2026"


def test_period_il_default_e_italiano():
    assert call("period", D(2026, 11, 10), D(2026, 11, 16)) == "10-16 nov 2026"


@pytest.mark.parametrize("locale", LOCALES)
def test_period_con_fine_prima_dell_inizio_solleva_value_error(locale):
    with pytest.raises(ValueError):
        call("period", D(2026, 11, 16), D(2026, 11, 10), locale=locale)


def test_period_usa_il_trattino_ascii():
    assert "-" in call("period", D(2026, 11, 10), D(2026, 11, 16))
    assert "–" not in call("period", D(2026, 11, 10), D(2026, 11, 16))
