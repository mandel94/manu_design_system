"""Test del blocco adattivo `html:root` con `light-dark()` (fase rossa).

Problema reale: durante un cambio tema `st.context.theme.type` puo' essere
sbagliato, quindi le variabili `--ds-*` restano quelle del tema vecchio (testo
bianco sul pulsante primario #60A5FA = contrasto 2,5:1). Soluzione di progetto:
`core.styles.build_css(mode)`, per entrambi i modi e nella stessa posizione,
aggiunge un blocco con selettore `html:root` (specificita' maggiore del `:root`
standalone) che per ogni variabile COLORE diversa tra chiaro e scuro dichiara
`--ds-...: light-dark(<chiaro>, <scuro>);`. `light-dark()` si risolve
sull'elemento che usa `var()`, e `.stApp` ha il `color-scheme` del tema: cosi'
funziona senza rerun.

Il blocco sta dopo i tre blocchi base e prima della prima regola `st-key-ds-`;
la riga di apertura e' esattamente `html:root {` a inizio riga e il blocco si
chiude con `}` a inizio riga.

Stile e helper come in `test_core_theme_modes.py`.
"""

import re

import pytest

HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")
VAR_DECL_RE = re.compile(r"--ds-[\w-]+\s*:\s*[^;}]*;?")
STANDALONE_ROOT_RE = re.compile(r"^:root \{\n(.*?)^\}", re.MULTILINE | re.DOTALL)
# Blocco adattivo: apertura esatta `html:root {` a inizio riga, chiusura `}` a inizio riga.
ADAPTIVE_OPEN_RE = re.compile(r"^html:root \{$", re.MULTILINE)
ADAPTIVE_BLOCK_RE = re.compile(r"^html:root \{\n(.*?)^\}", re.MULTILINE | re.DOTALL)
HEX6_RE = re.compile(r"#[0-9A-Fa-f]{6}")
# Una riga di dichiarazione ammessa nel blocco: `  --ds-x: light-dark(#aaaaaa, #bbbbbb);`
LINE_RE = re.compile(
    r"^\s*(--ds-[\w-]+)\s*:\s*light-dark\((#[0-9A-Fa-f]{6}), (#[0-9A-Fa-f]{6})\);\s*$"
)

MODES = ["light", "dark"]


# --------------------------------------------------------------- helper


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


def adaptive_match(css):
    """Il match del blocco `html:root {`; fallisce con messaggio chiaro se manca."""
    opens = ADAPTIVE_OPEN_RE.findall(css)
    assert len(opens) == 1, (
        f"atteso esattamente un blocco `html:root {{` a inizio riga, trovati {len(opens)}"
    )
    match = ADAPTIVE_BLOCK_RE.search(css)
    assert match, "blocco `html:root {` non chiuso da `}` a inizio riga"
    return match


def adaptive_lines(css):
    """Righe non vuote del contenuto del blocco `html:root {`."""
    body = adaptive_match(css).group(1)
    return [line for line in body.split("\n") if line.strip()]


def adaptive_block(css):
    """Dichiarazioni `{variabile: (chiaro, scuro)}` in minuscolo; ogni riga deve essere valida."""
    out = {}
    for line in adaptive_lines(css):
        m = LINE_RE.match(line)
        assert m, f"riga non ammessa nel blocco `html:root`: {line!r}"
        name, light_value, dark_value = m.groups()
        assert name not in out, f"{name} dichiarata due volte"
        out[name] = (light_value.lower(), dark_value.lower())
    return out


def expected_adaptive():
    """Variabili attese: colori `#RRGGBB` che differiscono tra chiaro e scuro."""
    light, dark = token_maps()
    expected = {}
    for path, light_value in light.items():
        dark_value = dark.get(path)
        if dark_value is None:
            continue
        if not (HEX6_RE.fullmatch(light_value) and HEX6_RE.fullmatch(dark_value)):
            continue
        if light_value.lower() == dark_value.lower():
            continue
        expected[var_name(path)] = (light_value.lower(), dark_value.lower())
    return expected


def rules_only(css):
    return VAR_DECL_RE.sub("", css)


# ------------------------------------------- esistenza e unicita' del blocco


@pytest.mark.parametrize("mode", MODES)
def test_build_css_ha_esattamente_un_blocco_html_root(mode):
    css = build_css(mode)
    assert len(ADAPTIVE_OPEN_RE.findall(css)) == 1, "serve un solo `html:root {` a inizio riga"
    assert adaptive_lines(css), "blocco `html:root {` vuoto"


def test_il_blocco_html_root_e_identico_tra_chiaro_e_scuro():
    light_block = adaptive_match(build_css("light")).group(1)
    dark_block = adaptive_match(build_css("dark")).group(1)
    assert light_block == dark_block


