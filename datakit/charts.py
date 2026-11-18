"""Grafici del datakit: barre e linee con Altair, valori formattati e testo alternativo.

Colori e font vengono dal tema Streamlit, cioè dai token: i grafici si mostrano
con il tema di Streamlit e non definiscono colori propri. Ogni numero mostrato
(etichette dirette, tooltip, asse delle linee) è una stringa già formattata con
`datakit.formats`, quindi segue la lingua scelta.
"""

import json
import math
import numbers
from collections.abc import Sequence

import altair as alt
import pandas as pd
import streamlit as st

from . import formats
from .states import data_state

_FORMATTERS = {
    "number": formats.number,
    "percent": formats.percent,
    "delta": formats.delta,
    "compact": formats.compact,
    "currency": formats.currency,
    "duration": formats.duration,
}
# value_format -> decimali di default dei soli formattatori che li accettano.
_DEFAULT_DECIMALS = {"number": 0, "percent": 1, "delta": 1, "currency": 2}
_LOCALES = ("it", "en")
_SORTS = ("descending", "ascending", "none")
_X_TYPES = ("date", "category")
_STATES = ("loading", "error")
_MAX_SERIES = 6
# Tacche dell'asse y, margine del dominio (frazione dell'intervallo) e misure
# delle etichette dirette (multipli di 4), con lo spazio lasciato per non tagliarle.
_TICKS = 5
_PAD = 0.05
_LABEL_GAP = 4
_ROOM_SIDE = 64
_ROOM_TOP = 24
# Margine del dominio delle barre oltre le punte (frazione dell'intervallo dei dati).
_LABEL_MARGIN = 0.2
_TOOLTIP_DATE = {"it": "%d/%m/%Y", "en": "%Y-%m-%d"}
_AXIS_DATE = {"it": "%d/%m", "en": "%m-%d"}
# Colore dei testi e delle linee senza colore per campo: a contrasto con lo sfondo del tema.
_CONTRAST_COLOR = {"expr": "contrast(background, 'black') > contrast(background, 'white') ? 'black' : 'white'"}


def _check_common(summary, value_format, locale, state):
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("summary è obbligatorio e non può essere vuoto")
    if value_format not in _FORMATTERS:
        raise ValueError(
            f"value_format non valido: {value_format!r} (ammessi: {', '.join(_FORMATTERS)})"
        )
    if locale not in _LOCALES:
        raise ValueError(f"locale non valido: {locale!r} (ammessi: {', '.join(_LOCALES)})")
    if state is not None and state not in _STATES:
        raise ValueError(f"state non valido: {state!r} (ammessi: {', '.join(_STATES)})")


def _require_columns(data, names):
    if not isinstance(data, pd.DataFrame):
        raise TypeError(f"data deve essere un DataFrame, non {type(data).__name__}")
    missing = [name for name in names if name not in data.columns]
    if missing:
        raise KeyError(f"colonne assenti nei dati: {', '.join(map(str, missing))}")


def _formatter(value_format, decimals, locale):
    """Funzione valore -> testo; `decimals` arriva solo ai formattatori che lo accettano."""
    function = _FORMATTERS[value_format]
    extra = {}
    if decimals is not None and value_format in _DEFAULT_DECIMALS:
        extra["decimals"] = decimals
    return lambda value: function(value, locale=locale, **extra)


def _numeric(series):
    """Valori come float: i mancanti restano NaN (mai 0) e l'infinito diventa mancante."""
    values = pd.to_numeric(series).astype("float64")
    return values.mask(values.abs() == math.inf)


def _render(chart, *, key, summary, empty_message, state, state_message):
    with st.container(key=f"ds-chart-{key}"):
        if state is not None:
            data_state(state, key=f"{key}__state", message=state_message)
        elif chart is None:
            data_state("empty", key=f"{key}__state", message=empty_message)
        else:
            st.altair_chart(chart, theme="streamlit", width="stretch")
            st.caption(summary)


# ------------------------------------------------------------------- barre


