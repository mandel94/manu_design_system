"""Test di `Column`, `format_value` e `to_csv` di `datakit/table.py` (fase rossa).

Sono la parte pura del pezzo tabella: non servono ne' Streamlit ne' AppTest.

- `Column(name, label=None, kind="text", decimals=None, rules=None, help=None)`:
  dataclass immutabile. `kind` e' uno tra text, number, percent, delta,
  delta_points, currency, compact, duration, date, signal. `name` vuoto,
  `kind` sconosciuto, kind signal senza `rules` e `rules` con un kind diverso
  da signal sono ValueError. `label` di default e' `name`.
- `format_value(value, column, locale="it")`: il testo di una cella, con i
  formattatori di `datakit.formats`. `decimals=None` vale 0 per number, 1 per
  percent/delta/delta_points, 2 per currency. Un valore mancante (None, NaN)
  diventa il testo di mancante ("n.d." in it, "n/a" in en). Un valore non
  numerico nei kind numerici e' un TypeError. Per signal il testo e' quello
  della regola scelta da `evaluate`, preceduto da un simbolo di testo per tono
  (mai solo colore, regola 14): good, bad, warning, info, neutral; nessuna
  regola vera -> stringa vuota.
- `to_csv(data, columns)`: stringa CSV dei soli dati mostrati, intestazioni =
  label, valori grezzi, separatore virgola, senza indice.

Il modulo si importa dentro i test (non a livello di file) cosi' ogni test
fallisce da solo se la funzionalita' manca.
"""

import csv
import dataclasses
import datetime
import io

import pytest

KINDS = [
    "text", "number", "percent", "delta", "delta_points",
    "currency", "compact", "duration", "date", "signal",
]
NUMERIC_KINDS = [
    "number", "percent", "delta", "delta_points", "currency", "compact", "duration",
]
NBSP = " "
# tono -> simbolo di testo davanti al testo della regola
TONE_SYMBOL = {
    "good": "✓ ",
    "bad": "✗ ",
    "warning": "⚠ ",
    "info": "ℹ ",
    "neutral": "– ",
}


# --------------------------------------------------------------- helper


def table_module():
    from datakit import table

    return table


def column(name="c", **kwargs):
    return table_module().Column(name, **kwargs)


def fmt(value, locale="it", **kwargs):
    """Testo di una cella: `Column` costruita con `kwargs`, poi `format_value`."""
    col = column(**kwargs)
    return table_module().format_value(value, col, locale=locale)


def rule(when, text, tone, icon=None):
    from datakit.signal import Rule

    return Rule(when, text, tone, icon)


def csv_rows(text):
    return list(csv.reader(io.StringIO(text)))


def articles():
    import pandas as pd

    return pd.DataFrame({
        "titolo": ["Alfa", "Beta, il secondo"],
        "utenti": [1234, 56],
        "eng": [52.34, 40.0],
        "extra": [1, 2],
    })


def article_columns():
    Column = table_module().Column
    return [
        Column("titolo", "Titolo"),
        Column("utenti", "Utenti attivi", "number"),
        Column("eng", "Engagement", "percent"),
    ]


# ------------------------------------------------------------ 1. Column


def test_column_e_una_dataclass_con_i_campi_in_ordine():
    Column = table_module().Column
    assert dataclasses.is_dataclass(Column)
    names = [f.name for f in dataclasses.fields(Column)]
    assert names == ["name", "label", "kind", "decimals", "rules", "help"]


def test_column_ha_i_valori_di_default():
    col = table_module().Column("titolo")
    assert col.name == "titolo"
    assert col.kind == "text"
    assert col.decimals is None
    assert col.rules is None
    assert col.help is None


def test_column_label_di_default_e_il_nome():
    assert table_module().Column("titolo").label == "titolo"


def test_column_label_esplicita_e_conservata():
    assert table_module().Column("titolo", label="Titolo dell'articolo").label == (
        "Titolo dell'articolo"
    )


def test_column_si_crea_con_argomenti_posizionali():
    col = table_module().Column("utenti", "Utenti attivi", "number")
    assert (col.name, col.label, col.kind) == ("utenti", "Utenti attivi", "number")


def test_column_e_immutabile():
    col = table_module().Column("titolo")
    with pytest.raises(dataclasses.FrozenInstanceError):
        col.name = "altro"


@pytest.mark.parametrize("kind", [k for k in KINDS if k != "signal"])
def test_column_accetta_ogni_kind(kind):
    assert table_module().Column("c", kind=kind).kind == kind


