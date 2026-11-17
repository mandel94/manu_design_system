"""Stili del core: l'unico modulo che scrive CSS e HTML.

Le variabili `--ds-*` si generano in memoria dai token (nessun file in
`tokens/dist/` e' necessario); le regole dei pezzi usano solo quelle variabili.
"""

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

from tools import build_tokens

_RUN_MARKER = "__ds_tokens_run"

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
"""

_MODES = ("light", "dark")


def build_css(mode: str = "light") -> str:
    """Restituisce il CSS del design system: variabili dei token e regole dei pezzi.

    Con mode="dark" aggiunge un blocco `:root` con le sole variabili scure che
    differiscono dal chiaro, per i temi scuri scelti da Streamlit.
    """
    if mode not in _MODES:
        raise ValueError(f"modo non valido: {mode!r} (ammessi: {_MODES})")
    tokens = build_tokens.load_tokens()
    light = build_tokens.resolve(tokens, "light", "comfortable")
    dark = build_tokens.resolve(tokens, "dark", "comfortable")
    compact = build_tokens.resolve(tokens, "light", "compact")
    variables = build_tokens._build_css(light, dark, compact)
    if mode == "dark":
        dark_names = [n for n in dark if light.get(n) != dark[n]]
        variables += "\n" + build_tokens._css_block(":root", dark, dark_names) + "\n"
    return variables + _RULES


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
