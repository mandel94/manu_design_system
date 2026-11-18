"""Pagina Streamlit che mostra la tabella e i grafici del datakit.

Si apre dalla galleria: `streamlit run gallery/app.py`. Colori e misure
arrivano dai token tramite il core; la pagina non definisce stili propri e
legge ogni testo visibile con `t(...)`. I valori di esempio sono scritti qui.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from datakit import Column, Rule, bar_chart, data_table, line_chart  # noqa: E402
from gallery.texts import t  # noqa: E402

# Articoli di esempio: titolo, categoria, utenti attivi, engagement %,
# durata in secondi, variazione % e punteggio per il segnale.
ARTICLES = pd.DataFrame(
    {
        "titolo": [
            "Dieci scarpe da corsa per l'autunno",
            "Come scegliere una borsa da viaggio",
            "Il cappello giusto per ogni viso",
            "Prova su strada: le nuove sneaker",
            "Guida ai saldi di fine stagione",
            "Sette idee per un regalo utile",
            "Intervista a una stilista emergente",
        ],
        "categoria": ["Guide", "Guide", "Guide", "Recensioni", "Notizie", "Guide", "Notizie"],
        "utenti": [12340, 8420, 5130, 3210, 1850, 6740, 240],
        "engagement": [52.3, 41.8, 38.0, 29.4, 22.1, 47.6, 12.9],
        "durata": [108, 95, 3725, 142, 48, 210, 76],
        "variazione": [3.2, -1.1, 0.0, 8.5, -4.3, 1.9, None],
        "punteggio": [92, 85, 64, 47, 15, 71, 8],
    }
)

# Utenti attivi per settimana e categoria (da lunedì 14 settembre): le colonne
# hanno i nomi che compaiono nei tooltip dei grafici.
WEEK = t("label.chart_week")
RANK = t("label.chart_rank")
CATEGORY = t("label.table_category")
USERS = t("label.table_users")
CHANGE = t("label.table_change")
DURATION = t("label.table_duration")

WEEKS = pd.date_range("2026-09-14", periods=8, freq="7D")
WEEKLY_USERS = {
    "Guide": [9200, 9600, 9400, 10100, 10800, 10500, 11300, 11900],
    "Recensioni": [4100, 4000, 4300, 4200, 4600, 4500, 4400, 4800],
    "Notizie": [2100, 2000, 2300, 2900, 3600, 4300, 5200, 6100],
}
WEEKLY = pd.DataFrame(
    {
        WEEK: [week for _ in WEEKLY_USERS for week in WEEKS],
        CATEGORY: [name for name in WEEKLY_USERS for _ in WEEKS],
        USERS: [value for values in WEEKLY_USERS.values() for value in values],
    }
)
WEEKLY_TOTAL = WEEKLY.groupby(WEEK, as_index=False)[USERS].sum()
# Posizione in classifica di un articolo, una per settimana.
WEEKLY_RANK = pd.DataFrame({WEEK: WEEKS, RANK: [8, 7, 7, 5, 4, 4, 3, 2]})
# Ultima settimana per categoria: utenti attivi, variazione % e durata in secondi.
BY_CATEGORY = pd.DataFrame(
    {
        CATEGORY: ["Guide", "Notizie", "Recensioni", "Video", "Interviste"],
        USERS: [11900, 6100, 4800, 3300, 2400],
        CHANGE: [5.3, 17.3, 9.1, -4.2, -11.5],
        DURATION: [195, 62, 148, 275, 232],
    }
)


def columns():
    """Le colonne della tabella di esempio, una per ogni tipo di valore."""
    return [
        Column("titolo", t("label.table_title")),
        Column("categoria", t("label.table_category")),
        Column("utenti", t("label.table_users"), "number"),
        Column("engagement", t("label.table_engagement"), "percent"),
        Column("durata", t("label.table_duration"), "duration"),
        Column("variazione", t("label.table_change"), "delta"),
        Column(
            "punteggio",
            t("label.table_signal"),
            "signal",
            rules=[
                Rule(lambda v: v >= 80, t("label.table_push"), "good"),
                Rule(lambda v: v < 20, t("label.signal_sample"), "warning"),
            ],
        ),
    ]


def _case(label_key):
    """Nome del caso mostrato sopra l'esempio."""
    st.caption(t(label_key))


def render_table():
    st.subheader(t("title.data_table"))
    data_table(
        ARTICLES,
        columns(),
        key="demo_table",
        download_label=t("button.download_csv"),
        download_name="articoli.csv",
    )
    _case("label.state_loading")
    data_table(ARTICLES, columns(), key="demo_table_loading", state="loading")
    _case("label.state_empty")
    data_table(
        ARTICLES.iloc[0:0],
        columns(),
        key="demo_table_empty",
        empty_message=t("empty.table_articles"),
    )


def render_line_charts():
    st.subheader(t("title.data_chart_line"))
    line_chart(
        WEEKLY,
        x=WEEK,
        y=USERS,
        series=CATEGORY,
        key="line-series",
        summary=t("caption.chart_line_series"),
    )
    line_chart(
        WEEKLY_TOTAL,
        x=WEEK,
        y=USERS,
        band=(16000, 20000),
        annotations=[(WEEKS[4], t("label.chart_launch"))],
        key="line-total",
        summary=t("caption.chart_line_total"),
    )
    line_chart(
        WEEKLY_RANK,
        x=WEEK,
        y=RANK,
        reverse_y=True,
        key="line-rank",
        summary=t("caption.chart_line_rank"),
    )


def render_bar_charts():
    st.subheader(t("title.data_chart_bar"))
    bar_chart(
        BY_CATEGORY,
        category=CATEGORY,
        value=USERS,
        key="bar-category",
        summary=t("caption.chart_bar_category"),
    )
    bar_chart(
        BY_CATEGORY,
        category=CATEGORY,
        value=CHANGE,
        value_format="delta",
        color_by_sign=True,
        key="bar-change",
        summary=t("caption.chart_bar_change"),
    )
    bar_chart(
        BY_CATEGORY,
        category=CATEGORY,
        value=DURATION,
        value_format="duration",
        horizontal=False,
        key="bar-duration",
        summary=t("caption.chart_bar_duration"),
    )


def main():
    st.title(t("title.data_views_page"))
    st.write(t("body.data_views_intro"))
    render_table()
    render_line_charts()
    render_bar_charts()


main()
