"""Costruisce gli artefatti dei token a partire da `tokens/tokens.json`.

Produce `tokens/dist/tokens.css` e `.streamlit/config.toml`. Solo libreria
standard; l'output e' deterministico (chiavi ordinate, newline `\\n`, utf-8).
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TOKENS = ROOT / "tokens" / "tokens.json"

_REF_RE = re.compile(r"\{([^{}]+)\}")
_THEME_KEYS = (
    ("backgroundColor", "semantic.color.background.page"),
    ("primaryColor", "semantic.color.action.default"),
    ("secondaryBackgroundColor", "semantic.color.background.surface"),
    ("textColor", "semantic.color.text.primary"),
)
_EXTRA_COLOR_KEYS = (
    ("borderColor", "semantic.color.border.default"),
    ("linkColor", "semantic.color.action.default"),
    ("redColor", "semantic.color.status.error"),
    ("greenColor", "semantic.color.status.success"),
    ("orangeColor", "semantic.color.status.warning"),
)
_HEADING_SIZES = ("2xl", "xl", "lg", "base", "sm", "xs")
_HEX6_RE = re.compile(r"#[0-9a-fA-F]{6}")
_MODES = ("light", "dark")


class TokenError(Exception):
    """Errore nei token: riferimento inesistente, ciclo, modo non valido."""


def load_tokens(path=None):
    """Legge il file dei token (di default quello della radice del repo)."""
    target = Path(path) if path is not None else DEFAULT_TOKENS
    with target.open(encoding="utf-8") as f:
        return json.load(f)


def _collect(group, prefix, out):
    for key, node in group.items():
        if key.startswith("$"):
            continue
        path = f"{prefix}.{key}"
        if isinstance(node, dict):
            if "$value" in node:
                out[path] = str(node["$value"])
            else:
                _collect(node, path, out)


def _expand(path, raw, memo, stack):
    if path in memo:
        return memo[path]
    if path in stack:
        raise TokenError("riferimento circolare: " + " -> ".join(stack + [path]))
    stack.append(path)

    def substitute(match):
        ref = match.group(1).strip()
        if ref not in raw:
            raise TokenError(f"riferimento inesistente: {{{ref}}} (in {path})")
        return _expand(ref, raw, memo, stack)

    value = _REF_RE.sub(substitute, raw[path])
    stack.pop()
    memo[path] = value
    return value


def resolve(tokens, mode, density):
    """Mappa piatta percorso -> valore, senza riferimenti residui.

    Il livello semantico e quello di densita' perdono il segmento del modo
    (`light`/`dark`) e della densita' (`comfortable`/`compact`).
    """
    raw = {}
    _collect(tokens.get("primitive", {}), "primitive", raw)
    for level, key in (("semantic", mode), ("density", density)):
        groups = tokens.get(level, {})
        if key not in groups:
            raise TokenError(f"{level}.{key} non esiste")
        _collect(groups[key], level, raw)
    _collect(tokens.get("component", {}), "component", raw)

    memo = {}
    return {path: _expand(path, raw, memo, []) for path in raw}


def _channel(value):
    c = value / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _luminance(color):
    h = color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise TokenError(f"colore esadecimale non valido: {color}")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast_ratio(fg, bg):
    """Rapporto di contrasto WCAG 2 tra due colori esadecimali."""
    a, b = _luminance(fg), _luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def var_name(path):
    """Nome della variabile CSS di un token: `semantic.color.x` -> `--ds-color-x`."""
    return "--ds-" + "-".join(path.split(".")[1:])


_var = var_name


def _css_block(selector, flat, names):
    lines = [f"{selector} {{"]
    lines += [f"  {_var(n)}: {flat[n]};" for n in sorted(names)]
    lines.append("}")
    return "\n".join(lines)


def _build_css(light, dark, compact):
    dark_names = [n for n in dark if light.get(n) != dark[n]]
    compact_names = [n for n in compact if light.get(n) != compact[n]]
    blocks = [
        "/* Generato da tools/build_tokens.py: non modificare a mano. */",
        _css_block(':root,\n[data-theme="light"]', light, light),
        _css_block('[data-theme="dark"]', dark, dark_names),
        _css_block('[data-density="compact"]', compact, compact_names),
    ]
    return "\n\n".join(blocks) + "\n"


def css_variables(mode="light"):
    """CSS con le sole variabili dei token, letto da `tokens/tokens.json`.

    Con mode="dark" aggiunge in coda un blocco `:root` con le sole variabili
    scure che differiscono dal chiaro, per i temi scuri scelti da Streamlit.
    """
    if mode not in _MODES:
        raise ValueError(f"modo non valido: {mode!r} (ammessi: {', '.join(_MODES)})")
    tokens = load_tokens()
    light = resolve(tokens, "light", "comfortable")
    dark = resolve(tokens, "dark", "comfortable")
    compact = resolve(tokens, "light", "compact")
    variables = _build_css(light, dark, compact)
    if mode == "dark":
        dark_names = [n for n in dark if light.get(n) != dark[n]]
        variables += "\n" + _css_block(":root", dark, dark_names) + "\n"
    return variables


def interpolate_palette(colors, n):
    """Porta una lista di colori `#RRGGBB` a `n` colori equispaziati.

    Interpolazione lineare per canale; arrotondamento per eccesso sul .5.
    """
    if not isinstance(n, int) or isinstance(n, bool) or n < 2:
        raise TokenError(f"numero di colori non valido: {n!r} (minimo 2)")
    if not colors:
        raise TokenError("palette vuota")
    channels = []
    for color in colors:
        if not isinstance(color, str) or not _HEX6_RE.fullmatch(color):
            raise TokenError(f"colore esadecimale non valido: {color!r}")
        channels.append(tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)))

    last = len(channels) - 1
    den = n - 1
    out = []
    for i in range(n):
        k, rem = divmod(i * last, den)
        if k >= last:
            rgb = channels[last]
        else:
            a, b = channels[k], channels[k + 1]
            rgb = tuple(
                int((a[c] * (den - rem) + b[c] * rem) / den + 0.5) for c in range(3)
            )
        out.append("#{:02X}{:02X}{:02X}".format(*rgb))
    return out


def _toml_array(values):
    return "[" + ", ".join(f'"{v}"' for v in values) + "]"


def _build_config(light, dark):
    radius = light["primitive.radius.md"]
    font_size = int(light["primitive.font.size.base"].removesuffix("px"))
    headings = [light[f"primitive.font.size.{s}"] for s in _HEADING_SIZES]
    lines = [
        "[theme]",
        f'baseRadius = "{radius}"',
        f'buttonRadius = "{radius}"',
        f"baseFontSize = {font_size}",
        f"headingFontSizes = {_toml_array(headings)}",
    ]
    for mode, flat in (("dark", dark), ("light", light)):
        lines.append("")
        lines.append(f"[theme.{mode}]")
        for key, path in sorted(_THEME_KEYS):
            lines.append(f'{key} = "{flat[path]}"')
        for key, path in _EXTRA_COLOR_KEYS:
            lines.append(f'{key} = "{flat[path]}"')
        categorical = [f"semantic.color.data.categorical.{i}" for i in range(1, 9)]
        lines.append(
            "chartCategoricalColors = "
            + _toml_array([flat[p] for p in categorical])
        )
        for key, name in (
            ("chartSequentialColors", "sequential"),
            ("chartDivergingColors", "diverging"),
        ):
            base = [flat[f"semantic.color.data.{name}.{i}"] for i in range(1, 8)]
            lines.append(f"{key} = {_toml_array(interpolate_palette(base, 10))}")
    return "\n".join(lines) + "\n"


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def build(root=None):
    """Scrive `tokens/dist/tokens.css` e `.streamlit/config.toml`."""
    base = Path(root) if root is not None else ROOT
    tokens = load_tokens(base / "tokens" / "tokens.json")
    light = resolve(tokens, "light", "comfortable")
    dark = resolve(tokens, "dark", "comfortable")
    compact = resolve(tokens, "light", "compact")

    css_path = base / "tokens" / "dist" / "tokens.css"
    config_path = base / ".streamlit" / "config.toml"
    _write(css_path, _build_css(light, dark, compact))
    _write(config_path, _build_config(light, dark))
    return [css_path, config_path]


if __name__ == "__main__":
    build()
