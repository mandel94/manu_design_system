"""Test delle correzioni emerse dalla verifica a vista di `core/` (fase rossa).

Descrivono il comportamento voluto:
- `build_css(mode)` con un blocco `:root { ... }` di variabili scure (A);
- `use_tokens()` sceglie il modo da `st.context.theme.type` (B);
- il bottone primario ha il suo contenitore `ds-primary-<key>` (C);
- il bordo d'errore contorna il contenitore dell'input (D).

Stile e fixture come in `test_core_components.py`: `AppTest.from_string`, `core`
importato dentro gli script e dentro i test. Il tema di AppTest si imposta con il
dizionario `at.context["theme"]` (`AppTest.context` e' un dict, non un oggetto con
attributi: vedi `streamlit/testing/v1/app_test.py`).
"""

import re
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")
VAR_DECL_RE = re.compile(r"--ds-[\w-]+\s*:\s*[^;}]*;?")
# Blocco `:root {` standalone: selettore esattamente `:root {` a inizio riga
# (il blocco esistente inizia con `:root,` e non coincide).
STANDALONE_ROOT_RE = re.compile(r"^:root \{\n(.*?)^\}", re.MULTILINE | re.DOTALL)
DECL_RE = re.compile(r"^\s*(--ds-[\w-]+)\s*:\s*([^;]+);", re.MULTILINE)


# --------------------------------------------------------------- helper


def run(body, theme=None):
    """Esegue uno script di prova; se `theme` e' dato lo imposta nel contesto."""
    script = "import streamlit as st\nimport core\n" + textwrap.dedent(body)
    at = AppTest.from_string(script, default_timeout=15)
    if theme is not None:
        at.context["theme"] = theme
    return at.run()


def has_key(at, key):
    try:
        at.get_by_key(key)
    except KeyError:
        return False
    return True


def style_blocks(at):
    return [h.value for h in at.html if "<style" in h.value]


def build_css(*args, **kwargs):
    import core.styles

    return core.styles.build_css(*args, **kwargs)


def var_name(path):
    """`semantic.color.action.text` -> `--ds-color-action-text`."""
    return "--ds-" + "-".join(path.split(".")[1:])


def token_maps():
    from tools import build_tokens as bt

    tokens = bt.load_tokens()
    light = bt.resolve(tokens, "light", "comfortable")
    dark = bt.resolve(tokens, "dark", "comfortable")
    return light, dark


def standalone_block(css):
    """Dichiarazioni `{variabile: valore}` del blocco `:root {` standalone, o None."""
    matches = list(STANDALONE_ROOT_RE.finditer(css))
    assert len(matches) <= 1, "piu' di un blocco `:root {` standalone"
    if not matches:
        return None
    return {n: v.strip() for n, v in DECL_RE.findall(matches[0].group(1))}


def data_theme_dark_block(css):
    m = re.search(r'^\[data-theme="dark"\] \{\n(.*?)^\}', css, re.MULTILINE | re.DOTALL)
    assert m, "blocco [data-theme=\"dark\"] assente"
    return {n: v.strip() for n, v in DECL_RE.findall(m.group(1))}


def rules_only(css):
    return VAR_DECL_RE.sub("", css)


def rule_bodies(css, selector_part):
    """Corpi delle regole il cui selettore contiene `selector_part`."""
    return [
        body
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
        if selector_part in selector
    ]


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


# ------------------------------------------------ A. build_css(mode)


def test_build_css_light_coincide_con_il_default():
    assert build_css("light") == build_css()


def test_build_css_accetta_mode_come_keyword():
    assert build_css(mode="dark") == build_css("dark")


def test_build_css_light_non_ha_il_blocco_root_standalone():
    css = build_css("light")
    assert not re.search(r"^:root \{", css, re.MULTILINE)
    assert 'data-theme="dark"' in css, "il blocco [data-theme=\"dark\"] esistente resta"