def test_column_signal_con_regole_e_valida_e_conserva_le_regole():
    Column = table_module().Column
    r = rule(lambda v: v > 1, "Alto", "good")
    col = Column("s", kind="signal", rules=[r])
    assert col.kind == "signal"
    assert list(col.rules) == [r]


def test_column_kind_sconosciuto_solleva_value_error_che_elenca_i_valori_ammessi():
    Column = table_module().Column
    with pytest.raises(ValueError) as info:
        Column("c", kind="colore")
    message = str(info.value)
    missing = [k for k in KINDS if k not in message]
    assert not missing, f"il messaggio non elenca {missing}: {message!r}"


@pytest.mark.parametrize("kind", ["", "NUMBER", None])
def test_column_kind_non_valido_solleva_value_error(kind):
    with pytest.raises(ValueError):
        table_module().Column("c", kind=kind)


def test_column_con_nome_vuoto_solleva_value_error():
    with pytest.raises(ValueError):
        table_module().Column("")


def test_column_signal_senza_regole_solleva_value_error():
    with pytest.raises(ValueError):
        table_module().Column("s", kind="signal")


@pytest.mark.parametrize("kind", [k for k in KINDS if k != "signal"])
def test_column_regole_con_un_kind_diverso_da_signal_solleva_value_error(kind):
    r = rule(lambda v: True, "Ok", "good")
    with pytest.raises(ValueError):
        table_module().Column("c", kind=kind, rules=[r])


# --------------------------------------------------- 2. format_value: testo


def test_text_mostra_il_valore_come_stringa():
    assert fmt("Ciao") == "Ciao"
    assert fmt(5) == "5"


def test_text_con_valore_mancante_mostra_il_testo_di_mancante():
    assert fmt(None) == "n.d."
    assert fmt(float("nan")) == "n.d."


def test_text_con_valore_mancante_in_inglese_mostra_n_a():
    assert fmt(None, locale="en") == "n/a"


# -------------------------------------------------- 3. format_value: numeri


def test_number_senza_decimali_di_default_usa_il_punto_delle_migliaia():
    assert fmt(1234.567, kind="number") == "1.235"
    assert fmt(1234567, kind="number") == "1.234.567"


def test_number_con_decimals_usa_la_virgola():
    assert fmt(1234.567, kind="number", decimals=2) == "1.234,57"


def test_number_in_inglese_inverte_i_separatori():
    assert fmt(1234.567, locale="en", kind="number", decimals=2) == "1,234.57"


def test_number_negativo_e_zero_non_mostra_meno_zero():
    assert fmt(-1234, kind="number") == "-1.234"
    assert fmt(-0.2, kind="number") == "0"


def test_number_accetta_i_tipi_numerici_di_numpy():
    import numpy as np

    assert fmt(np.int64(1234), kind="number") == "1.234"
    assert fmt(np.float64(12.5), kind="number", decimals=1) == "12,5"


def test_percent_ha_un_decimale_di_default_e_nessuno_spazio_prima_del_segno():
    assert fmt(12.34, kind="percent") == "12,3%"
    assert fmt(40.0, kind="percent") == "40,0%"


def test_percent_con_decimals_esplicito():
    assert fmt(12.34, kind="percent", decimals=0) == "12%"
    assert fmt(12.34, kind="percent", decimals=2) == "12,34%"
    assert fmt(12.5, kind="percent", decimals=0) == "13%"


def test_percent_in_inglese():
    assert fmt(0.24, locale="en", kind="percent", decimals=2) == "0.24%"


def test_delta_ha_sempre_il_segno_e_un_decimale_di_default():
    assert fmt(3.2, kind="delta") == "+3,2%"
    assert fmt(-1.1, kind="delta") == "-1,1%"


def test_delta_zero_si_dice_stabile():
    assert fmt(0, kind="delta") == "stabile"
    assert fmt(0, locale="en", kind="delta") == "stable"


def test_delta_con_decimals_esplicito():
    assert fmt(3.256, kind="delta", decimals=2) == "+3,26%"
    assert fmt(3.2, kind="delta", decimals=0) == "+3%"


def test_delta_points_it_e_en():
    assert fmt(3.2, kind="delta_points") == "+3,2 pt"
    assert fmt(-0.5, kind="delta_points") == "-0,5 pt"
    assert fmt(3.2, locale="en", kind="delta_points") == "+3.2 pp"


