"""Test di `data_table` in `datakit/table.py` (fase rossa), con AppTest.

`data_table(data, columns, *, key, locale="it", empty_message=None,
height=None, download_label=None, download_name="dati.csv", state=None,
state_message=None)` mostra un `pandas.DataFrame` con `st.dataframe`, passando
uno `Styler` (formatta la visualizzazione e tiene i valori numerici, quindi
l'ordinamento resta numerico). Dentro `st.container(key=f"ds-table-{key}")`.
Con 0 righe mostra `data_state("empty", ...)`; con `state` "loading" o "error"
mostra solo `data_state(...)`; con `download_label` un `st.download_button`
con il CSV dei dati mostrati.

Come si legge il rendering (scelta documentata)
-----------------------------------------------
AppTest 1.67 espone `at.dataframe[i].value` come DataFrame ricostruito dai byte
Arrow, cioe' i valori GREZZI: non i testi formattati dallo Styler, ne' gli
argomenti `column_config`/`height`. Quindi la strada piu' robusta e' questa:
lo script di prova sostituisce `st.dataframe` e `st.download_button` con
un involucro che registra gli argomenti e poi chiama la funzione vera (cosi'
il rendering reale con AppTest resta provato). Lo script ripristina sempre le
funzioni originali e scrive il registro in un `st.text("CAP=<json>")`, letto
dal test. Dello `Styler` registrato si leggono:

- le colonne di `styler.data` (intestazioni) e i loro valori grezzi (devono
  restare numeri);
- i testi mostrati, da `styler.to_html()` (celle `<td class="data ...">`).

Le intestazioni mostrate sono le colonne dello Styler, oppure l'eventuale
`label` di `column_config` (un'implementazione puo' scegliere l'una o l'altra
via); l'allineamento a destra si cerca in `column_config` con la chiave della
colonna dello Styler, del nome o della label. I valori numerici nello Styler e
i testi sono letti per POSIZIONE di colonna.

Il modulo si importa dentro lo script di prova: se manca `datakit/table.py`
lo script solleva e ogni test fallisce con l'eccezione dello script.
"""

import json
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

NBSP = " "

PRELUDE = '''
import contextlib
import datetime
import html
import json
import re

import pandas as pd
import streamlit as st
from pandas.io.formats.style import Styler

from datakit.signal import Rule
from datakit.table import Column, data_table

df = pd.DataFrame({
    "titolo": ["Alfa", "Beta", "Gamma"],
    "utenti": [1234, 56, 7],
    "eng": [52.34, 40.0, 12.5],
    "durata": [108, 48, 3725],
    "var": [3.2, -1.1, 0.0],
    "extra": [1, 2, 3],
})
cols = [
    Column("titolo", "Titolo"),
    Column("utenti", "Utenti attivi", "number"),
    Column("eng", "Engagement", "percent"),
    Column("durata", "Durata", "duration"),
    Column("var", "Variazione", "delta"),
]
punteggi = pd.DataFrame({"punteggio": [90, 10, 50]})
punteggi_cols = [
    Column("punteggio", "Segnale", "signal", rules=[
        Rule(lambda v: v >= 80, "Da spingere", "good"),
        Rule(lambda v: v < 20, "Campione piccolo", "warning"),
    ]),
]


@contextlib.contextmanager
def capture():
    calls = {"dataframe": [], "download": []}
    real_dataframe, real_download = st.dataframe, st.download_button

    def fake_dataframe(*args, **kwargs):
        calls["dataframe"].append((args, kwargs))
        return real_dataframe(*args, **kwargs)

    def fake_download(*args, **kwargs):
        calls["download"].append((args, kwargs))
        return real_download(*args, **kwargs)

    st.dataframe, st.download_button = fake_dataframe, fake_download
    try:
        yield calls
    finally:
        st.dataframe, st.download_button = real_dataframe, real_download


def display_of(styler):
    page = styler.to_html()
    cells = re.findall(r'<td[^>]*class="data[^"]*"[^>]*>(.*?)</td>', page, re.S)
    cells = [html.unescape(c) for c in cells]
    width = len(styler.data.columns)
    return [cells[i:i + width] for i in range(0, len(cells), width)]


def emit(calls):
    frames = []
    for args, kwargs in calls["dataframe"]:
        styler = args[0] if args else kwargs.get("data")
        config = kwargs.get("column_config") or {}
        entry = {
            "is_styler": isinstance(styler, Styler),
            "height": kwargs.get("height"),
            "column_config": {
                str(k): (dict(v) if isinstance(v, dict) else str(v))
                for k, v in config.items()
            },
        }
        if entry["is_styler"]:
            entry["columns"] = [str(c) for c in styler.data.columns]
            entry["raw"] = [
                styler.data.iloc[:, i].tolist() for i in range(styler.data.shape[1])
            ]
            entry["display"] = display_of(styler)
        frames.append(entry)
    downloads = []
    for args, kwargs in calls["download"]:
        label = args[0] if args else kwargs.get("label")
        content = args[1] if len(args) > 1 else kwargs.get("data")
        if isinstance(content, bytes):
            content = content.decode("utf-8")
        downloads.append({
            "label": label,
            "data": content,
            "file_name": kwargs.get("file_name"),
            "mime": kwargs.get("mime"),
            "key": kwargs.get("key"),
        })
    st.text("CAP=" + json.dumps({"dataframes": frames, "downloads": downloads}, default=str))
'''