def _bar_figure(
    data, category, value, horizontal, sort, value_format, decimals, locale, color_by_sign, height
):
    format_value = _formatter(value_format, decimals, locale)
    frame = pd.DataFrame(
        {
            "category": data[category].astype(str).reset_index(drop=True),
            "value": _numeric(data[value]).reset_index(drop=True),
        }
    )
    frame["label"] = [format_value(v) for v in frame["value"].tolist()]
    if color_by_sign:
        frame["sign"] = ["negative" if v < 0 else "positive" for v in frame["value"].tolist()]
    if sort == "none":
        ranked = frame
    else:
        ranked = frame.sort_values(
            "value", ascending=sort == "ascending", kind="stable", na_position="last"
        )
    order = list(dict.fromkeys(ranked["category"]))

    value_channel, category_channel = (alt.X, alt.Y) if horizontal else (alt.Y, alt.X)
    scale = {"zero": True}
    shown = frame["value"].dropna().tolist()
    if shown:
        # Dominio esplicito: lo zero resta incluso e oltre le punte c'è spazio per le etichette.
        low, high = min(*shown, 0.0), max(*shown, 0.0)
        margin = (high - low or 1.0) * _LABEL_MARGIN
        scale["domain"] = [low - margin if low < 0 else 0.0, high + margin if high > 0 else 0.0]
    # Le barre partono da zero; il valore è scritto accanto a ogni barra, quindi
    # l'asse dei valori tiene solo le linee guida.
    value_enc = value_channel(
        field="value",
        type="quantitative",
        title=None,
        scale=alt.Scale(**scale),
        axis=alt.Axis(labels=False, ticks=False, domain=False),
    )
    category_enc = category_channel(
        field="category", type="nominal", title=None, sort=order, axis=alt.Axis(labelAngle=0)
    )
    position = (
        {"x": value_enc, "y": category_enc} if horizontal else {"x": category_enc, "y": value_enc}
    )
    encoding = {
        **position,
        "tooltip": [
            alt.Tooltip(field="category", type="nominal", title=str(category)),
            alt.Tooltip(field="label", type="nominal", title=str(value)),
        ],
    }
    if color_by_sign:
        encoding["color"] = alt.Color(
            field="sign",
            type="nominal",
            legend=None,
            scale=alt.Scale(domain=["positive", "negative"]),
        )
    layers = [alt.Chart(frame).mark_bar().encode(**encoding)]

    negative = frame["value"] < 0
    for part, direction in ((frame[~negative], 1), (frame[negative], -1)):
        if part.empty:
            continue
        if horizontal:
            mark = {
                "align": "left" if direction > 0 else "right",
                "baseline": "middle",
                "dx": direction * _LABEL_GAP,
            }
        else:
            mark = {
                "align": "center",
                "baseline": "bottom" if direction > 0 else "top",
                "dy": -direction * _LABEL_GAP,
            }
        layers.append(
            alt.Chart(part)
            .mark_text(color=alt.ExprRef(**_CONTRAST_COLOR), **mark)
            .encode(**position, text=alt.Text(field="label", type="nominal"))
        )

    room = {"right": _ROOM_SIDE} if horizontal else {"top": _ROOM_TOP}
    chart = alt.layer(*layers).properties(padding=room)
    if height is not None:
        chart = chart.properties(height=height)
    return chart


def bar_chart(
    data: pd.DataFrame,
    *,
    category: str,
    value: str,
    key: str,
    summary: str,
    horizontal: bool = True,
    sort: str = "descending",
    value_format: str = "number",
    decimals: int | None = None,
    locale: str = "it",
    color_by_sign: bool = False,
    height: int | None = None,
    empty_message: str | None = None,
    state: str | None = None,
    state_message: str | None = None,
) -> None:
    """Mostra un grafico a barre, orizzontali di default, con il valore scritto accanto.

    Le barre partono sempre da zero. `sort` è descending, ascending o none (ordine
    dei dati). `value_format` sceglie il formattatore di `datakit.formats`.
    Con `color_by_sign` le barre positive e negative hanno due tinte diverse, e il
    segno resta leggibile nelle etichette (usa value_format="delta").
    `summary` è il testo alternativo: compare come didascalia sotto il grafico.
    Senza righe mostra lo stato vuoto; con `state` (loading o error) solo lo stato.
    """
    _check_common(summary, value_format, locale, state)
    if sort not in _SORTS:
        raise ValueError(f"sort non valido: {sort!r} (ammessi: {', '.join(_SORTS)})")
    chart = None
    if state is None:
        _require_columns(data, [category, value])
        if len(data) > 0:
            chart = _bar_figure(
                data, category, value, horizontal, sort, value_format, decimals, locale,
                color_by_sign, height,
            )
    _render(
        chart, key=key, summary=summary, empty_message=empty_message,
        state=state, state_message=state_message,
    )


# ------------------------------------------------------------------ linee


