"""Stili del core: l'unico modulo che scrive CSS e HTML.

Le variabili `--ds-*` si generano in memoria dai token (nessun file in
`tokens/dist/` e' necessario); le regole dei pezzi usano solo quelle variabili.
"""

import re

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

from tools import build_tokens

_RUN_MARKER = "__ds_tokens_run"
_HEX6_RE = re.compile(r"#[0-9a-fA-F]{6}")

# Selettori basati sulle chiavi dei contenitori (classi `st-key-*`, pubbliche).
_RULES = """
[class*="st-key-ds-danger"] button {
  color: var(--ds-color-status-error);
  border-color: var(--ds-color-status-error);
}

[class*="st-key-ds-primary"] button {
  color: var(--ds-color-action-text);
}

[class*="st-key-ds-error"] div:has(> input) {
  outline: thin solid var(--ds-color-status-error);
}

:root button:focus-visible,
:root input:focus-visible,
:root [role="combobox"]:focus-visible {
  outline: medium solid var(--ds-color-border-focus);
  outline-offset: var(--ds-space-1);
}
"""


def _adaptive_block() -> str:
    """Blocco `html:root` con `light-dark()` per i colori che differiscono tra i temi.

    `light-dark()` si risolve sull'elemento che usa la variabile, quindi il colore
    giusto vale anche se il modo letto da Streamlit e' sbagliato durante un cambio tema.
    """
    tokens = build_tokens.load_tokens()
    light = build_tokens.resolve(tokens, "light", "comfortable")
    dark = build_tokens.resolve(tokens, "dark", "comfortable")
    lines = ["html:root {"]
    for path in sorted(light, key=build_tokens.var_name):
        if path not in dark:
            continue
        light_value, dark_value = light[path], dark[path]
        if not (_HEX6_RE.fullmatch(light_value) and _HEX6_RE.fullmatch(dark_value)):
            continue
        if light_value.lower() == dark_value.lower():
            continue
        lines.append(
            f"  {build_tokens.var_name(path)}: light-dark({light_value}, {dark_value});"
        )
    lines.append("}")
    return "\n".join(lines) + "\n"


def build_css(mode: str = "light") -> str:
    """Restituisce il CSS del design system: variabili dei token e regole dei pezzi.

    Con mode="dark" aggiunge un blocco `:root` con le sole variabili scure che
    differiscono dal chiaro, per i temi scuri scelti da Streamlit. In entrambi i
    modi segue un blocco `html:root` con `light-dark()` per i colori adattivi.
    """
    return build_tokens.css_variables(mode) + "\n" + _adaptive_block() + _RULES


def _already_injected() -> bool:
    """Vero se in questo run lo stile e' gia' stato inserito; altrimenti lo segna."""
    ctx = get_script_run_ctx()
    if ctx is None:
        return False
    # `cursors` e' un nuovo dizionario a ogni esecuzione dello script.
    run_marker = ctx.cursors
    if st.session_state.get(_RUN_MARKER) is run_marker:
        return True
    st.session_state[_RUN_MARKER] = run_marker
    return False


def _theme_mode() -> str:
    """Modo del tema di Streamlit ("dark" o "light"); in caso di dubbio "light"."""
    try:
        theme_type = st.context.theme.type
    except (RuntimeError, AttributeError, KeyError, TypeError):
        return "light"
    return "dark" if theme_type == "dark" else "light"


def use_tokens() -> None:
    """Inserisce nella pagina i token come variabili CSS, una sola volta per esecuzione.

    Va chiamata all'inizio dello script; chiamarla piu' volte non duplica lo stile.
    St.html conserva il tag di stile, quindi non serve unsafe_allow_html.
    """
    if _already_injected():
        return
    st.html(f"<style>{build_css(_theme_mode())}</style>")