def test_build_css_dark_ha_il_blocco_root_standalone():
    css = build_css("dark")
    assert re.search(r"^:root \{", css, re.MULTILINE), "blocco `:root {` mancante"
    assert standalone_block(css), "blocco `:root {` vuoto"


def test_build_css_dark_e_light_piu_il_blocco_root():
    """Il resto dell'output scuro e' identico a quello chiaro."""
    dark = build_css("dark")
    match = STANDALONE_ROOT_RE.search(dark)
    assert match, "blocco `:root {` mancante"
    without_block = dark[: match.start()] + dark[match.end():]
    assert squash(without_block) == squash(build_css("light"))


def test_build_css_dark_action_text_ha_il_valore_scuro_dei_token():
    light, dark = token_maps()
    path = "semantic.color.action.text"
    assert dark[path] != light[path], "precondizione: il token deve differire tra i temi"
    block = standalone_block(build_css("dark"))
    assert block, "blocco `:root {` mancante"
    assert block[var_name(path)].lower() == dark[path].lower()


def test_build_css_dark_status_error_ha_il_valore_scuro_dei_token():
    light, dark = token_maps()
    path = "semantic.color.status.error"
    assert dark[path] != light[path], "precondizione: il token deve differire tra i temi"
    block = standalone_block(build_css("dark"))
    assert block, "blocco `:root {` mancante"
    assert block[var_name(path)].lower() == dark[path].lower()


def test_build_css_dark_il_blocco_ha_solo_variabili_che_differiscono_dal_chiaro():
    light, dark = token_maps()
    block = standalone_block(build_css("dark"))
    assert block, "blocco `:root {` mancante"
    expected = {
        var_name(p): v.lower() for p, v in dark.items() if light.get(p) != v
    }
    assert {n: v.lower() for n, v in block.items()} == expected
    # Variabili uguali nei due temi non devono comparire.
    for path, value in light.items():
        if dark.get(path) == value:
            assert var_name(path) not in block, f"{var_name(path)} e' uguale nei due temi"
    assert "--ds-space-gap" not in block
    assert "--ds-radius-md" not in block


def test_build_css_dark_il_blocco_root_ha_le_stesse_variabili_del_blocco_data_theme_dark():
    css = build_css("dark")
    block = standalone_block(css)
    assert block, "blocco `:root {` mancante"
    assert block == data_theme_dark_block(css)


def test_build_css_dark_il_blocco_root_viene_dopo_le_variabili_e_prima_delle_regole():
    css = build_css("dark")
    match = STANDALONE_ROOT_RE.search(css)
    assert match, "blocco `:root {` mancante"
    start = match.start()
    for existing in (
        ':root,\n[data-theme="light"] {',
        '[data-theme="dark"] {',
        '[data-density="compact"] {',
    ):
        assert css.index(existing) < start, f"il blocco standalone deve seguire {existing!r}"
    assert start < css.index("st-key-ds-danger")
    assert start < css.index("st-key-ds-error")


@pytest.mark.parametrize("mode", ["blu", "", "DARK", "Light", None])
def test_build_css_modo_non_valido_solleva_value_error(mode):
    with pytest.raises(ValueError):
        build_css(mode)


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_build_css_le_regole_non_hanno_esadecimali_ne_pixel_in_nessun_modo(mode):
    rules = rules_only(build_css(mode))
    assert "st-key-ds-danger" in rules, "regole dei pezzi assenti"
    assert not HEX_RE.findall(rules), HEX_RE.findall(rules)
    assert not PX_RE.search(rules), PX_RE.search(rules)


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_build_css_non_usa_selettori_privati_in_nessun_modo(mode):
    css = build_css(mode)
    assert "st-key-ds-danger" in css, "regole dei pezzi assenti"
    assert "data-testid" not in css
    assert "emotion" not in css
    assert not re.search(r"\.st[A-Z]", css), "classe privata tipo .stButton"


# ----------------------------------------- B. use_tokens e tema di Streamlit