# --------------------------------------------------------------- helper


def build(body):
    inner = textwrap.indent(textwrap.dedent(body).strip("\n"), "    ")
    return PRELUDE + "\nwith capture() as calls:\n" + inner + "\n    emit(calls)\n"


def run(body):
    return AppTest.from_string(build(body), default_timeout=20).run()


def captured(at):
    assert not at.exception, [e.value for e in at.exception]
    found = [t.value for t in at.text if t.value.startswith("CAP=")]
    assert len(found) == 1, f"attesa una riga CAP=, trovate {len(found)}"
    return json.loads(found[0][len("CAP="):])


def shot(body):
    """Esegue lo script e restituisce (at, registro)."""
    at = run(body)
    return at, captured(at)


def only_frame(cap):
    assert len(cap["dataframes"]) == 1, f"attesa una st.dataframe, viste {len(cap['dataframes'])}"
    frame = cap["dataframes"][0]
    assert frame["is_styler"], "st.dataframe deve ricevere uno Styler (valori numerici + testo formattato)"
    return frame


def has_key(at, key):
    try:
        at.get_by_key(key)
    except KeyError:
        return False
    return True


def types_inside(at, key):
    return [getattr(n, "type", None) for n in at.get_by_key(key)]


def keys_inside(at, key):
    return [getattr(n, "key", None) for n in at.get_by_key(key)]


def captions(at):
    return [c.value for c in at.caption]


def error_of(call):
    """(tipo, messaggio) dell'eccezione sollevata da `call` (una riga), o None."""
    at = run(f"""
        try:
            {call}
        except Exception as exc:
            st.text(f"ERR={{type(exc).__name__}}|{{exc}}")
    """)
    assert not at.exception, [e.value for e in at.exception]
    found = [t.value for t in at.text if t.value.startswith("ERR=")]
    if not found:
        return None
    kind, _, message = found[0][len("ERR="):].partition("|")
    return kind, message


def shown_headers(frame):
    """Intestazioni mostrate: la `label` di column_config se c'e', altrimenti la colonna."""
    headers = []
    for column in frame["columns"]:
        config = frame["column_config"].get(column)
        label = config.get("label") if isinstance(config, dict) else None
        headers.append(label or column)
    return headers


def alignment_of(frame, *keys):
    for key in keys:
        config = frame["column_config"].get(key)
        if isinstance(config, dict) and config.get("alignment") is not None:
            return config["alignment"]
    return None


EXPECTED_ROWS = [
    ["Alfa", "1.234", "52,3%", "1:48 min", "+3,2%"],
    ["Beta", "56", "40,0%", "48 s", "-1,1%"],
    ["Gamma", "7", "12,5%", "1:02:05 h", "stabile"],
]
EXPECTED_HEADERS = ["Titolo", "Utenti attivi", "Engagement", "Durata", "Variazione"]

