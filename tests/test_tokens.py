"""Test dei token del design system (fase rossa).

Descrivono il comportamento voluto di `tokens/tokens.json` e di
`tools/build_tokens.py`. Il modulo viene importato dentro i test (non a livello
di file) cosi' ogni test fallisce da solo se la funzionalita' manca.
"""

import copy
import importlib
import json
import re
import shutil
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOKENS_JSON = ROOT / "tokens" / "tokens.json"

MODES = ["light", "dark"]
DENSITIES = ["comfortable", "compact"]
COMBOS = [(m, d) for m in MODES for d in DENSITIES]

REF_RE = re.compile(r"\{([^{}]+)\}")
HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

MIN_SEMANTIC_KEYS = [
    "color.background.page",
    "color.background.surface",
    "color.text.primary",
    "color.text.secondary",
    "color.border.default",
    "color.action.default",
    "color.action.text",
    "color.status.success",
    "color.status.warning",
    "color.status.error",
]


# --------------------------------------------------------------- helper


def bt():
    """Importa il modulo di produzione al momento dell'uso."""
    return importlib.import_module("tools.build_tokens")


def raw_tokens():
    """Legge direttamente il JSON (senza passare dal modulo di produzione)."""
    with TOKENS_JSON.open(encoding="utf-8") as f:
        return json.load(f)


def is_leaf(node):
    return isinstance(node, dict) and "$value" in node


def leaves(group, prefix=""):
    """Mappa piatta percorso -> nodo foglia, per un gruppo annidato."""
    out = {}
    for key, node in group.items():
        if key.startswith("$"):
            continue
        path = f"{prefix}.{key}" if prefix else key
        if is_leaf(node):
            out[path] = node
        elif isinstance(node, dict):
            out.update(leaves(node, path))
    return out


def values(group):
    return {p: n["$value"] for p, n in leaves(group).items()}


def categorical_keys(semantic_group):
    pat = re.compile(r"^color\.data\.categorical\.(\d+)$")
    return sorted(k for k in leaves(semantic_group) if pat.match(k))


def synthetic(light_extra=None, primitive_extra=None, component=None):
    """Dizionario di token minimo ma completo, per i test su dati sintetici."""
    tokens = {
        "primitive": {
            "color": {"ink": {"$value": "#111111", "$type": "color"},
                      "paper": {"$value": "#eeeeee", "$type": "color"}},
            "space": {"1": {"$value": "4px", "$type": "dimension"},
                      "2": {"$value": "8px", "$type": "dimension"}},
        },
        "semantic": {
            "light": {"color": {"text": {"primary": {
                "$value": "{primitive.color.ink}", "$type": "color"}}}},
            "dark": {"color": {"text": {"primary": {
                "$value": "{primitive.color.paper}", "$type": "color"}}}},
        },
        "density": {
            "comfortable": {"space": {"gap": {
                "$value": "{primitive.space.2}", "$type": "dimension"}}},
            "compact": {"space": {"gap": {
                "$value": "{primitive.space.1}", "$type": "dimension"}}},
        },
        "component": component or {},
    }
    if light_extra:
        tokens["semantic"]["light"]["color"]["text"]["extra"] = light_extra
    if primitive_extra:
        tokens["primitive"]["color"].update(primitive_extra)
    return tokens


# ------------------------------------------- 1. file unico e riferimenti


def test_esiste_un_solo_file_di_token():
    files = sorted(p.name for p in (ROOT / "tokens").glob("*.json"))
    assert files == ["tokens.json"]


def test_load_tokens_di_default_legge_il_file_della_radice():
    tokens = bt().load_tokens()
    assert tokens == raw_tokens()
    for level in ("primitive", "semantic", "density", "component"):
        assert level in tokens


def test_load_tokens_con_percorso_esplicito(tmp_path):
    target = tmp_path / "altri.json"
    data = synthetic()
    target.write_text(json.dumps(data), encoding="utf-8")
    assert bt().load_tokens(target) == data


