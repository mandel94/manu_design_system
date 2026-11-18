"""Pagina Streamlit di impostazioni di prova, con tre schede.

Si apre dalla galleria: `streamlit run gallery/app.py`. Non salva nulla: i dati
restano solo nelle chiavi dei widget in `st.session_state`. Usa solo i pezzi del
core e legge ogni testo visibile con `t(...)`.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from core import button, card, checkbox, confirm_dialog, select, text_field  # noqa: E402
from gallery.texts import t  # noqa: E402

SAVE_CLICKED = "settings_save_clicked"


def _is_valid_email(value):
    """Vero se l'indirizzo ha una chiocciola e un dominio con il punto."""
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value) is not None


def _mark_save_clicked():
    """Ricorda il click su Salva fino all'inizio dell'esecuzione che segue."""
    st.session_state[SAVE_CLICKED] = True


def render_profile():
    # Il bottone sta in fondo alla card, ma gli errori vanno ai campi sopra:
    # il click lascia un segno in session_state che si legge prima dei campi.
    saved = st.session_state.pop(SAVE_CLICKED, False)
    name = st.session_state.get("settings_name", "")
    email = st.session_state.get("settings_email", "")
    name_error = t("error.name_required") if saved and not name.strip() else None
    email_error = t("error.email_invalid") if saved and not _is_valid_email(email) else None
    with card(
        key="settings_profile",
        title=t("title.profile"),
        description=t("caption.profile"),
    ):
        text_field(
            t("label.name"),
            key="settings_name",
            placeholder=t("placeholder.name"),
            error=name_error,
        )
        text_field(
            t("label.email"),
            key="settings_email",
            placeholder=t("placeholder.email"),
            error=email_error,
        )
        select(
            t("label.language"),
            [t("label.language_it"), t("label.language_en")],
            key="settings_language",
        )
        button(
            t("button.save_changes"),
            key="settings_save",
            variant="primary",
            on_click=_mark_save_clicked,
        )
        if saved and not name_error and not email_error:
            st.success(t("confirm.settings_saved"))


def render_notifications():
    with card(
        key="settings_notifications",
        title=t("title.notifications"),
        description=t("caption.notifications"),
    ):
        checkbox(t("label.weekly_report"), key="settings_weekly", value=True)
        checkbox(t("label.data_alerts"), key="settings_alerts", value=False)


def render_danger():
    with card(
        key="settings_danger",
        title=t("title.delete_account"),
        description=t("caption.delete_account"),
    ):
        deleted = confirm_dialog(
            "settings_delete",
            trigger_label=t("button.delete_account"),
            title=t("title.delete_account_dialog"),
            message=t("body.delete_account_dialog"),
            confirm_label=t("button.delete_account"),
            cancel_label=t("button.cancel"),
            destructive=True,
        )
        if deleted:
            st.success(t("confirm.account_deleted"))


def main():
    st.title(t("title.settings"))
    profile, notifications, danger = st.tabs(
        [t("label.tab_profile"), t("label.tab_notifications"), t("label.tab_danger")]
    )
    with profile:
        render_profile()
    with notifications:
        render_notifications()
    with danger:
        render_danger()


main()