# Una riga con ogni kind: (nome, label, kind)
WIDE_SCRIPT = """
    wide = pd.DataFrame({
        "t": ["a"], "n": [1234.5], "p": [12.34], "d": [3.2], "dp": [1.1],
        "cur": [10.0], "co": [229500], "du": [108],
        "dt": [datetime.date(2026, 11, 16)], "s": [90],
    })
    wide_cols = [
        Column("t", "T"),
        Column("n", "N", "number"),
        Column("p", "P", "percent"),
        Column("d", "D", "delta"),
        Column("dp", "DP", "delta_points"),
        Column("cur", "Cur", "currency"),
        Column("co", "Co", "compact"),
        Column("du", "Du", "duration"),
        Column("dt", "Dt", "date"),
        Column("s", "S", "signal", rules=[Rule(lambda v: v >= 80, "Da spingere", "good")]),
    ]
    data_table(wide, wide_cols, key="w"%(LOCALE)s)
"""
WIDE_NAMES = ["t", "n", "p", "d", "dp", "cur", "co", "du", "dt", "s"]
WIDE_LABELS = ["T", "N", "P", "D", "DP", "Cur", "Co", "Du", "Dt", "S"]
NUMERIC_POSITIONS = [1, 2, 3, 4, 5, 6, 7]  # number ... duration


# ------------------------------------------------------- 1. rendering base


def test_la_tabella_si_renderizza_senza_eccezioni():
    at = run('data_table(df, cols, key="t")')
    assert not at.exception, [e.value for e in at.exception]


def test_la_tabella_mostra_una_sola_st_dataframe_con_le_righe_dei_dati():
    at, cap = shot('data_table(df, cols, key="t")')
    only_frame(cap)
    assert len(at.dataframe) == 1
    assert len(at.dataframe[0].value) == 3


def test_la_tabella_passa_uno_styler_a_st_dataframe():
    _, cap = shot('data_table(df, cols, key="t")')
    assert only_frame(cap)["is_styler"]


def test_le_intestazioni_sono_le_label():
    _, cap = shot('data_table(df, cols, key="t")')
    assert shown_headers(only_frame(cap)) == EXPECTED_HEADERS


def test_i_valori_sono_formattati_con_i_formattatori_del_datakit():
    _, cap = shot('data_table(df, cols, key="t")')
    assert only_frame(cap)["display"] == EXPECTED_ROWS


def test_i_valori_numerici_restano_numeri_per_l_ordinamento():
    _, cap = shot('data_table(df, cols, key="t")')
    raw = only_frame(cap)["raw"]
    assert raw[0] == ["Alfa", "Beta", "Gamma"]
    assert raw[1] == [1234, 56, 7]
    assert raw[2] == [52.34, 40.0, 12.5]
    assert raw[3] == [108, 48, 3725]
    assert raw[4] == [3.2, -1.1, 0.0]
    for column in raw[1:]:
        assert all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in column), column


def test_le_colonne_non_elencate_non_sono_mostrate():
    _, cap = shot('data_table(df, cols, key="t")')
    frame = only_frame(cap)
    assert len(frame["columns"]) == 5
    assert "extra" not in frame["columns"]
    assert all(len(row) == 5 for row in frame["display"])


def test_le_colonne_seguono_l_ordine_di_columns_e_non_quello_del_dataframe():
    _, cap = shot('data_table(df, cols[::-1], key="t")')
    frame = only_frame(cap)
    assert shown_headers(frame) == EXPECTED_HEADERS[::-1]
    assert frame["display"][0] == EXPECTED_ROWS[0][::-1]


def test_un_dataframe_con_piu_colonne_di_quelle_elencate_mostra_solo_le_elencate():
    _, cap = shot('data_table(df, cols[:2], key="t")')
    frame = only_frame(cap)
    assert shown_headers(frame) == EXPECTED_HEADERS[:2]
    assert frame["display"] == [row[:2] for row in EXPECTED_ROWS]


def test_la_tabella_non_modifica_il_dataframe_dell_utente():
    at = run("""
        before = df.copy(deep=True)
        data_table(df, cols, key="t")
        st.text(f"SAME={df.equals(before) and list(df.columns) == list(before.columns)}")
    """)
    assert not at.exception, [e.value for e in at.exception]
    assert [t.value for t in at.text if t.value.startswith("SAME=")] == ["SAME=True"]


# ---------------------------------------------------- 2. ogni kind, locale