def test_ogni_foglia_ha_value_e_type():
    tokens = raw_tokens()
    for level in ("primitive", "semantic", "density", "component"):
        for path, node in leaves(tokens[level]).items():
            assert "$type" in node, f"{level}.{path} senza $type"


@pytest.mark.parametrize("mode,density", COMBOS)
def test_tutti_i_riferimenti_si_risolvono(mode, density):
    flat = bt().resolve(raw_tokens(), mode, density)
    assert flat, "resolve ha restituito una mappa vuota"
    for path, value in flat.items():
        assert isinstance(value, str), path
        assert not REF_RE.search(value), f"{path} ha ancora un riferimento: {value}"


@pytest.mark.parametrize("mode,density", COMBOS)
def test_resolve_toglie_il_prefisso_del_modo_e_della_densita(mode, density):
    flat = bt().resolve(raw_tokens(), mode, density)
    assert "semantic.color.text.primary" in flat
    assert "density.space.gap" in flat
    assert "primitive.color.neutral.50" in flat
    assert not any(k.startswith(("semantic.light.", "semantic.dark.")) for k in flat)
    assert not any(
        k.startswith(("density.comfortable.", "density.compact.")) for k in flat
    )


def test_i_riferimenti_semantici_dei_componenti_seguono_il_modo():
    tokens = raw_tokens()
    for mode in MODES:
        flat = bt().resolve(tokens, mode, "comfortable")
        assert flat["component.button.background"] == flat[
            "semantic.color.action.default"
        ]


def test_resolve_su_dati_sintetici_rispetta_modo_e_densita():
    tokens = synthetic(
        component={"label": {"color": {
            "$value": "{semantic.color.text.primary}", "$type": "color"}}}
    )
    light = bt().resolve(tokens, "light", "comfortable")
    dark = bt().resolve(tokens, "dark", "compact")
    assert light["semantic.color.text.primary"] == "#111111"
    assert light["component.label.color"] == "#111111"
    assert dark["semantic.color.text.primary"] == "#eeeeee"
    assert dark["component.label.color"] == "#eeeeee"
    assert light["density.space.gap"] == "8px"
    assert dark["density.space.gap"] == "4px"


def test_resolve_riferimento_inesistente_solleva_token_error():
    tokens = synthetic(
        light_extra={"$value": "{primitive.color.non_esiste}", "$type": "color"}
    )
    with pytest.raises(bt().TokenError):
        bt().resolve(tokens, "light", "comfortable")


def test_resolve_ciclo_solleva_token_error():
    tokens = synthetic(
        primitive_extra={
            "a": {"$value": "{primitive.color.b}", "$type": "color"},
            "b": {"$value": "{primitive.color.a}", "$type": "color"},
        }
    )
    with pytest.raises(bt().TokenError):
        bt().resolve(tokens, "light", "comfortable")


def test_resolve_non_modifica_i_token_in_ingresso():
    tokens = synthetic()
    snapshot = copy.deepcopy(tokens)
    bt().resolve(tokens, "dark", "compact")
    assert tokens == snapshot


# ------------------------- 2. stesse chiavi tra modi/densita' e chiavi minime


def test_light_e_dark_hanno_le_stesse_chiavi_foglia():
    sem = raw_tokens()["semantic"]
    assert set(sem) == {"light", "dark"}
    assert set(leaves(sem["light"])) == set(leaves(sem["dark"]))


def test_comfortable_e_compact_hanno_le_stesse_chiavi_foglia():
    dens = raw_tokens()["density"]
    assert set(dens) == {"comfortable", "compact"}
    assert set(leaves(dens["comfortable"])) == set(leaves(dens["compact"]))
    assert leaves(dens["comfortable"]), "nessun token di densita'"


