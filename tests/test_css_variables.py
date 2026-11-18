"""Test di `tools.build_tokens.css_variables(mode)` (fase rossa, fetta 4a).

Descrivono il comportamento voluto: la parte "variabili" del CSS (blocchi
`:root`/`[data-theme="light"]`, `[data-theme="dark"]`, `[data-density="compact"]`
e, solo per il modo scuro, il blocco `:root {` standalone) e' una funzione
PUBBLICA di `tools.build_tokens`; `core.styles.build_css(mode)` la usa e non
tocca piu' le funzioni private (`build_tokens._...`).

Il modulo si importa dentro i test (non a livello di file) cosi' ogni test
fallisce da solo se la funzionalita' manca.
"""

import importlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
STYLES_PY = ROOT / "core" / "styles.py"

# Blocco `:root {` standalone: selettore esattamente `:root {` a inizio riga
# (il blocco base inizia con `:root,` e non coincide).
STANDALONE_ROOT_RE = re.compile(r"^:root \{", re.MULTILINE)


# --------------------------------------------------------------- helper


def bt():
    """Importa il modulo di produzione al momento dell'uso."""
    return importlib.import_module("tools.build_tokens")


def css_variables(*args, **kwargs):
    return bt().css_variables(*args, **kwargs)


def build_css(*args, **kwargs):
    import core.styles

    return core.styles.build_css(*args, **kwargs)


# ------------------------------------- build_css parte da css_variables


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_build_css_inizia_con_le_variabili_di_css_variables(mode):
    variables = css_variables(mode)
    assert variables, "css_variables non deve restituire una stringa vuota"
    assert build_css(mode).startswith(variables)


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_build_css_aggiunge_le_regole_dopo_le_variabili(mode):
    variables = css_variables(mode)
    rest = build_css(mode)[len(variables):]
    assert "st-key-ds-danger" in rest, "le regole dei pezzi seguono le variabili"
    assert "st-key-ds-danger" not in variables, "css_variables ha solo variabili"


# ------------------------------------------------ contenuto di css_variables


def test_css_variables_e_una_stringa_e_light_e_il_default():
    assert isinstance(css_variables("light"), str)
    assert css_variables() == css_variables("light")


def test_css_variables_accetta_mode_come_keyword():
    assert css_variables(mode="dark") == css_variables("dark")


def test_css_variables_light_ha_il_colore_azione_e_il_blocco_compatto():
    css = css_variables("light")
    assert "--ds-color-action-default" in css
    assert '[data-density="compact"]' in css


def test_css_variables_light_ha_i_tre_blocchi_base_e_non_il_root_standalone():
    css = css_variables("light")
    assert ':root,\n[data-theme="light"] {' in css
    assert '[data-theme="dark"] {' in css
    assert not STANDALONE_ROOT_RE.search(css)


def test_css_variables_light_non_ha_regole_dei_pezzi():
    css = css_variables("light")
    assert "st-key-" not in css
    assert "var(--ds-" not in css, "solo dichiarazioni di variabili, nessun uso"


def test_css_variables_dark_ha_il_blocco_root_standalone_dopo_i_blocchi_base():
    css = css_variables("dark")
    match = STANDALONE_ROOT_RE.search(css)
    assert match, "blocco `:root {` standalone mancante"
    for base in (
        ':root,\n[data-theme="light"] {',
        '[data-theme="dark"] {',
        '[data-density="compact"] {',
    ):
        assert css.index(base) < match.start(), f"il blocco standalone deve seguire {base!r}"


def test_css_variables_dark_aggiunge_solo_il_blocco_root_al_chiaro():
    light = css_variables("light")
    dark = css_variables("dark")
    assert dark.startswith(light.rstrip("\n"))
    tail = dark[len(light.rstrip("\n")):]
    assert STANDALONE_ROOT_RE.search(tail), "in coda c'e' il blocco `:root {`"
    assert "--ds-color-action-default" in tail


def test_css_variables_dark_il_blocco_root_ha_il_valore_scuro_del_colore_azione():
    tokens = bt().load_tokens()
    light = bt().resolve(tokens, "light", "comfortable")
    dark = bt().resolve(tokens, "dark", "comfortable")
    path = "semantic.color.action.default"
    assert dark[path] != light[path], "precondizione: il token deve differire tra i temi"
    css = css_variables("dark")
    match = re.search(r"^:root \{\n(.*?)^\}", css, re.MULTILINE | re.DOTALL)
    assert match, "blocco `:root {` standalone mancante"
    assert f"--ds-color-action-default: {dark[path]};" in match.group(1)


# ------------------------------------------------------- modo non valido


@pytest.mark.parametrize("mode", ["blu", "", "DARK", "Light"])
def test_css_variables_modo_non_valido_solleva_value_error(mode):
    with pytest.raises(ValueError):
        css_variables(mode)


# --------------------------- core/styles.py non usa piu' le funzioni private


def test_styles_py_non_usa_le_funzioni_private_di_build_tokens():
    source = STYLES_PY.read_text(encoding="utf-8")
    assert "build_tokens." in source or "css_variables" in source, (
        "precondizione: styles.py deve ancora usare build_tokens"
    )
    assert "build_tokens._" not in source