def test_ogni_kind_e_formattato_nella_stessa_riga():
    _, cap = shot(WIDE_SCRIPT % {"LOCALE": ""})
    frame = only_frame(cap)
    assert frame["display"] == [[
        "a", "1.235", "12,3%", "+3,2%", "+1,1 pt", f"10,00{NBSP}€",
        "229,5k", "1:48 min", "16/11/2026", "✓ Da spingere",
    ]]


def test_il_locale_en_cambia_i_formati():
    _, cap = shot(WIDE_SCRIPT % {"LOCALE": ', locale="en"'})
    assert only_frame(cap)["display"] == [[
        "a", "1,235", "12.3%", "+3.2%", "+1.1 pp", "€10.00",
        "229.5k", "1:48 min", "2026-11-16", "✓ Da spingere",
    ]]


def test_decimals_della_colonna_arriva_al_formattatore():
    _, cap = shot("""
        wide = pd.DataFrame({"n": [1234.567], "p": [12.34]})
        wide_cols = [
            Column("n", "N", "number", decimals=2),
            Column("p", "P", "percent", decimals=0),
        ]
        data_table(wide, wide_cols, key="w")
    """)
    assert only_frame(cap)["display"] == [["1.234,57", "12%"]]


def test_i_valori_mancanti_mostrano_il_testo_di_mancante():
    _, cap = shot("""
        gap = pd.DataFrame({
            "t": ["a", None],
            "n": [1.0, None],
            "d": [datetime.date(2026, 11, 16), None],
        })
        gap_cols = [Column("t", "T"), Column("n", "N", "number"), Column("d", "D", "date")]
        data_table(gap, gap_cols, key="g")
    """)
    display = only_frame(cap)["display"]
    assert display[0] == ["a", "1", "16/11/2026"]
    assert display[1] == ["n.d.", "n.d.", "n.d."]


def test_i_valori_mancanti_in_inglese_mostrano_n_a():
    _, cap = shot("""
        gap = pd.DataFrame({"n": [1.0, None]})
        data_table(gap, [Column("n", "N", "number")], key="g", locale="en")
    """)
    assert only_frame(cap)["display"] == [["1"], ["n/a"]]


def test_la_colonna_segnale_mostra_testo_e_simbolo_e_vuoto_senza_regola():
    _, cap = shot('data_table(punteggi, punteggi_cols, key="s")')
    frame = only_frame(cap)
    assert frame["display"] == [["✓ Da spingere"], ["⚠ Campione piccolo"], [""]]
    assert frame["raw"] == [[90, 10, 50]], "il valore grezzo della colonna segnale resta numerico"


# ------------------------------------------------------ 3. allineamento


def test_le_colonne_numeriche_sono_allineate_a_destra():
    _, cap = shot(WIDE_SCRIPT % {"LOCALE": ""})
    frame = only_frame(cap)
    missing = []
    for pos in NUMERIC_POSITIONS:
        found = alignment_of(
            frame, frame["columns"][pos], WIDE_NAMES[pos], WIDE_LABELS[pos]
        )
        if found != "right":
            missing.append((WIDE_LABELS[pos], found))
    assert not missing, f"colonne numeriche non allineate a destra: {missing}"


def test_le_colonne_di_testo_non_sono_allineate_a_destra():
    _, cap = shot(WIDE_SCRIPT % {"LOCALE": ""})
    frame = only_frame(cap)
    found = alignment_of(frame, frame["columns"][0], WIDE_NAMES[0], WIDE_LABELS[0])
    assert found != "right", found


# --------------------------------------------------- 4. contenitore e chiave


def test_la_tabella_sta_nel_contenitore_ds_table_key():
    at = run('data_table(df, cols, key="t")')
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-table-t")
    assert "dataframe" in types_inside(at, "ds-table-t")


def test_la_chiave_cambia_il_nome_del_contenitore():
    at = run('data_table(df, cols, key="altra")')
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-table-altra")
    assert not has_key(at, "ds-table-t")


def test_due_tabelle_con_chiavi_diverse_hanno_due_contenitori():
    at = run("""
        data_table(df, cols, key="a")
        data_table(df, cols, key="b")
    """)
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-table-a") and has_key(at, "ds-table-b")
    assert len(at.dataframe) == 2


# --------------------------------------------------------------- 5. altezza


def test_height_passa_a_st_dataframe():
    _, cap = shot('data_table(df, cols, key="t", height=240)')
    assert only_frame(cap)["height"] == 240