@pytest.mark.parametrize("mode", MODES)
def test_chiavi_semantiche_minime_presenti(mode):
    keys = set(leaves(raw_tokens()["semantic"][mode]))
    missing = [k for k in MIN_SEMANTIC_KEYS if k not in keys]
    assert not missing, f"chiavi mancanti in {mode}: {missing}"


@pytest.mark.parametrize("mode", MODES)
def test_palette_sequenziale_e_divergente_hanno_sette_passi(mode):
    keys = set(leaves(raw_tokens()["semantic"][mode]))
    for family in ("sequential", "diverging"):
        for i in range(1, 8):
            assert f"color.data.{family}.{i}" in keys, f"{family}.{i} in {mode}"


def test_chiavi_di_densita_minime_presenti():
    keys = set(leaves(raw_tokens()["density"]["comfortable"]))
    for k in ("space.inset", "space.gap", "row.height"):
        assert k in keys, k


# ------------------------------------------------------------ 3. scale


def test_spaziature_primitive_sono_multipli_di_4px():
    space = values(raw_tokens()["primitive"]["space"])
    assert space, "nessun token primitive.space"
    for name, value in space.items():
        m = re.fullmatch(r"(\d+)px", value)
        assert m, f"space.{name} non e' in px: {value}"
        assert int(m.group(1)) % 4 == 0, f"space.{name}={value} non multiplo di 4"


def test_scala_tipografica_ha_esattamente_sei_misure():
    sizes = leaves(raw_tokens()["primitive"]["font"]["size"])
    assert set(sizes) == {"xs", "sm", "base", "lg", "xl", "2xl"}
    assert len(sizes) == 6


@pytest.mark.parametrize("mode", MODES)
def test_palette_categorica_tra_6_e_8_colori(mode):
    keys = categorical_keys(raw_tokens()["semantic"][mode])
    assert 6 <= len(keys) <= 8, f"{len(keys)} colori categorici in {mode}"
    expected = [f"color.data.categorical.{i}" for i in range(1, len(keys) + 1)]
    assert keys == sorted(expected), "numerazione non consecutiva da 1"


# ------------------------------------------------------- 4. contrasto WCAG


def test_contrast_ratio_bianco_su_nero_e_21():
    assert bt().contrast_ratio("#ffffff", "#000000") == pytest.approx(21.0)
    assert bt().contrast_ratio("#000000", "#ffffff") == pytest.approx(21.0)


def test_contrast_ratio_stesso_colore_e_1():
    assert bt().contrast_ratio("#336699", "#336699") == pytest.approx(1.0)


def test_contrast_ratio_grigio_777_su_bianco():
    # Valore noto WCAG: #777777 su bianco = 4.48 circa (sotto 4.5).
    assert bt().contrast_ratio("#777777", "#ffffff") == pytest.approx(4.48, abs=0.01)


def _flat(mode):
    return bt().resolve(raw_tokens(), mode, "comfortable")


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("fg", ["text.primary", "text.secondary"])
@pytest.mark.parametrize("bg", ["background.page", "background.surface"])
def test_contrasto_testo_almeno_4_5(mode, fg, bg):
    flat = _flat(mode)
    ratio = bt().contrast_ratio(
        flat[f"semantic.color.{fg}"], flat[f"semantic.color.{bg}"]
    )
    assert ratio >= 4.5, f"{mode}: {fg} su {bg} = {ratio:.2f}"


@pytest.mark.parametrize("mode", MODES)
def test_contrasto_testo_azione_su_sfondo_azione(mode):
    flat = _flat(mode)
    ratio = bt().contrast_ratio(
        flat["semantic.color.action.text"], flat["semantic.color.action.default"]
    )
    assert ratio >= 4.5, f"{mode}: action.text su action.default = {ratio:.2f}"


