"""Pagina Streamlit che mostra il template `dashboard` riempito con i pezzi del datakit.

Si apre dalla galleria: `streamlit run gallery/app.py`. Colori e misure
arrivano dai token tramite il core; la pagina non definisce stili propri e
legge ogni testo visibile con `t(...)`. I dati (articoli, categorie e utenti
attivi per giorno) sono di esempio, generati qui con una formula semplice.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from datakit import (  # noqa: E402
    Column,
    Filter,
    bar_chart,
    data_table,
    filter_bar,
    formats,
    kpi,
    line_chart,
    period_selector,
)
from gallery.texts import t  # noqa: E402
from templates import Section, dashboard  # noqa: E402

PERIOD_KEY = "demo_dash_period"
FILTERS_KEY = "demo_dash_filters"

CATEGORIES = ("Guide", "Recensioni", "Notizie")
# Articoli di esempio: titolo, categoria, giorni dalla pubblicazione e utenti attivi base.
ARTICLE_SPECS = [
    ("Dieci scarpe da corsa per l'autunno", "Guide", 400, 320),
    ("Come scegliere una borsa da viaggio", "Guide", 300, 210),
    ("Il cappello giusto per ogni viso", "Guide", 200, 140),
    ("Prova su strada: le nuove sneaker", "Recensioni", 120, 90),
    ("Guida ai saldi di fine stagione", "Notizie", 60, 60),
    ("Sette idee per un regalo utile", "Guide", 25, 180),
    ("Intervista a una stilista emergente", "Notizie", 9, 40),
]

DAY = t("label.template_day")
USERS = t("label.table_users")
CATEGORY = t("label.table_category")


def build_articles(today):
    """Una riga per articolo e giorno, dalla pubblicazione a oggi, senza casualità."""
    rows = []
    for index, (title, category, age, base) in enumerate(ARTICLE_SPECS):
        for back in range(age, -1, -1):
            day = today - timedelta(days=back)
            wobble = (day.toordinal() * (index + 2)) % 7
            drift = ((day.toordinal() // 7) * (index + 1)) % 9
            users = base + (base // 10) * wobble + (base // 20) * drift
            seconds = 60 + 20 * index + 6 * ((day.toordinal() + index) % 5)
            rows.append((day, title, category, users, seconds))
    frame = pd.DataFrame(rows, columns=["giorno", "titolo", "categoria", "utenti", "durata"])
    frame["giorno"] = pd.to_datetime(frame["giorno"])
    return frame


ARTICLES = build_articles(date.today())


def matching(search, category):
    """Gli articoli che passano la ricerca per titolo e la categoria."""
    frame = ARTICLES
    if search and search.strip():
        frame = frame[frame["titolo"].str.contains(search.strip(), case=False, regex=False)]
    if category:
        frame = frame[frame["categoria"] == category]
    return frame


def in_period(frame, start, end):
    return frame[(frame["giorno"] >= pd.Timestamp(start)) & (frame["giorno"] <= pd.Timestamp(end))]


def controls():
    """Periodo e filtri; restituisce ciò che serve a KPI e sezioni (il `ctx`)."""
    selection = period_selector(PERIOD_KEY, today=date.today())
    values = filter_bar(
        FILTERS_KEY,
        [
            Filter(
                "ricerca",
                t("label.filter_search"),
                kind="search",
                placeholder=t("placeholder.template_search"),
            ),
            Filter("categoria", t("label.filter_category"), options=CATEGORIES),
        ],
    )
    articles = matching(values["ricerca"], values["categoria"])
    previous = None
    reference = None
    if selection.compare_start is not None:
        previous = in_period(articles, selection.compare_start, selection.compare_end)
        reference = t(
            "caption.template_ref_last_year"
            if selection.compare == "last_year"
            else "caption.template_ref_previous"
        )
    return {
        "current": in_period(articles, selection.start, selection.end),
        "previous": previous,
        "reference": reference,
    }


def change_between(current, previous):
    """Variazione % rispetto al periodo di confronto; None se non si può calcolare."""
    if current is None or previous is None or not previous:
        return None
    return (float(current) - float(previous)) / float(previous) * 100


def daily_users(frame):
    if frame.empty:
        return None
    return float(frame.groupby("giorno")["utenti"].sum().mean())


def mean_duration(frame):
    if frame.empty:
        return None
    return float(frame["durata"].mean())


def articles_read(frame):
    if frame.empty:
        return None
    return int(frame["titolo"].nunique())


def kpi_card(label_key, key, measure, show):
    """Un KPI: valore del periodo e variazione sul confronto."""

    def render(ctx):
        current = measure(ctx["current"])
        previous = None if ctx["previous"] is None else measure(ctx["previous"])
        change = change_between(current, previous)
        kpi(
            t(label_key),
            show(current),
            key=key,
            change=change,
            change_text=None if change is None else formats.delta(change),
            reference=ctx["reference"],
        )

    return render


def render_line(ctx):
    daily = ctx["current"].groupby("giorno", as_index=False)["utenti"].sum()
    line_chart(
        daily.rename(columns={"giorno": DAY, "utenti": USERS}),
        x=DAY,
        y=USERS,
        key="line-dash-users",
        summary=t("caption.template_summary_line"),
    )


def render_bar(ctx):
    by_category = ctx["current"].groupby("categoria", as_index=False)["utenti"].sum()
    bar_chart(
        by_category.rename(columns={"categoria": CATEGORY, "utenti": USERS}),
        category=CATEGORY,
        value=USERS,
        key="bar-dash-category",
        summary=t("caption.template_summary_bar"),
    )


def render_table(ctx):
    rows = ctx["current"].groupby("titolo", as_index=False).agg(
        utenti=("utenti", "sum"), durata=("durata", "mean")
    )
    before = {} if ctx["previous"] is None else (
        ctx["previous"].groupby("titolo")["utenti"].sum().to_dict()
    )
    rows["variazione"] = [
        change_between(users, before.get(title))
        for title, users in zip(rows["titolo"], rows["utenti"])
    ]
    data_table(
        rows.sort_values("utenti", ascending=False),
        [
            Column("titolo", t("label.table_title")),
            Column("utenti", t("label.table_users"), "number"),
            Column("durata", t("label.table_duration"), "duration"),
            Column("variazione", t("label.table_change"), "delta"),
        ],
        key="dash-articles",
        empty_message=t("empty.table_articles"),
    )


def empty_without_data(ctx):
    """Stato vuoto quando periodo e filtri non lasciano nessun dato."""
    return "empty" if ctx["current"].empty else None


def main():
    dashboard(
        t("title.template_dashboard_page"),
        key="demo_dash",
        source=t("caption.template_source"),
        description=t("body.template_dashboard_intro"),
        controls=controls,
        kpis=[
            kpi_card("label.template_kpi_users", "demo_dash_users", daily_users, formats.number),
            kpi_card(
                "label.template_kpi_duration", "demo_dash_duration", mean_duration, formats.duration
            ),
            kpi_card(
                "label.template_kpi_articles", "demo_dash_articles", articles_read, formats.number
            ),
        ],
        sections=[
            Section(
                "line",
                t("title.template_section_line"),
                render_line,
                description=t("caption.template_section_line"),
            ),
            Section(
                "bar",
                t("title.template_section_bar"),
                render_bar,
                description=t("caption.template_section_bar"),
            ),
            Section(
                "table",
                t("title.template_section_table"),
                render_table,
                description=t("caption.template_section_table"),
            ),
        ],
        state=empty_without_data,
    )


main()