def _check_band(band):
    if band is None:
        return None
    try:
        low, high = band
    except (TypeError, ValueError):
        raise ValueError("band deve essere una coppia (basso, alto)") from None
    if any(isinstance(v, bool) or not isinstance(v, numbers.Real) for v in (low, high)):
        raise ValueError("band deve avere due numeri")
    if not low < high:
        raise ValueError(f"band: il valore basso deve essere minore dell'alto ({low} >= {high})")
    return low, high


def _check_annotations(annotations):
    if isinstance(annotations, str):
        raise TypeError("annotations deve essere una sequenza di coppie (x, testo), non una stringa")
    notes = []
    for item in annotations:
        try:
            at, text = item
        except (TypeError, ValueError):
            raise ValueError(f"annotazione non valida: {item!r} (serve una coppia x, testo)") from None
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"il testo dell'annotazione non può essere vuoto: {item!r}")
        notes.append((at, text))
    return notes


def _js_number(value):
    """Il numero come lo scrive JavaScript: 1000, non 1000.0."""
    value = float(value)
    return str(int(value)) if value.is_integer() else repr(value)


def _label_expr(ticks, labels):
    """Espressione Vega che dà a ogni tacca il testo formattato in Python."""
    pairs = ", ".join(
        f"{json.dumps(_js_number(tick))}: {json.dumps(label, ensure_ascii=False)}"
        for tick, label in zip(ticks, labels)
    )
    return "{" + pairs + "}[datum.value]"


def _y_scale_axis(values, *, y_zero, reverse_y, value_format, decimals, locale):
    """Scala e asse y. Dominio e tacche si calcolano qui, per scrivere le etichette
    dell'asse con i formattatori del datakit (e quindi nella lingua scelta)."""
    scale = {"zero": y_zero}
    if reverse_y:
        scale["reverse"] = True
    axis = {}
    if values:
        whole = all(float(v).is_integer() for v in values)
        low, high = min(values), max(values)
        if y_zero:
            low, high = min(low, 0), max(high, 0)
        if low == high:
            spread = abs(low) * 0.1 or 1
            low, high = low - spread, high + spread
        span = high - low
        start = low if y_zero and low == 0 else low - span * _PAD
        stop = high if y_zero and high == 0 else high + span * _PAD
        raw = span / _TICKS
        base = 10 ** math.floor(math.log10(raw))
        step = next(m * base for m in (1, 2, 5, 10) if m * base >= raw)
        if whole and step > 1 and span <= 12:
            step = 1  # posizioni e conteggi piccoli: una tacca per numero intero
        first = math.ceil(start / step - 1e-9)
        last = math.floor(stop / step + 1e-9)
        ticks = [float(f"{i * step:.12g}") for i in range(first, last + 1)]
        label_decimals = decimals
        if decimals is None and step < 1 and value_format in _DEFAULT_DECIMALS:
            needed = math.ceil(-math.log10(step) - 1e-9)
            label_decimals = max(needed, _DEFAULT_DECIMALS[value_format])
        scale["domain"] = [start, stop]
        if ticks:
            format_tick = _formatter(value_format, label_decimals, locale)
            axis = {
                "values": ticks,
                "labelExpr": _label_expr(ticks, [format_tick(t) for t in ticks]),
            }
    return alt.Scale(**scale), alt.Axis(**axis)