@pytest.mark.parametrize("mode", MODES)
def test_contrasto_colori_categorici_e_stati_su_surface_almeno_3(mode):
    flat = _flat(mode)
    surface = flat["semantic.color.background.surface"]
    names = categorical_keys(raw_tokens()["semantic"][mode])
    names +=["color.status.success", "color.status.warning", "color.status.error"]
    assert len(names) >= 9
    failures = []
    for name in names:
        ratio = bt().contrast_ratio(flat[f"semantic.{name}"], surface)
        if ratio < 3.0:
            failures.append(f"{name}={ratio:.2f}")
    assert not failures, f"{mode}: sotto 3:1 su surface: {failures}"


# --------------------------------------------------------------- 5. build


@pytest.fixture
def repo_copy(tmp_path):
    (tmp_path / "tokens").mkdir()
    shutil.copy(TOKENS_JSON, tmp_path / "tokens" / "tokens.json")
    return tmp_path


def _block(css, selector_regex):
    m = re.search(selector_regex + r"\s*\{(.*?)\}", css, re.DOTALL)
    assert m, f"blocco CSS non trovato: {selector_regex}"
    return m.group(1)


ROOT_SEL = r':root,\s*\[data-theme="light"\]'
DARK_SEL = r'\[data-theme="dark"\]'
COMPACT_SEL = r'\[data-density="compact"\]'


def test_build_genera_css_e_config(repo_copy):
    written = bt().build(repo_copy)
    css = repo_copy / "tokens" / "dist" / "tokens.css"
    config = repo_copy / ".streamlit" / "config.toml"
    assert css.is_file()
    assert config.is_file()
    assert {Path(p).resolve() for p in written} == {css.resolve(), config.resolve()}


def test_build_css_ha_selettori_e_variabili(repo_copy):
    bt().build(repo_copy)
    css = (repo_copy / "tokens" / "dist" / "tokens.css").read_text(encoding="utf-8")

    root_block = _block(css, ROOT_SEL)
    dark_block = _block(css, DARK_SEL)
    compact_block = _block(css, COMPACT_SEL)

    assert "--ds-color-background-page:" in root_block
    assert "--ds-color-background-page:" in dark_block
    assert re.search(r"--ds-[a-z0-9-]+\s*:", compact_block), "compact senza variabili"

    # La densita' comoda e' il default dentro :root: nessun blocco dedicato.
    assert 'data-density="comfortable"' not in css


def test_build_css_valori_coerenti_con_resolve(repo_copy):
    bt().build(repo_copy)
    css = (repo_copy / "tokens" / "dist" / "tokens.css").read_text(encoding="utf-8")
    tokens = raw_tokens()
    light = bt().resolve(tokens, "light", "comfortable")
    dark = bt().resolve(tokens, "dark", "comfortable")

    def declared(block, name):
        m = re.search(re.escape(name) + r":\s*([^;]+);", block)
        assert m, f"{name} non dichiarata"
        return m.group(1).strip().lower()

    var = "--ds-color-background-page"
    assert declared(_block(css, ROOT_SEL), var) == light[
        "semantic.color.background.page"
    ].lower()
    assert declared(_block(css, DARK_SEL), var) == dark[
        "semantic.color.background.page"
    ].lower()


def test_build_config_toml_ha_le_sezioni_dei_temi(repo_copy):
    bt().build(repo_copy)
    text = (repo_copy / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    cfg = tomllib.loads(text)
    for mode in MODES:
        section = cfg["theme"][mode]
        for key in ("primaryColor", "backgroundColor",
                    "secondaryBackgroundColor", "textColor"):
            assert key in section, f"theme.{mode}.{key} mancante"
            assert HEX_RE.match(section[key]), f"theme.{mode}.{key}={section[key]}"


def test_build_e_deterministico(repo_copy):
    css = repo_copy / "tokens" / "dist" / "tokens.css"
    config = repo_copy / ".streamlit" / "config.toml"

    bt().build(repo_copy)
    first = (css.read_bytes(), config.read_bytes())
    bt().build(repo_copy)
    second = (css.read_bytes(), config.read_bytes())

    assert first == second
    assert len(first[0]) > 0 and len(first[1]) > 0
