"""Pagina Streamlit che mostra i pezzi del datakit con esempi.

Si apre dalla galleria: `streamlit run gallery/app.py`. Colori e misure
arrivano dai token tramite il core; la pagina non definisce stili propri e
legge ogni testo visibile con `t(...)`. I valori di esempio sono scritti qui.
"""

import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from datakit import Rule, data_state, formats, kpi, signal, source_line  # noqa: E402
from gallery.texts import t  # noqa: E402

# Esempi dei formattatori: come si scrive la chiamata e come si calcola.
FORMAT_EXAMPLES = [
    ("number(1234.56, 2)", lambda loc: formats.number(1234.56, 2, locale=loc)),
    ("number(None)", lambda loc: formats.number(None, locale=loc)),
    ("compact(229500)", lambda loc: formats.compact(229500, locale=loc)),
    ("percent(41.2)", lambda loc: formats.percent(41.2, locale=loc)),
    ("delta(3.2)", lambda loc: formats.delta(3.2, locale=loc)),
    ("delta_points(-1.1)", lambda loc: formats.delta_points(-1.1, locale=loc)),
    ("delta_number(6)", lambda loc: formats.delta_number(6, locale=loc)),
    ("currency(1234.56)", lambda loc: formats.currency(1234.56, locale=loc)),
    (
        "currency(1234567, compact=True)",
        lambda loc: formats.currency(1234567, locale=loc, compact=True),
    ),
    ("duration(108)", lambda loc: formats.duration(108, locale=loc)),
    (
        "date(2026-11-16)",
        lambda loc: formats.date(datetime.date(2026, 11, 16), locale=loc),
    ),
    (
        "period(2026-11-10, 2026-11-16)",
        lambda loc: formats.period(
            datetime.date(2026, 11, 10), datetime.date(2026, 11, 16), locale=loc
        ),
    ),
]


def _case(label_key):
    """Nome del caso mostrato sopra l'esempio."""
    st.caption(t(label_key))


def render_formats():
    st.subheader(t("title.data_formats"))
    rows = [
        f"| {t('label.format_function')} | {t('label.language_it')} | {t('label.language_en')} |",
        "| --- | --- | --- |",
    ]
    for call, example in FORMAT_EXAMPLES:
        rows.append(f"| `{call}` | {example('it')} | {example('en')} |")
    st.markdown("\n".join(rows))


def render_states():
    st.subheader(t("title.data_states"))
    first_row = st.columns(2)
    with first_row[0]:
        _case("label.state_loading")
        data_state("loading", key="demo_state_loading")
    with first_row[1]:
        _case("label.state_empty")
        data_state("empty", key="demo_state_empty")
    second_row = st.columns(2)
    with second_row[0]:
        _case("label.state_error")
        data_state("error", key="demo_state_error", action_label=t("button.retry"))
    with second_row[1]:
        _case("label.state_partial")
        data_state("partial", key="demo_state_partial")


def render_kpis():
    st.subheader(t("title.data_kpi"))
    reference = t("caption.kpi_reference")
    first_row = st.columns(3)
    with first_row[0]:
        _case("label.kpi_up_good")
        kpi(
            "Utenti attivi",
            formats.number(12480),
            key="demo_kpi_up_good",
            change=3.2,
            change_text=formats.delta(3.2),
            reference=reference,
        )
    with first_row[1]:
        _case("label.kpi_up_bad")
        kpi(
            "Costo per contatto",
            formats.currency(4.2),
            key="demo_kpi_up_bad",
            change=5.1,
            change_text=formats.delta(5.1),
            reference=reference,
            good="down",
        )
    with first_row[2]:
        _case("label.kpi_down_bad")
        kpi(
            "Engagement",
            formats.percent(41.2),
            key="demo_kpi_down_bad",
            change=-1.1,
            change_text=formats.delta_points(-1.1),
            reference=reference,
        )
    second_row = st.columns(3)
    with second_row[0]:
        _case("label.kpi_stable")
        kpi(
            "Durata media",
            formats.duration(108),
            key="demo_kpi_stable",
            change=0,
            change_text=formats.delta(0),
            reference=reference,
        )
    with second_row[1]:
        _case("label.kpi_trend")
        kpi(
            "Ricavi",
            formats.currency(229500, 0),
            key="demo_kpi_trend",
            change=8.4,
            change_text=formats.delta(8.4),
            reference=reference,
            trend=[182, 190, 187, 201, 214, 209, 229],
        )
    with second_row[2]:
        _case("label.kpi_no_change")
        kpi("Ordini", formats.number(1284), key="demo_kpi_no_change")
    third_row = st.columns(3)
    with third_row[0]:
        _case("label.state_loading")
        kpi("Utenti attivi", formats.number(12480), key="demo_kpi_loading", state="loading")
    with third_row[1]:
        _case("label.state_empty")
        kpi("Utenti attivi", formats.number(12480), key="demo_kpi_empty", state="empty")
    with third_row[2]:
        _case("label.state_error")
        kpi("Utenti attivi", formats.number(12480), key="demo_kpi_error", state="error")


def render_source():
    st.subheader(t("title.data_source"))
    columns = st.columns(2)
    with columns[0]:
        _case("label.state_normal")
        source_line(key="demo_source_normal", source="GA4", updated="alle 07:30")
    with columns[1]:
        _case("label.source_with_warnings")
        source_line(
            key="demo_source_warnings",
            source="GA4",
            updated="alle 07:30",
            warnings=[t("caption.source_warning")],
        )


def render_signals():
    st.subheader(t("title.data_signal"))
    # Soglie di esempio: variazione oltre ±15%, campione sotto 20, ricavi sopra 10k.
    variation_rules = [
        Rule(lambda v: v is None, t("label.signal_missing"), "info"),
        Rule(lambda v: v >= 15, t("label.signal_up"), "good"),
        Rule(lambda v: v <= -15, t("label.signal_down"), "bad"),
    ]
    steady = Rule(lambda v: True, t("label.signal_steady"), "neutral")
    sample_rules = [Rule(lambda v: v < 20, t("label.signal_sample"), "warning")]
    revenue_rules = [Rule(lambda v: v > 10000, t("label.signal_revenue"), "good")]
    examples = [
        ("demo_signal_up", formats.delta(18.3), 18.3, variation_rules, steady),
        ("demo_signal_down", formats.delta(-22), -22, variation_rules, steady),
        ("demo_signal_steady", formats.delta(4.1), 4.1, variation_rules, steady),
        ("demo_signal_missing", formats.delta(None), None, variation_rules, steady),
        ("demo_signal_sample", formats.number(12), 12, sample_rules, None),
        ("demo_signal_revenue", formats.currency(12400, 0), 12400, revenue_rules, None),
    ]
    columns = st.columns(len(examples))
    for column, (key, shown, value, rules, default) in zip(columns, examples):
        with column:
            st.caption(shown)
            signal(value, rules, key=key, default=default)


def main():
    st.title(t("title.data_page"))
    st.write(t("body.data_intro"))
    render_formats()
    render_states()
    render_kpis()
    render_source()
    render_signals()


main()
