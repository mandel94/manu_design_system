"""Test di `datakit/periods.py` (fase rossa): calcolo dei periodi e dei confronti.

Funzioni pure, solo libreria standard:

- `PRESETS`: i cinque preset ammessi.
- `preset_range(preset, today)`: (inizio, fine) inclusivi del preset.
- `previous_period(start, end)`: periodo di pari durata subito prima.
- `same_period_last_year(start, end)`: le stesse date un anno prima.
- `comparison_range(kind, start, end)`: "none"/None, "previous", "last_year".

Il modulo si importa dentro i test (non a livello di file) cosi' ogni test
fallisce da solo se la funzionalita' manca.
"""

from datetime import date, datetime

import pytest

PRESET_NAMES = ("last_7_days", "last_28_days", "last_week", "this_month", "last_month")


# --------------------------------------------------------------- helper


def periods():
    from datakit import periods as module

    return module


def d(text):
    """Data da 'AAAA-MM-GG'."""
    return date.fromisoformat(text)


def rng(first, last):
    return (d(first), d(last))


# ------------------------------------------------------------ 1. PRESETS


def test_presets_sono_i_cinque_preset_nell_ordine_atteso():
    assert periods().PRESETS == PRESET_NAMES


def test_presets_e_una_tupla():
    assert isinstance(periods().PRESETS, tuple)


# ------------------------------------------------------ 2. preset_range


# (oggi, preset, inizio atteso, fine attesa)
RANGE_CASES = [
    # mercoledi' 18 novembre 2026
    ("2026-11-18", "last_7_days", "2026-11-12", "2026-11-18"),
    ("2026-11-18", "last_28_days", "2026-10-22", "2026-11-18"),
    ("2026-11-18", "last_week", "2026-11-09", "2026-11-15"),
    ("2026-11-18", "this_month", "2026-11-01", "2026-11-18"),
    ("2026-11-18", "last_month", "2026-10-01", "2026-10-31"),
    # domenica 1 marzo 2026: fine settimana ISO e primo giorno del mese
    ("2026-03-01", "last_7_days", "2026-02-23", "2026-03-01"),
    ("2026-03-01", "last_28_days", "2026-02-02", "2026-03-01"),
    ("2026-03-01", "last_week", "2026-02-16", "2026-02-22"),
    ("2026-03-01", "this_month", "2026-03-01", "2026-03-01"),
    ("2026-03-01", "last_month", "2026-02-01", "2026-02-28"),
    # lunedi' 5 gennaio 2026: si attraversa il capodanno
    ("2026-01-05", "last_7_days", "2025-12-30", "2026-01-05"),
    ("2026-01-05", "last_28_days", "2025-12-09", "2026-01-05"),
    ("2026-01-05", "last_week", "2025-12-29", "2026-01-04"),
    ("2026-01-05", "this_month", "2026-01-01", "2026-01-05"),
    ("2026-01-05", "last_month", "2025-12-01", "2025-12-31"),
    # domenica 31 marzo 2024: anno bisestile, febbraio di 29 giorni
    ("2024-03-31", "last_7_days", "2024-03-25", "2024-03-31"),
    ("2024-03-31", "last_28_days", "2024-03-04", "2024-03-31"),
    ("2024-03-31", "last_week", "2024-03-18", "2024-03-24"),
    ("2024-03-31", "this_month", "2024-03-01", "2024-03-31"),
    ("2024-03-31", "last_month", "2024-02-01", "2024-02-29"),
    # lunedi' 16 novembre 2026: la settimana scorsa e' quella appena finita
    ("2026-11-16", "last_week", "2026-11-09", "2026-11-15"),
]


@pytest.mark.parametrize("today, preset, first, last", RANGE_CASES)
def test_preset_range_restituisce_inizio_e_fine_attesi(today, preset, first, last):
    assert periods().preset_range(preset, d(today)) == rng(first, last)


@pytest.mark.parametrize("preset", PRESET_NAMES)
def test_preset_range_restituisce_due_date_non_datetime(preset):
    start, end = periods().preset_range(preset, d("2026-11-18"))
    assert type(start) is date
    assert type(end) is date


@pytest.mark.parametrize("preset", PRESET_NAMES)
def test_preset_range_accetta_un_datetime_e_usa_la_data(preset):
    module = periods()
    expected = module.preset_range(preset, d("2026-11-18"))
    assert module.preset_range(preset, datetime(2026, 11, 18, 23, 59, 30)) == expected
    result = module.preset_range(preset, datetime(2026, 11, 18, 0, 0, 1))
    assert type(result[0]) is date and type(result[1]) is date


@pytest.mark.parametrize("preset", PRESET_NAMES)
def test_preset_range_ha_sempre_fine_non_prima_dell_inizio(preset):
    for today in ("2026-11-18", "2026-03-01", "2026-01-05", "2024-03-31", "2026-11-16"):
        start, end = periods().preset_range(preset, d(today))
        assert start <= end, (preset, today)