def test_use_tokens_in_dark_inietta_il_blocco_root_con_i_valori_scuri():
    light, dark = token_maps()
    path = "semantic.color.action.text"
    at = run("core.use_tokens()", theme="dark")
    assert not at.exception
    blocks = style_blocks(at)
    assert len(blocks) == 1
    block = standalone_block(blocks[0])
    assert block, "blocco `:root {` mancante nel CSS iniettato"
    assert block[var_name(path)].lower() == dark[path].lower()


def test_use_tokens_in_dark_inietta_build_css_dark():
    at = run("core.use_tokens()", theme="dark")
    assert not at.exception
    assert build_css("dark") in style_blocks(at)[0]


def test_use_tokens_in_light_non_ha_il_blocco_root_standalone():
    at = run("core.use_tokens()", theme="light")
    assert not at.exception
    blocks = style_blocks(at)
    assert len(blocks) == 1
    assert standalone_block(blocks[0]) is None
    assert build_css("light") in blocks[0]


def test_use_tokens_senza_tema_si_comporta_come_light():
    at = run("core.use_tokens()")
    assert not at.exception
    blocks = style_blocks(at)
    assert len(blocks) == 1
    assert standalone_block(blocks[0]) is None
    assert build_css("light") in blocks[0]


def test_use_tokens_in_dark_chiamato_due_volte_inietta_una_sola_volta():
    at = run(
        """
        core.use_tokens()
        core.use_tokens()
        """,
        theme="dark",
    )
    assert not at.exception
    assert len(style_blocks(at)) == 1


def test_use_tokens_in_dark_inietta_una_volta_anche_a_ogni_nuovo_run():
    at = run("core.use_tokens()", theme="dark")
    at.run()
    assert not at.exception
    blocks = style_blocks(at)
    assert len(blocks) == 1
    assert standalone_block(blocks[0])


@pytest.mark.parametrize("theme_type", ["sepia", "", None])
def test_use_tokens_con_tema_sconosciuto_non_solleva_e_usa_light(monkeypatch, theme_type):
    from streamlit.runtime.context import ContextProxy, StreamlitTheme

    monkeypatch.setattr(
        ContextProxy,
        "theme",
        property(lambda self: StreamlitTheme({"type": theme_type})),
    )
    at = run("core.use_tokens()")
    assert not at.exception
    blocks = style_blocks(at)
    assert len(blocks) == 1
    assert standalone_block(blocks[0]) is None
    assert build_css("light") in blocks[0]


def test_use_tokens_con_contesto_non_disponibile_non_solleva_e_usa_light(monkeypatch):
    from streamlit.runtime.context import ContextProxy

    def broken(self):
        raise RuntimeError("contesto non disponibile")

    monkeypatch.setattr(ContextProxy, "theme", property(broken))
    at = run("core.use_tokens()")
    assert not at.exception
    blocks = style_blocks(at)
    assert len(blocks) == 1
    assert standalone_block(blocks[0]) is None


# ------------------------------------------- C. bottone primario e suo stile


def test_button_primary_crea_il_contenitore_primary():
    at = run("""
        core.button("Salva", key="b", variant="primary")
    """)
    assert not at.exception
    assert has_key(at, "ds-primary-b")
    assert not has_key(at, "ds-danger-b")


def test_button_variante_di_default_crea_il_contenitore_primary():
    at = run("""
        core.button("Salva", key="b")
    """)
    assert not at.exception
    assert has_key(at, "ds-primary-b")


@pytest.mark.parametrize("variant", ["secondary", "tertiary"])
def test_button_secondary_e_tertiary_non_creano_contenitori_primary_o_danger(variant):
    at = run(f"""
        core.button("Salva", key="b", variant="{variant}")
    """)
    assert not at.exception
    assert at.button(key="b").label == "Salva"
    assert not has_key(at, "ds-primary-b")
    assert not has_key(at, "ds-danger-b")


def test_button_danger_non_crea_il_contenitore_primary():
    at = run("""
        core.button("Elimina", key="b", variant="danger")
    """)
    assert not at.exception
    assert has_key(at, "ds-danger-b")
    assert not has_key(at, "ds-primary-b")


