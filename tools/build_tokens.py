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


def _var(path):
    return "--ds-" + "-".join(path.split(".")[1:])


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


def _build_config(light, dark):
    lines = []
    for mode, flat in (("dark", dark), ("light", light)):
        if lines:
            lines.append("")
        lines.append(f"[theme.{mode}]")
        for key, path in sorted(_THEME_KEYS):
            lines.append(f'{key} = "{flat[path]}"')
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
