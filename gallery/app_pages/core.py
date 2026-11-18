"""Pagina Streamlit che mostra i pezzi del core in tutti i loro stati.

Si apre dalla galleria: `streamlit run gallery/app.py`. Colori e misure
arrivano dai token tramite il core; la pagina non definisce stili propri e
legge ogni testo visibile con `t(...)`.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from core import button, card, checkbox, confirm_dialog, select, text_field  # noqa: E402
from gallery.texts import t  # noqa: E402


def _state(label_key):
    """Nome dello stato mostrato sopra l'esempio."""
    st.caption(t(label_key))


def render_buttons():
    st.header(t("title.section_buttons"))
    first_row = st.columns(3)
    with first_row[0]:
        _state("label.state_primary")
        button(t("button.save"), key="demo_button_primary", variant="primary")
    with first_row[1]:
        _state("label.state_secondary")
        button(t("button.export"), key="demo_button_secondary", variant="secondary")
    with first_row[2]:
        _state("label.state_tertiary")
        button(t("button.details"), key="demo_button_tertiary", variant="tertiary")
    second_row = st.columns(3)
    with second_row[0]:
        _state("label.state_danger")
        button(t("button.delete_report"), key="demo_button_danger", variant="danger")
    with second_row[1]:
        _state("label.state_disabled")
        button(t("button.save"), key="demo_button_disabled", disabled=True)
    with second_row[2]:
        _state("label.state_loading")
        button(t("button.saving"), key="demo_button_loading", loading=True)


def render_text_fields():
    st.header(t("title.section_text_field"))
    first_row = st.columns(2)
    with first_row[0]:
        _state("label.state_normal")
        text_field(
            t("label.report_name"),
            key="demo_text_normal",
            placeholder=t("placeholder.report_name"),
            help=t("help.report_name"),
        )
    with first_row[1]:
        _state("label.state_error")
        text_field(
            t("label.report_name"),
            key="demo_text_error",
            value="Ve",
            help=t("help.report_name"),
            error=t("error.report_name"),
        )
    second_row = st.columns(2)
    with second_row[0]:
        _state("label.state_disabled")
        text_field(
            t("label.report_name"),
            key="demo_text_disabled",
            placeholder=t("placeholder.report_name"),
            disabled=True,
        )
    with second_row[1]:
        _state("label.state_loading")
        text_field(t("label.report_name"), key="demo_text_loading", loading=True)


def render_selects():
    st.header(t("title.section_select"))
    periods = [
        t("label.period_week"),
        t("label.period_month"),
        t("label.period_quarter"),
    ]
    first_row = st.columns(3)
    with first_row[0]:
        _state("label.state_normal")
        select(
            t("label.period"),
            periods,
            key="demo_select_normal",
            help=t("help.period"),
        )
    with first_row[1]:
        _state("label.state_error")
        select(
            t("label.period"),
            periods,
            key="demo_select_error",
            error=t("error.period"),
        )
    with first_row[2]:
        _state("label.state_empty")
        select(
            t("label.period"),
            [],
            key="demo_select_empty",
            help=t("help.period_empty"),
            empty_message=t("empty.period"),
        )
    second_row = st.columns(3)
    with second_row[0]:
        _state("label.state_loading")
        select(t("label.period"), periods, key="demo_select_loading", loading=True)
    with second_row[1]:
        _state("label.state_disabled")
        select(t("label.period"), periods, key="demo_select_disabled", disabled=True)


def render_checkboxes():
    st.header(t("title.section_checkbox"))
    columns = st.columns(3)
    with columns[0]:
        _state("label.state_normal")
        checkbox(
            t("label.weekly_report"),
            key="demo_checkbox_normal",
            help=t("help.weekly_report"),
        )
    with columns[1]:
        _state("label.state_error")
        checkbox(
            t("label.weekly_report"),
            key="demo_checkbox_error",
            error=t("error.weekly_report"),
        )
    with columns[2]:
        _state("label.state_disabled_f")
        checkbox(t("label.weekly_report"), key="demo_checkbox_disabled", disabled=True)


def render_card():
    st.header(t("title.section_card"))
    with card(
        key="demo_card",
        title=t("title.card_sales"),
        description=t("caption.card_sales"),
    ):
        st.write(t("body.card_sales"))


def render_dialog():
    st.header(t("title.section_dialog"))
    deleted = confirm_dialog(
        "demo_dialog",
        trigger_label=t("button.delete_report"),
        title=t("title.delete_report"),
        message=t("body.delete_report"),
        confirm_label=t("button.delete_report"),
        cancel_label=t("button.cancel"),
        destructive=True,
    )
    if deleted:
        st.caption(t("confirm.report_deleted"))


def main():
    st.title(t("title.core"))
    st.write(t("body.core_intro"))
    render_buttons()
    render_text_fields()
    render_selects()
    render_checkboxes()
    render_card()
    render_dialog()


main()