def test_button_primary_resta_trovabile_per_chiave_e_il_click_restituisce_true():
    at = run("""
        clicked = core.button("Salva", key="b", variant="primary")
        st.text(f"RESULT={clicked!r}")
    """)
    assert not at.exception
    button = at.button(key="b")
    assert button.label == "Salva"
    assert button.proto.type == "primary"
    at.button(key="b").click().run()
    assert not at.exception
    assert [t.value for t in at.text if t.value.startswith("RESULT=")] == ["RESULT=True"]


def test_build_css_ha_la_regola_del_testo_del_pulsante_primario():
    for mode in ("light", "dark"):
        bodies = rule_bodies(build_css(mode), "st-key-ds-primary")
        assert bodies, f"nessuna regola con selettore `st-key-ds-primary` ({mode})"
        assert any(
            re.search(r"(?<![-\w])color\s*:\s*var\(--ds-color-action-text\)", b)
            for b in bodies
        ), bodies


# ---------------------------------------- D. bordo d'errore sul contenitore


def test_build_css_la_regola_d_errore_contorna_il_contenitore_dell_input():
    css = build_css()
    selectors = [
        s
        for s, _ in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
        if "st-key-ds-error" in s
    ]
    assert selectors, "nessuna regola per st-key-ds-error"
    assert any("div:has(> input)" in s for s in selectors), selectors
    bodies = rule_bodies(css, "div:has(> input)")
    assert any(
        re.search(r"outline\s*:\s*thin solid var\(--ds-color-status-error\)", b)
        for b in bodies
    ), bodies


def test_build_css_la_regola_d_errore_non_contorna_piu_l_input_direttamente():
    css = build_css()
    assert "st-key-ds-error" in css
    assert not re.search(r'st-key-ds-error"\]\s*input\s*[,{]', css)
    for mode in ("light", "dark"):
        assert not re.search(r'st-key-ds-error"\]\s*input\s*[,{]', build_css(mode))


# ------------------------------- E. larghezza dei contenitori dei bottoni


def width_spec(at, key):
    """Campo attivo di `width_config` del Block con quella chiave (es. `use_content`)."""
    return at.get_by_key(key).proto.width_config.WhichOneof("width_spec")


@pytest.mark.parametrize("variant", ["primary", "danger"])
def test_button_il_contenitore_della_variante_ha_larghezza_content(variant):
    """In un `st.container(horizontal=True)` il pulsante deve restare compatto."""
    at = run(f"""
        core.button("Azione", key="b", variant="{variant}")
    """)
    assert not at.exception
    block = at.get_by_key(f"ds-{variant}-b")
    assert block.proto.width_config.use_content is True
    assert not block.proto.width_config.use_stretch
    assert width_spec(at, f"ds-{variant}-b") == "use_content"


@pytest.mark.parametrize("variant", ["primary", "danger"])
def test_button_la_larghezza_content_resta_dentro_un_contenitore_orizzontale(variant):
    at = run(f"""
        with st.container(horizontal=True):
            core.button("Uno", key="a", variant="{variant}")
            core.button("Due", key="b", variant="{variant}")
    """)
    assert not at.exception
    for key in ("a", "b"):
        assert width_spec(at, f"ds-{variant}-{key}") == "use_content"


def test_controllo_contenitore_senza_width_non_ha_use_content():
    """Contrasto: il default di `st.container` e' stretch, quindi la sonda discrimina."""
    at = run("""
        with st.container(key="x"):
            st.text("dentro")
    """)
    assert not at.exception
    config = at.get_by_key("x").proto.width_config
    assert config.use_content is False
    assert config.use_stretch is True
    assert width_spec(at, "x") == "use_stretch"


def test_controllo_contenitore_con_width_content_espone_use_content():
    """Controllo della sonda: `width="content"` e' visibile come `use_content`."""
    at = run("""
        with st.container(key="x", width="content"):
            st.text("dentro")
    """)
    assert not at.exception
    assert width_spec(at, "x") == "use_content"