def test_senza_height_st_dataframe_non_riceve_un_altezza():
    _, cap = shot('data_table(df, cols, key="t")')
    assert only_frame(cap)["height"] is None


# ----------------------------------------------------------- 6. tabella vuota


EMPTY = 'data_table(df.iloc[0:0], cols, key="t"%s)'


def test_la_tabella_vuota_non_mostra_la_tabella_ma_lo_stato_vuoto():
    at, cap = shot(EMPTY % "")
    assert cap["dataframes"] == []
    assert len(at.dataframe) == 0
    assert has_key(at, "ds-state-empty-t__state")


def test_la_tabella_vuota_usa_il_messaggio_di_default_del_kind():
    from datakit.states import DEFAULT_TEXTS

    at = run(EMPTY % "")
    assert not at.exception, [e.value for e in at.exception]
    assert DEFAULT_TEXTS["empty"]["message"] in captions(at)


def test_la_tabella_vuota_usa_empty_message_quando_c_e():
    from datakit.states import DEFAULT_TEXTS

    at = run(EMPTY % ', empty_message="Nessun articolo per questi filtri"')
    assert not at.exception, [e.value for e in at.exception]
    assert "Nessun articolo per questi filtri" in captions(at)
    assert DEFAULT_TEXTS["empty"]["message"] not in captions(at)


def test_lo_stato_vuoto_sta_dentro_il_contenitore_della_tabella():
    at = run(EMPTY % "")
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-table-t")
    assert "ds-state-empty-t__state" in keys_inside(at, "ds-table-t")


def test_la_tabella_vuota_non_ha_il_pulsante_di_download():
    at, cap = shot(EMPTY % ', download_label="Esporta CSV"')
    assert len(at.download_button) == 0
    assert cap["downloads"] == []


def test_un_dataframe_vuoto_con_le_colonne_giuste_non_solleva():
    at = run("""
        vuoto = pd.DataFrame({"titolo": [], "utenti": []})
        data_table(vuoto, [Column("titolo", "Titolo"), Column("utenti", "U", "number")], key="v")
    """)
    assert not at.exception, [e.value for e in at.exception]
    assert has_key(at, "ds-state-empty-v__state")


# ---------------------------------------------------------------- 7. stati


@pytest.mark.parametrize("state", ["loading", "error"])
def test_con_state_mostra_solo_lo_stato_al_posto_della_tabella(state):
    at, cap = shot(f'data_table(df, cols, key="t", state="{state}")')
    assert cap["dataframes"] == []
    assert len(at.dataframe) == 0
    assert has_key(at, f"ds-state-{state}-t__state")


@pytest.mark.parametrize("state", ["loading", "error"])
def test_lo_stato_sta_dentro_il_contenitore_della_tabella(state):
    at = run(f'data_table(df, cols, key="t", state="{state}")')
    assert not at.exception, [e.value for e in at.exception]
    assert f"ds-state-{state}-t__state" in keys_inside(at, "ds-table-t")


def test_state_loading_usa_il_titolo_di_default():
    from datakit.states import DEFAULT_TEXTS

    at = run('data_table(df, cols, key="t", state="loading")')
    assert not at.exception, [e.value for e in at.exception]
    title = DEFAULT_TEXTS["loading"]["title"]
    assert any(title in m.value for m in at.markdown), [m.value for m in at.markdown]


def test_state_message_arriva_allo_stato():
    at = run('data_table(df, cols, key="t", state="error", state_message="Il server non risponde")')
    assert not at.exception, [e.value for e in at.exception]
    assert "Il server non risponde" in captions(at)


@pytest.mark.parametrize("state", ["loading", "error"])
def test_con_state_non_c_e_il_pulsante_di_download(state):
    at, cap = shot(f'data_table(df, cols, key="t", state="{state}", download_label="Esporta CSV")')
    assert len(at.download_button) == 0
    assert cap["downloads"] == []


def test_senza_state_la_tabella_si_vede_normalmente():
    at, cap = shot('data_table(df, cols, key="t", state=None)')
    only_frame(cap)
    assert not has_key(at, "ds-state-loading-t__state")
    assert not has_key(at, "ds-state-error-t__state")
    assert not has_key(at, "ds-state-empty-t__state")


# --------------------------------------------------------------- 8. download


