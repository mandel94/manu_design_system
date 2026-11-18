"""Pagina Streamlit che mostra il filtro periodo e la barra dei filtri del datakit.

Si apre dalla galleria: `streamlit run gallery/app.py`. Colori e misure
arrivano dai token tramite il core; la pagina non definisce stili propri e
legge ogni testo visibile con `t(...)`. I valori di esempio sono scritti qui.
"""

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from datakit import Filter, filter_bar, period_selector  # noqa: E402
from gallery.texts import t  # noqa: E402


def render_period():
    st.subheader(t("title.data_period"))
    selection = period_selector("demo_period", today=date.today())
    st.markdown(f"{t('label.data_period_shown')}: **{selection.label()}**")
    compare = selection.compare_label()
    if compare:
        st.markdown(f"{t('label.data_compare_shown')}: **{compare}**")


def render_filters():
    st.subheader(t("title.data_filter_bar"))
    return filter_bar(
        "demo_filters",
        [
            Filter(
                "ricerca",
                t("label.filter_search"),
                kind="search",
                placeholder=t("placeholder.filter_search"),
            ),
            Filter("categoria", t("label.filter_category"), options=("Scarpe", "Borse", "Cappelli")),
            Filter(
                "etichette",
                t("label.filter_tags"),
                kind="multiselect",
                options=("nuovo", "saldo", "limitato"),
            ),
            Filter("disponibili", t("label.filter_available"), kind="toggle"),
        ],
    )


def render_result(values):
    st.subheader(t("title.data_filter_result"))
    st.code(json.dumps(values, ensure_ascii=False, indent=2), language="json")


def main():
    st.title(t("title.data_filters_page"))
    st.write(t("body.data_filters_intro"))
    render_period()
    render_result(render_filters())


main()