# ------------------------------------------------------ contenuto del blocco


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_dichiara_light_dark_per_ogni_colore_che_differisce(mode):
    expected = expected_adaptive()
    assert expected, "precondizione: devono esistere colori diversi tra i due temi"
    block = adaptive_block(build_css(mode))
    missing = sorted(set(expected) - set(block))
    assert not missing, f"variabili senza light-dark(): {missing}"
    for name, pair in expected.items():
        assert block[name] == pair, f"{name}: atteso {pair}, trovato {block[name]}"


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_contiene_solo_le_variabili_colore_che_differiscono(mode):
    """Niente variabili uguali nei due temi, niente spaziature, raggi, ombre."""
    expected = expected_adaptive()
    block = adaptive_block(build_css(mode))
    assert block, "blocco `html:root {` vuoto o assente"
    extra = sorted(set(block) - set(expected))
    assert not extra, f"variabili che non devono stare nel blocco adattivo: {extra}"
    assert set(block) == set(expected)

    light, dark = token_maps()
    for path, light_value in light.items():
        if dark.get(path, light_value).lower() == light_value.lower():
            assert var_name(path) not in block, f"{var_name(path)} e' uguale nei due temi"
    for prefix in ("--ds-space-", "--ds-radius-", "--ds-shadow-", "--ds-font-"):
        assert not [n for n in block if n.startswith(prefix)], prefix


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_ha_solo_righe_di_dichiarazione_light_dark(mode):
    lines = adaptive_lines(build_css(mode))
    assert lines, "blocco `html:root {` vuoto o assente"
    for line in lines:
        assert LINE_RE.match(line), f"riga non ammessa: {line!r}"
    assert not [line for line in lines if "!important" in line]


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_ha_action_text_con_i_valori_dei_token(mode):
    light, dark = token_maps()
    path = "semantic.color.action.text"
    assert light[path].lower() != dark[path].lower(), "precondizione: il token deve differire"
    block = adaptive_block(build_css(mode))
    assert block.get(var_name(path)) == (light[path].lower(), dark[path].lower())


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_ha_status_error_con_i_valori_dei_token(mode):
    light, dark = token_maps()
    path = "semantic.color.status.error"
    assert light[path].lower() != dark[path].lower(), "precondizione: il token deve differire"
    block = adaptive_block(build_css(mode))
    assert block.get(var_name(path)) == (light[path].lower(), dark[path].lower())


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_ha_border_focus_con_i_valori_dei_token(mode):
    """Dipende dalla fetta del token di focus (vedi `test_core_focus.py`)."""
    light, dark = token_maps()
    path = "semantic.color.border.focus"
    assert path in light and path in dark, "token del focus assente"
    assert light[path].lower() != dark[path].lower(), "precondizione: il token deve differire"
    block = adaptive_block(build_css(mode))
    assert block.get(var_name(path)) == (light[path].lower(), dark[path].lower())


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_usa_la_sintassi_esatta_con_spazio_dopo_la_virgola(mode):
    """Forma letterale: `--ds-color-action-text: light-dark(<chiaro>, <scuro>);`."""
    light, dark = token_maps()
    path = "semantic.color.action.text"
    css = build_css(mode)
    block_text = adaptive_match(css).group(1).lower()
    literal = f"{var_name(path)}: light-dark({light[path]}, {dark[path]});".lower()
    assert literal in block_text, literal


# --------------------------------------------------------- posizione nel CSS


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_viene_dopo_i_blocchi_base_e_prima_delle_regole(mode):
    css = build_css(mode)
    start = adaptive_match(css).start()
    for existing in (
        ':root,\n[data-theme="light"] {',
        '[data-theme="dark"] {',
        '[data-density="compact"] {',
    ):
        assert css.index(existing) < start, f"il blocco adattivo deve seguire {existing!r}"
    first_rule = css.index("st-key-ds-")
    assert start < first_rule
    assert start < css.index("st-key-ds-danger")


@pytest.mark.parametrize("mode", MODES)
def test_il_blocco_ha_la_stessa_posizione_relativa_in_entrambi_i_modi(mode):
    """Stessa posizione: il testo prima del blocco e' lo stesso nei due modi,
    a parte l'eventuale blocco `:root {` standalone del modo scuro."""
    css = build_css(mode)
    before = css[: adaptive_match(css).start()]
    before = STANDALONE_ROOT_RE.sub("", before)
    light_css = build_css("light")
    light_before = light_css[: adaptive_match(light_css).start()]
    assert re.sub(r"\s+", " ", before) == re.sub(r"\s+", " ", light_before)


# ------------------------------------------------- guardie sul contratto


def test_build_css_light_non_ha_il_blocco_root_standalone():
    """Guardia (gia' coperta altrove): `html:root` non e' un `:root {` standalone."""
    css = build_css("light")
    assert not re.search(r"^:root \{", css, re.MULTILINE)
    assert adaptive_match(css), "il blocco adattivo deve esserci anche nel chiaro"


@pytest.mark.parametrize("mode", MODES)
def test_le_regole_senza_blocchi_di_variabili_non_hanno_esadecimali_ne_pixel(mode):
    css = build_css(mode)
    assert adaptive_lines(css), "blocco `html:root {` assente"
    rules = rules_only(css)
    assert "st-key-ds-danger" in rules, "regole dei pezzi assenti"
    assert not HEX_RE.findall(rules), HEX_RE.findall(rules)
    assert not PX_RE.search(rules), PX_RE.search(rules)
    assert "light-dark(" not in rules, "light-dark() deve stare solo nelle dichiarazioni di variabili"