def test_senza_download_label_non_c_e_il_pulsante():
    at, cap = shot('data_table(df, cols, key="t")')
    assert len(at.download_button) == 0
    assert cap["downloads"] == []


def test_con_download_label_c_e_un_pulsante_con_la_chiave_attesa():
    at = run('data_table(df, cols, key="t", download_label="Esporta CSV")')
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.download_button) == 1
    button = at.download_button[0]
    assert button.label == "Esporta CSV"
    assert button.key == "t__download"


def test_il_pulsante_sta_dentro_il_contenitore_e_sotto_la_tabella():
    at = run('data_table(df, cols, key="t", download_label="Esporta CSV")')
    assert not at.exception, [e.value for e in at.exception]
    inside = types_inside(at, "ds-table-t")
    assert "download_button" in inside
    assert inside.index("dataframe") < inside.index("download_button")


def test_il_download_ha_nome_file_e_mime_di_default():
    _, cap = shot('data_table(df, cols, key="t", download_label="Esporta CSV")')
    (download,) = cap["downloads"]
    assert download["file_name"] == "dati.csv"
    assert download["mime"] == "text/csv"
    assert download["label"] == "Esporta CSV"
    assert download["key"] == "t__download"


def test_download_name_cambia_il_nome_del_file():
    _, cap = shot('data_table(df, cols, key="t", download_label="Esporta", download_name="articoli.csv")')
    assert cap["downloads"][0]["file_name"] == "articoli.csv"


def test_il_csv_ha_le_label_come_intestazioni_e_i_valori_grezzi():
    import csv
    import io

    _, cap = shot('data_table(df, cols, key="t", download_label="Esporta CSV")')
    rows = list(csv.reader(io.StringIO(cap["downloads"][0]["data"])))
    assert rows[0] == EXPECTED_HEADERS
    assert rows[1] == ["Alfa", "1234", "52.34", "108", "3.2"]
    assert rows[2][1:] == ["56", "40.0", "48", "-1.1"]
    assert rows[3][1:] == ["7", "12.5", "3725", "0.0"]
    assert len(rows) == 4


def test_il_csv_non_ha_le_colonne_non_mostrate():
    _, cap = shot('data_table(df, cols, key="t", download_label="Esporta CSV")')
    header = cap["downloads"][0]["data"].splitlines()[0]
    assert "extra" not in header


def test_il_csv_e_uguale_a_quello_di_to_csv():
    at = run("""
        from datakit.table import to_csv
        data_table(df, cols, key="t", download_label="Esporta CSV")
        st.text("EXPECTED=" + json.dumps(to_csv(df, cols)))
    """)
    cap = captured(at)
    expected = [json.loads(t.value[len("EXPECTED="):]) for t in at.text if t.value.startswith("EXPECTED=")]
    assert [d["data"] for d in cap["downloads"]] == expected


# ------------------------------------------------------------ 9. validazione


def test_dati_che_non_sono_un_dataframe_sollevano_type_error():
    found = error_of('data_table([{"titolo": "Alfa"}], cols[:1], key="t")')
    assert found is not None, "nessuna eccezione"
    assert found[0] == "TypeError", found


def test_una_colonna_elencata_ma_assente_solleva_key_error_con_il_nome():
    found = error_of('data_table(df, [Column("inesistente", "Boh")], key="t")')
    assert found is not None, "nessuna eccezione"
    assert found[0] == "KeyError", found
    assert "inesistente" in found[1]


def test_nomi_di_colonna_doppi_sollevano_value_error():
    found = error_of('data_table(df, [Column("titolo"), Column("titolo", "Ancora")], key="t")')
    assert found is not None, "nessuna eccezione"
    assert found[0] == "ValueError", found


def test_uno_state_non_valido_solleva_value_error():
    found = error_of('data_table(df, cols, key="t", state="boh")')
    assert found is not None, "nessuna eccezione"
    assert found[0] == "ValueError", found


@pytest.mark.parametrize("state", ["empty", "partial"])
def test_state_empty_e_partial_non_sono_ammessi(state):
    """`state` ammette solo None, loading, error: l'altro stato e' un ValueError."""
    found = error_of(f'data_table(df, cols, key="t", state="{state}")')
    assert found is not None, "nessuna eccezione"
    assert found[0] == "ValueError", found
