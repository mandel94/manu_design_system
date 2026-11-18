r"""Pagina Streamlit che mostra i token del design system.

Avvio dalla radice del repo:
    .\.venv\Scripts\python.exe -m streamlit run gallery/app.py

Tutti i valori (colori, misure, font) arrivano da `tokens/tokens.json` tramite
`resolve`; la pagina non definisce valori di stile propri.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from gallery.texts import t  # noqa: E402
from tools.build_tokens import contrast_ratio, load_tokens, resolve  # noqa: E402

CONTRAST_THRESHOLD = 3.0  # regola 15: 3:1 per gli elementi grafici
CATEGORICAL_COUNT = 8
SCALE_COUNT = 7
THEMES = (("light", t("label.theme_light")), ("dark", t("label.theme_dark")))
STATUSES = (
    ("success", t("label.status_success")),
    ("warning", t("label.status_warning")),
    ("error", t("label.status_error")),
)
SURFACE_TOKENS = (
    ("background.page", t("label.surface_page")),
    ("background.surface", t("label.surface_surface")),
    ("text.primary", t("label.surface_text_primary")),
    ("text.secondary", t("label.surface_text_secondary")),
    ("border.default", t("label.surface_border")),
    ("action.default", t("label.surface_action")),
    ("action.text", t("label.surface_action_text")),
)


@st.cache_data
def _load():
    """Carica i token una sola volta e risolve tutte le combinazioni usate."""
    tokens = load_tokens()
    return {
        "light": resolve(tokens, "light", "comfortable"),
        "dark": resolve(tokens, "dark", "comfortable"),
        "comfortable": resolve(tokens, "light", "comfortable"),
        "compact": resolve(tokens, "light", "compact"),
    }


def _color(flat, name):
    return flat["semantic.color." + name]


def _format_ratio(ratio):
    return f"{ratio:.2f}".replace(".", ",") + ":1"


def _contrast_label(fg, bg):
    ratio = contrast_ratio(fg, bg)
    if ratio >= CONTRAST_THRESHOLD:
        return f"{_format_ratio(ratio)} &#10003; {t('label.contrast_pass')}"
    return f"{_format_ratio(ratio)} &#10007; {t('label.contrast_fail')}"


def _swatch(flat, color, size):
    border = _color(flat, "border.default")
    return (
        f'<span style="display:inline-block;flex:none;width:{size};height:{size};'
        f'background:{color};border:1px solid {border};'
        f'border-radius:{flat["primitive.radius.sm"]}"></span>'
    )


def _row(flat, color, label, detail):
    gap = flat["primitive.space.3"]
    size = flat["primitive.space.8"]
    return (
        f'<div style="display:flex;align-items:center;gap:{gap};margin:{flat["primitive.space.1"]} 0">'
        f'{_swatch(flat, color, size)}'
        f'<span><strong>{label}</strong> <code>{color}</code><br>'
        f'<span style="font-size:{flat["primitive.font.size.sm"]}">{detail}</span></span>'
        "</div>"
    )


def _heading(flat, text):
    return (
        f'<h4 style="margin:{flat["primitive.space.4"]} 0 {flat["primitive.space.2"]};'
        f'font-size:{flat["primitive.font.size.lg"]}">{text}</h4>'
    )


def _categorical_html(flat, surface):
    rows = []
    for i in range(1, CATEGORICAL_COUNT + 1):
        color = _color(flat, f"data.categorical.{i}")
        rows.append(_row(flat, color, str(i), _contrast_label(color, surface)))
    return _heading(flat, t("title.palette_categorical")) + "".join(rows)


def _strip_html(flat, family, title):
    gap = flat["primitive.space.1"]
    size = flat["primitive.space.8"]
    cells = []
    for i in range(1, SCALE_COUNT + 1):
        color = _color(flat, f"data.{family}.{i}")
        cells.append(
            '<div style="text-align:center">'
            f"{_swatch(flat, color, size)}<br>"
            f'<span style="font-size:{flat["primitive.font.size.xs"]}">{i}</span>'
            "</div>"
        )
    return _heading(flat, title) + f'<div style="display:flex;gap:{gap}">{"".join(cells)}</div>'


def _status_html(flat, surface):
    rows = []
    for key, label in STATUSES:
        color = _color(flat, f"status.{key}")
        rows.append(_row(flat, color, label, _contrast_label(color, surface)))
    return _heading(flat, t("title.status_colors")) + "".join(rows)


def _surface_html(flat):
    rows = [_row(flat, _color(flat, name), label, name) for name, label in SURFACE_TOKENS]
    return _heading(flat, t("title.surface_colors")) + "".join(rows)


def _theme_panel(flat, title):
    """Riquadro con lo sfondo e il testo reali del tema, indipendente dall'app."""
    surface = _color(flat, "background.surface")
    text = _color(flat, "text.primary")
    border = _color(flat, "border.default")
    body = (
        _categorical_html(flat, surface)
        + _strip_html(flat, "sequential", t("title.palette_sequential"))
        + _strip_html(flat, "diverging", t("title.palette_diverging"))
        + _status_html(flat, surface)
        + _surface_html(flat)
    )
    return (
        f'<div style="background:{surface};color:{text};'
        f'border:1px solid {border};border-radius:{flat["primitive.radius.lg"]};'
        f'padding:{flat["density.space.inset"]};font-size:{flat["primitive.font.size.base"]}">'
        f'<h3 style="margin:0;font-size:{flat["primitive.font.size.2xl"]}">{title}</h3>'
        f"{body}</div>"
    )