def test_currency_ha_due_decimali_di_default_e_lo_spazio_non_separabile():
    assert fmt(1234.5, kind="currency") == f"1.234,50{NBSP}€"


def test_currency_con_decimals_esplicito():
    assert fmt(1234.5, kind="currency", decimals=0) == f"1.235{NBSP}€"


def test_currency_in_inglese_mette_il_simbolo_davanti():
    assert fmt(1234.5, locale="en", kind="currency") == "€1,234.50"


def test_compact_abbrevia_con_un_decimale():
    assert fmt(229500, kind="compact") == "229,5k"
    assert fmt(1234567, kind="compact") == "1,2M"
    assert fmt(950, kind="compact") == "950"


def test_compact_in_inglese():
    assert fmt(229500, locale="en", kind="compact") == "229.5k"


def test_duration_da_secondi():
    assert fmt(48, kind="duration") == "48 s"
    assert fmt(108, kind="duration") == "1:48 min"
    assert fmt(3725, kind="duration") == "1:02:05 h"


@pytest.mark.parametrize("kind", NUMERIC_KINDS)
@pytest.mark.parametrize("locale, expected", [("it", "n.d."), ("en", "n/a")])
def test_i_kind_numerici_con_valore_mancante_mostrano_il_testo_di_mancante(
    kind, locale, expected
):
    assert fmt(None, locale=locale, kind=kind) == expected
    assert fmt(float("nan"), locale=locale, kind=kind) == expected


@pytest.mark.parametrize("kind", NUMERIC_KINDS)
def test_i_kind_numerici_con_un_valore_non_numerico_sollevano_type_error(kind):
    with pytest.raises(TypeError):
        fmt("abc", kind=kind)


def test_un_locale_sconosciuto_solleva_value_error():
    with pytest.raises(ValueError):
        fmt(1, locale="fr", kind="number")


# ----------------------------------------------------- 4. format_value: date


def test_date_it_e_en():
    assert fmt(datetime.date(2026, 11, 16), kind="date") == "16/11/2026"
    assert fmt(datetime.date(2026, 11, 16), locale="en", kind="date") == "2026-11-16"


def test_date_accetta_datetime_e_timestamp_di_pandas():
    import pandas as pd

    assert fmt(datetime.datetime(2026, 11, 16, 7, 30), kind="date") == "16/11/2026"
    assert fmt(pd.Timestamp("2026-11-16"), kind="date") == "16/11/2026"


def test_date_con_valore_mancante():
    assert fmt(None, kind="date") == "n.d."
    assert fmt(float("nan"), locale="en", kind="date") == "n/a"


def test_date_con_un_valore_che_non_e_una_data_solleva_type_error():
    with pytest.raises(TypeError):
        fmt("16/11/2026", kind="date")


# --------------------------------------------------- 5. format_value: signal


def articoli_rules():
    return [
        rule(lambda v: v >= 80, "Da spingere", "good"),
        rule(lambda v: v < 20, "Campione piccolo", "warning"),
    ]


def test_signal_mostra_il_testo_della_regola_con_il_simbolo_del_tono():
    assert fmt(90, kind="signal", rules=articoli_rules()) == "✓ Da spingere"
    assert fmt(10, kind="signal", rules=articoli_rules()) == "⚠ Campione piccolo"


@pytest.mark.parametrize("tone", list(TONE_SYMBOL))
def test_signal_ogni_tono_ha_il_suo_simbolo_di_testo(tone):
    rules = [rule(lambda v: True, "Testo", tone)]
    assert fmt(1, kind="signal", rules=rules) == f"{TONE_SYMBOL[tone]}Testo"


def test_signal_i_simboli_dei_toni_sono_tutti_diversi():
    texts = {
        tone: fmt(1, kind="signal", rules=[rule(lambda v: True, "T", tone)])
        for tone in TONE_SYMBOL
    }
    assert len(set(texts.values())) == len(TONE_SYMBOL), texts


def test_signal_non_e_mai_solo_colore_ogni_cella_ha_simbolo_e_testo():
    for tone in TONE_SYMBOL:
        text = fmt(1, kind="signal", rules=[rule(lambda v: True, "Spiegazione", tone)])
        assert text.endswith("Spiegazione"), text
        assert len(text) > len("Spiegazione"), f"manca il simbolo: {text!r}"


