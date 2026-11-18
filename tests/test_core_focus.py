"""Test del focus da tastiera visibile (fase rossa).

Oggi il focus e' l'anello semitrasparente di Streamlit, circa 2,2:1 contro il
bianco: sotto il 3:1 che la regola 15 chiede per gli elementi grafici. Servono
un token (`semantic.color.border.focus`, percorso in `tokens.json`:
`semantic.<modo>.color.border.focus`) e una regola del core che lo usi.

Stile e helper come in `test_core_theme_modes.py`.
"""

import re

import pytest

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")

FOCUS_PATH = "semantic.color.border.focus"
FOCUS_SELECTORS = ("button:focus-visible", "input:focus-visible", '[role="combobox"]:focus-visible')
MODES = ["light", "dark"]


# --------------------------------------------------------------- helper


def build_css(*args, **kwargs):
    import core.styles

    return core.styles.build_css(*args, **kwargs)


def resolved(mode):
    from tools import build_tokens as bt

    return bt.resolve(bt.load_tokens(), mode, "comfortable")


def contrast(fg, bg):
    from tools import build_tokens as bt

    return bt.contrast_ratio(fg, bg)


def rule_bodies(css, selector_part):
    """Corpi delle regole il cui selettore contiene `selector_part`."""
    return [
        body
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
        if selector_part in selector
    ]


def focus_bodies(css):
    """Corpi delle regole il cui selettore contiene tutti e tre i selettori di focus."""
    return [
        body
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
        if all(part in selector for part in FOCUS_SELECTORS)
    ]


def focus_token(mode):
    flat = resolved(mode)
    assert FOCUS_PATH in flat, f"token {FOCUS_PATH} assente in {mode}"
    return flat[FOCUS_PATH]


# ------------------------------------------------------------ il token


@pytest.mark.parametrize("mode", MODES)
def test_il_token_border_focus_esiste_ed_e_un_colore_esadecimale(mode):
    value = focus_token(mode)
    assert re.fullmatch(r"#[0-9A-Fa-f]{6}", value), value


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    "background", ["semantic.color.background.page", "semantic.color.background.surface"]
)
def test_il_token_border_focus_ha_contrasto_almeno_3_contro_gli_sfondi(mode, background):
    """Regola 15: 3:1 per gli elementi grafici."""
    flat = resolved(mode)
    ratio = contrast(focus_token(mode), flat[background])
    assert ratio >= 3.0, f"{mode}: focus su {background} = {ratio:.2f}:1"


def test_il_token_border_focus_ha_valori_diversi_nei_due_temi():
    """Un solo colore non puo' stare a 3:1 sia su sfondo chiaro sia su sfondo scuro."""
    assert focus_token("light").lower() != focus_token("dark").lower()


# ------------------------------------------------------------ la regola


@pytest.mark.parametrize("mode", MODES)
def test_esiste_una_regola_con_i_tre_selettori_di_focus(mode):
    css = build_css(mode)
    assert focus_bodies(css), (
        "nessuna regola con `button:focus-visible`, `input:focus-visible` "
        "e `[role=\"combobox\"]:focus-visible` nel selettore"
    )


@pytest.mark.parametrize("mode", MODES)
def test_la_regola_di_focus_usa_il_token_per_l_outline(mode):
    bodies = focus_bodies(build_css(mode))
    assert bodies, "regola di focus assente"
    assert any(
        re.search(r"(?<![-\w])outline\s*:[^;]*var\(--ds-color-border-focus\)", b)
        for b in bodies
    ), bodies


@pytest.mark.parametrize("mode", MODES)
def test_la_regola_di_focus_ha_outline_offset_con_una_variabile_di_spaziatura(mode):
    bodies = focus_bodies(build_css(mode))
    assert bodies, "regola di focus assente"
    assert any(
        re.search(r"outline-offset\s*:[^;]*var\(--ds-space-", b) for b in bodies
    ), bodies


@pytest.mark.parametrize("mode", MODES)
def test_la_regola_di_focus_non_toglie_l_outline(mode):
    bodies = focus_bodies(build_css(mode))
    assert bodies, "regola di focus assente"
    for body in bodies:
        assert not re.search(r"(?<![-\w])outline\s*:\s*none", body), body
        assert not re.search(r"(?<![-\w])outline\s*:\s*0(?![\w.%])", body), body


@pytest.mark.parametrize("mode", MODES)
def test_la_regola_di_focus_non_ha_esadecimali_ne_pixel_ne_important(mode):
    bodies = focus_bodies(build_css(mode))
    assert bodies, "regola di focus assente"
    for body in bodies:
        assert not HEX_RE.findall(body), HEX_RE.findall(body)
        assert not PX_RE.search(body), PX_RE.search(body)
        assert "!important" not in body


# ---------------------------------------------- guardia sul contratto esistente


@pytest.mark.parametrize("mode", MODES)
def test_la_regola_esistente_dei_pezzi_non_e_toccata(mode):
    """Guardia: la regola d'errore (`st-key-ds-error`) continua a esistere."""
    css = build_css(mode)
    assert focus_bodies(css), "regola di focus assente (la guardia vale solo con la fetta)"
    bodies = rule_bodies(css, "st-key-ds-error")
    assert bodies, "regola `st-key-ds-error` sparita"
    assert any(
        re.search(r"outline\s*:\s*thin solid var\(--ds-color-status-error\)", b) for b in bodies
    ), bodies


# ------------------------------------------------- specificita' della regola


@pytest.mark.parametrize("mode", MODES)
def test_i_selettori_della_regola_di_focus_hanno_il_prefisso_root(mode):
    """Specificita' 0,2,1: batte la regola emotion di Streamlit (0,2,0) con `outline: none`.

    Il blocco standalone `:root {` resta solo nel modo scuro, quindi nel modo chiaro
    nessuna riga deve iniziare con `:root {`; nel modo scuro non si asserisce altro.
    """
    css = build_css(mode)
    selectors = [
        selector
        for selector, _body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
        if ":focus-visible" in selector
    ]
    assert selectors, "nessuna regola con `:focus-visible` nel selettore"
    for selector in selectors:
        entries = [entry.strip() for entry in selector.split(",")]
        for entry in entries:
            assert entry.startswith(":root "), f"voce senza prefisso `:root `: {entry!r}"
            assert ":focus-visible" in entry, entry
    if mode == "light":
        violazioni = [line for line in css.splitlines() if line.startswith(":root {")]
        assert not violazioni, violazioni