def render_themes(data):
    """Due temi affiancati, ognuno sul proprio sfondo."""
    columns = st.columns(2)
    for column, (mode, title) in zip(columns, THEMES):
        with column:
            st.html(_theme_panel(data[mode], title))


def render_type_scale(flat):
    st.subheader(t("title.type_scale"))
    st.caption(t("caption.type_scale"))
    prefix = "primitive.font.size."
    lines = []
    for path, value in flat.items():
        if path.startswith(prefix):
            name = path[len(prefix):]
            lines.append(
                f'<div style="font-size:{value};margin:{flat["primitive.space.1"]} 0">'
                f"{name} ({value}): {t('body.type_sample')}</div>"
            )
    st.html("".join(lines))


def render_space_scale(flat):
    st.subheader(t("title.space_scale"))
    st.caption(t("caption.space_scale"))
    prefix = "primitive.space."
    color = _color(flat, "action.default")
    height = flat["primitive.space.4"]
    rows = []
    for path, value in flat.items():
        if path.startswith(prefix):
            name = path[len(prefix):]
            rows.append(
                f'<div style="display:flex;align-items:center;gap:{flat["primitive.space.3"]};'
                f'margin:{flat["primitive.space.1"]} 0">'
                f'<code style="flex:none;width:{flat["primitive.space.12"]}">space.{name}</code>'
                f'<span style="display:inline-block;width:{value};height:{height};background:{color}"></span>'
                f"<span>{value}</span></div>"
            )
    st.html("".join(rows))


def _density_box(flat, title):
    inset = flat["density.space.inset"]
    gap = flat["density.space.gap"]
    height = flat["density.row.height"]
    border = _color(flat, "border.default")
    action = _color(flat, "action.default")
    radius = flat["primitive.radius.md"]
    row = (
        f'<div style="height:{height};background:{action};border-radius:{radius};'
        f'opacity:0.25;box-sizing:border-box"></div>'
    )
    return (
        f"<div><strong>{title}</strong>"
        f'<div style="border:1px dashed {border};border-radius:{radius};'
        f'margin:{flat["primitive.space.2"]} 0;padding:{inset};'
        f'display:flex;flex-direction:column;gap:{gap}">{row}{row}</div>'
        f"<ul><li>{t('label.density_inset')}: <code>{inset}</code></li>"
        f"<li>{t('label.density_gap')}: <code>{gap}</code></li>"
        f"<li>{t('label.density_row_height')}: <code>{height}</code></li></ul></div>"
    )


def render_density(data):
    st.subheader(t("title.density"))
    st.caption(t("caption.density"))
    columns = st.columns(2)
    densities = (
        ("comfortable", t("label.density_comfortable")),
        ("compact", t("label.density_compact")),
    )
    for column, (key, title) in zip(columns, densities):
        with column:
            st.html(_density_box(data[key], title))


def main():
    data = _load()
    st.title(t("title.tokens"))
    st.write(t("body.tokens_intro"))
    render_themes(data)
    render_type_scale(data["light"])
    render_space_scale(data["light"])
    render_density(data)


main()