def test_signal_senza_regole_vere_e_una_stringa_vuota():
    assert fmt(50, kind="signal", rules=articoli_rules()) == ""


def test_signal_sceglie_la_prima_regola_vera():
    rules = [
        rule(lambda v: v > 0, "Positivo", "good"),
        rule(lambda v: v > 10, "Molto positivo", "good"),
    ]
    assert fmt(50, kind="signal", rules=rules) == "✓ Positivo"


def test_signal_usa_il_simbolo_del_tono_anche_con_un_icona_material_nella_regola():
    """Dentro un dataframe `:material/...` non si disegna: vale il simbolo del tono."""
    rules = [rule(lambda v: True, "Nuovo", "good", icon=":material/star:")]
    text = fmt(1, kind="signal", rules=rules)
    assert text == "✓ Nuovo"
    assert ":material" not in text


def test_signal_con_confronto_numerico_su_non_numero_non_solleva():
    """`evaluate` tratta il TypeError di `when` come regola falsa."""
    rules = [rule(lambda v: v > 100, "Enorme", "good")]
    assert fmt("abc", kind="signal", rules=rules) == ""


# ------------------------------------------------------------ 6. to_csv


def test_to_csv_restituisce_una_stringa():
    assert isinstance(table_module().to_csv(articles(), article_columns()), str)


def test_to_csv_ha_per_intestazioni_le_label():
    rows = csv_rows(table_module().to_csv(articles(), article_columns()))
    assert rows[0] == ["Titolo", "Utenti attivi", "Engagement"]


def test_to_csv_ha_i_valori_grezzi_e_non_quelli_formattati():
    rows = csv_rows(table_module().to_csv(articles(), article_columns()))
    assert rows[1] == ["Alfa", "1234", "52.34"]
    assert rows[2][1:] == ["56", "40.0"]


def test_to_csv_quota_i_valori_con_la_virgola():
    rows = csv_rows(table_module().to_csv(articles(), article_columns()))
    assert rows[2][0] == "Beta, il secondo"
    assert len(rows) == 3


def test_to_csv_non_ha_colonne_non_elencate_ne_l_indice():
    rows = csv_rows(table_module().to_csv(articles(), article_columns()))
    assert all(len(r) == 3 for r in rows), rows
    assert "extra" not in rows[0]


def test_to_csv_segue_l_ordine_di_columns_e_non_quello_del_dataframe():
    Column = table_module().Column
    columns = [Column("eng", "Engagement"), Column("titolo", "Titolo")]
    rows = csv_rows(table_module().to_csv(articles(), columns))
    assert rows[0] == ["Engagement", "Titolo"]
    assert rows[1] == ["52.34", "Alfa"]


def test_to_csv_con_dataframe_vuoto_ha_solo_le_intestazioni():
    articoli = articles().iloc[0:0]
    rows = csv_rows(table_module().to_csv(articoli, article_columns()))
    assert rows == [["Titolo", "Utenti attivi", "Engagement"]]


def test_to_csv_un_valore_mancante_non_diventa_il_testo_del_formattatore():
    import pandas as pd

    data = pd.DataFrame({"utenti": [1.0, None]})
    columns = [table_module().Column("utenti", "Utenti attivi", "number")]
    rows = csv_rows(table_module().to_csv(data, columns))
    assert rows[2][0] not in ("n.d.", "n/a")


def test_to_csv_per_la_colonna_signal_scrive_il_valore_grezzo_e_non_il_testo():
    import pandas as pd

    data = pd.DataFrame({"punteggio": [90, 10]})
    columns = [
        table_module().Column("punteggio", "Segnale", "signal", rules=articoli_rules())
    ]
    rows = csv_rows(table_module().to_csv(data, columns))
    assert rows == [["Segnale"], ["90"], ["10"]]


def test_to_csv_con_colonna_assente_solleva_key_error_con_il_nome():
    columns = [table_module().Column("inesistente", "Boh")]
    with pytest.raises(KeyError, match="inesistente"):
        table_module().to_csv(articles(), columns)


def test_to_csv_con_nomi_di_colonna_doppi_solleva_value_error():
    Column = table_module().Column
    with pytest.raises(ValueError):
        table_module().to_csv(articles(), [Column("titolo"), Column("titolo", "Ancora")])


def test_to_csv_con_dati_che_non_sono_un_dataframe_solleva_type_error():
    with pytest.raises(TypeError):
        table_module().to_csv([{"titolo": "Alfa"}], [table_module().Column("titolo")])