def _line_figure(
    data, x, y, series, x_type, value_format, decimals, locale, band, notes, reverse_y, y_zero,
    height,
):
    format_value = _formatter(value_format, decimals, locale)
    x_values = pd.to_datetime(data[x]) if x_type == "date" else data[x].astype(str)
    frame = pd.DataFrame(
        {"x": x_values.reset_index(drop=True), "y": _numeric(data[y]).reset_index(drop=True)}
    )
    if series is not None:
        frame["series"] = data[series].astype(str).reset_index(drop=True)
        count = frame["series"].nunique()
        if count > _MAX_SERIES:
            raise ValueError(f"troppe serie: {count} (massimo {_MAX_SERIES})")
    frame["label"] = [format_value(v) for v in frame["y"].tolist()]

    values = frame["y"].dropna().tolist() + (list(band) if band else [])
    scale, axis = _y_scale_axis(
        values, y_zero=y_zero, reverse_y=reverse_y, value_format=value_format,
        decimals=decimals, locale=locale,
    )

    def y_enc(field):
        return alt.Y(field=field, type="quantitative", title=None, scale=scale, axis=axis)

    if x_type == "date":
        x_enc = alt.X(
            field="x", type="temporal", title=None, axis=alt.Axis(format=_AXIS_DATE[locale])
        )
        x_tip = alt.Tooltip(
            field="x", type="temporal", title=str(x), format=_TOOLTIP_DATE[locale]
        )
    else:
        order = list(dict.fromkeys(frame["x"]))
        x_enc = alt.X(
            field="x", type="ordinal", title=None, sort=order, axis=alt.Axis(labelAngle=0)
        )
        x_tip = alt.Tooltip(field="x", type="ordinal", title=str(x))

    layers = []
    if band:
        band_frame = pd.DataFrame({"low": [band[0]], "high": [band[1]]})
        layers.append(
            alt.Chart(band_frame)
            .mark_rect(opacity=0.15)
            .encode(y=y_enc("low"), y2=alt.Y2(field="high", title=None))
        )

    tooltip = [x_tip, alt.Tooltip(field="label", type="nominal", title=str(y))]
    encoding = {"x": x_enc, "y": y_enc("y")}
    series_color = alt.Color(field="series", type="nominal", legend=None)
    if series is not None:
        tooltip.append(alt.Tooltip(field="series", type="nominal", title=str(series)))
        encoding["color"] = series_color
    layers.append(
        alt.Chart(frame).mark_line(point=True).encode(**encoding, tooltip=tooltip)
    )

    if series is not None:
        shown = frame.dropna(subset=["y"])
        if x_type == "date":
            shown = shown.sort_values("x", kind="stable")
        ends = shown.groupby("series", sort=False).tail(1)
        layers.append(
            alt.Chart(ends)
            .mark_text(align="left", baseline="middle", dx=_LABEL_GAP)
            .encode(
                x=x_enc,
                y=y_enc("y"),
                text=alt.Text(field="series", type="nominal"),
                color=series_color,
            )
        )

    if notes:
        note_x = [at for at, _ in notes]
        note_frame = pd.DataFrame(
            {
                "x": pd.to_datetime(note_x) if x_type == "date" else [str(at) for at in note_x],
                "text": [text for _, text in notes],
            }
        )
        layers.append(
            alt.Chart(note_frame).mark_rule(color=alt.ExprRef(**_CONTRAST_COLOR)).encode(x=x_enc)
        )
        layers.append(
            alt.Chart(note_frame)
            .mark_text(
                align="left", baseline="top", dx=_LABEL_GAP, dy=_LABEL_GAP,
                color=alt.ExprRef(**_CONTRAST_COLOR),
            )
            .encode(x=x_enc, y=alt.value(0), text=alt.Text(field="text", type="nominal"))
        )

    chart = alt.layer(*layers)
    if series is not None:
        chart = chart.properties(padding={"right": _ROOM_SIDE})
    if height is not None:
        chart = chart.properties(height=height)
    return chart


def line_chart(
    data: pd.DataFrame,
    *,
    x: str,
    y: str,
    key: str,
    summary: str,
    series: str | None = None,
    x_type: str = "date",
    value_format: str = "number",
    decimals: int | None = None,
    locale: str = "it",
    band: tuple[float, float] | None = None,
    annotations: Sequence[tuple[object, str]] = (),
    reverse_y: bool = False,
    y_zero: bool = False,
    height: int | None = None,
    empty_message: str | None = None,
    state: str | None = None,
    state_message: str | None = None,
) -> None:
    """Mostra un grafico a linee con marcatori sui punti e tooltip formattati.

    `x_type` è date (asse temporale) o category. Con `series` c'è una linea per
    valore della colonna (al massimo 6), con il nome scritto in fondo alla linea.
    L'asse y non parte da zero, salvo `y_zero=True`; `reverse_y=True` lo inverte
    (per le classifiche). `band` è una fascia (basso, alto) sull'asse y e
    `annotations` una sequenza di coppie (x, testo) con una linea verticale.
    Un valore mancante interrompe la linea e non diventa zero. `summary` è il
    testo alternativo: compare come didascalia sotto il grafico. Senza righe
    mostra lo stato vuoto; con `state` (loading o error) solo lo stato.
    """
    _check_common(summary, value_format, locale, state)
    if x_type not in _X_TYPES:
        raise ValueError(f"x_type non valido: {x_type!r} (ammessi: {', '.join(_X_TYPES)})")
    band = _check_band(band)
    notes = _check_annotations(annotations)
    chart = None
    if state is None:
        _require_columns(data, [x, y] + ([series] if series is not None else []))
        if len(data) > 0:
            chart = _line_figure(
                data, x, y, series, x_type, value_format, decimals, locale, band, notes,
                reverse_y, y_zero, height,
            )
    _render(
        chart, key=key, summary=summary, empty_message=empty_message,
        state=state, state_message=state_message,
    )