def test_preset_sconosciuto_solleva_value_error_che_elenca_i_valori_ammessi():
    with pytest.raises(ValueError) as info:
        periods().preset_range("ieri", d("2026-11-18"))
    message = str(info.value)
    for name in PRESET_NAMES:
        assert name in message, message


@pytest.mark.parametrize("today", ["2026-11-18", 20261118, None, 1.5])
def test_today_di_tipo_sbagliato_solleva_type_error(today):
    with pytest.raises(TypeError):
        periods().preset_range("last_7_days", today)


# --------------------------------------------------- 3. previous_period


def test_previous_period_di_una_settimana():
    assert periods().previous_period(d("2026-11-10"), d("2026-11-16")) == rng(
        "2026-11-03", "2026-11-09"
    )


def test_previous_period_di_un_giorno_solo():
    assert periods().previous_period(d("2026-11-16"), d("2026-11-16")) == rng(
        "2026-11-15", "2026-11-15"
    )


def test_previous_period_attraversa_il_mese():
    # 31 giorni: dal 1 al 31 marzo -> dal 29 gennaio al 28 febbraio.
    assert periods().previous_period(d("2026-03-01"), d("2026-03-31")) == rng(
        "2026-01-29", "2026-02-28"
    )


def test_previous_period_attraversa_l_anno():
    assert periods().previous_period(d("2026-01-01"), d("2026-01-10")) == rng(
        "2025-12-22", "2025-12-31"
    )


def test_previous_period_ha_la_stessa_durata_e_finisce_il_giorno_prima():
    from datetime import timedelta

    start, end = d("2026-10-14"), d("2026-11-18")
    prev_start, prev_end = periods().previous_period(start, end)
    assert prev_end == start - timedelta(days=1)
    assert (prev_end - prev_start) == (end - start)


def test_previous_period_con_fine_prima_dell_inizio_solleva_value_error():
    with pytest.raises(ValueError):
        periods().previous_period(d("2026-11-16"), d("2026-11-10"))


# ----------------------------------------------- 4. same_period_last_year


def test_same_period_last_year_sposta_di_un_anno():
    assert periods().same_period_last_year(d("2026-11-10"), d("2026-11-16")) == rng(
        "2025-11-10", "2025-11-16"
    )


def test_same_period_last_year_un_giorno_solo():
    assert periods().same_period_last_year(d("2026-11-16"), d("2026-11-16")) == rng(
        "2025-11-16", "2025-11-16"
    )


def test_same_period_last_year_29_febbraio_di_fine_diventa_28():
    assert periods().same_period_last_year(d("2024-02-01"), d("2024-02-29")) == rng(
        "2023-02-01", "2023-02-28"
    )


def test_same_period_last_year_29_febbraio_di_inizio_diventa_28():
    assert periods().same_period_last_year(d("2024-02-29"), d("2024-03-10")) == rng(
        "2023-02-28", "2023-03-10"
    )


def test_same_period_last_year_29_febbraio_giorno_singolo():
    assert periods().same_period_last_year(d("2028-02-29"), d("2028-02-29")) == rng(
        "2027-02-28", "2027-02-28"
    )


def test_same_period_last_year_restituisce_date():
    start, end = periods().same_period_last_year(d("2026-11-10"), d("2026-11-16"))
    assert type(start) is date and type(end) is date


def test_same_period_last_year_con_fine_prima_dell_inizio_solleva_value_error():
    with pytest.raises(ValueError):
        periods().same_period_last_year(d("2026-11-16"), d("2026-11-10"))


# -------------------------------------------------- 5. comparison_range


@pytest.mark.parametrize("kind", ["none", None])
def test_comparison_range_none_restituisce_none(kind):
    assert periods().comparison_range(kind, d("2026-11-10"), d("2026-11-16")) is None


def test_comparison_range_previous_usa_previous_period():
    module = periods()
    start, end = d("2026-11-10"), d("2026-11-16")
    assert module.comparison_range("previous", start, end) == rng("2026-11-03", "2026-11-09")
    assert module.comparison_range("previous", start, end) == module.previous_period(start, end)


def test_comparison_range_last_year_usa_same_period_last_year():
    module = periods()
    start, end = d("2026-11-10"), d("2026-11-16")
    assert module.comparison_range("last_year", start, end) == rng("2025-11-10", "2025-11-16")
    assert module.comparison_range("last_year", start, end) == module.same_period_last_year(
        start, end
    )


def test_comparison_range_sconosciuto_solleva_value_error_che_elenca_i_valori_ammessi():
    with pytest.raises(ValueError) as info:
        periods().comparison_range("boh", d("2026-11-10"), d("2026-11-16"))
    message = str(info.value)
    for name in ("none", "previous", "last_year"):
        assert name in message, message


@pytest.mark.parametrize("kind", ["previous", "last_year"])
def test_comparison_range_con_fine_prima_dell_inizio_solleva_value_error(kind):
    with pytest.raises(ValueError):
        periods().comparison_range(kind, d("2026-11-16"), d("2026-11-10"))
