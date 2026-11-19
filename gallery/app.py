r"""Ingresso della galleria del design system.

Avvio dalla radice del repo:
    .\.venv\Scripts\python.exe -m streamlit run gallery/app.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

import core  # noqa: E402
from gallery.texts import t  # noqa: E402

st.set_page_config(page_title=t("title.app"), layout="wide")
core.use_tokens()

navigation = st.navigation(
    [
        st.Page(
            "app_pages/tokens.py",
            title=t("title.nav_tokens"),
            icon=":material/palette:",
            default=True,
        ),
        st.Page(
            "app_pages/core.py",
            title=t("title.nav_core"),
            icon=":material/widgets:",
        ),
        st.Page(
            "app_pages/settings.py",
            title=t("title.nav_settings"),
            icon=":material/settings:",
        ),
        st.Page(
            "app_pages/data.py",
            title=t("title.nav_data"),
            icon=":material/bar_chart:",
        ),
        st.Page(
            "app_pages/data_filters.py",
            title=t("title.nav_data_filters"),
            icon=":material/tune:",
        ),
        st.Page(
            "app_pages/data_views.py",
            title=t("title.nav_data_views"),
            icon=":material/table_chart:",
        ),
        st.Page(
            "app_pages/template_dashboard.py",
            title=t("title.nav_template_dashboard"),
            icon=":material/dashboard:",
        ),
    ]
)
navigation.run()
