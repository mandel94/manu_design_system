"""Test della configurazione del tema Streamlit (fetta 3a, fase rossa).

Descrivono il comportamento voluto di `interpolate_palette` e del file
`.streamlit/config.toml` generato da `tools/build_tokens.py`. Il modulo di
produzione viene importato dentro i test (non a livello di file) cosi' ogni
test fallisce da solo se la funzionalita' manca.
"""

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

HEX6_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

ALLOWED_MODE_KEYS = {
    "backgroundColor",
    "primaryColor",
    "secondaryBackgroundColor",
    "textColor",
    "borderColor",
    "linkColor",
    "redColor",
    "greenColor",
    "orangeColor",
    "chartCategoricalColors",
    "chartSequentialColors",
    "chartDivergingColors",
}
ORIGINAL_MODE_KEYS = {
    "backgroundColor",
    "primaryColor",
    "secondaryBackgroundColor",
    "textColor",
}
ALLOWED_SHARED_KEYS = {"baseRadius", "buttonRadius", "baseFontSize", "headingFontSizes"}

# (chiave nel TOML, token semantico) per i colori singoli aggiunti dalla fetta 3a.
SINGLE_COLORS = [
    ("borderColor", "semantic.color.border.default"),
    ("linkColor", "semantic.color.action.default"),
    ("redColor", "semantic.color.status.error"),
    ("greenColor", "semantic.color.status.success"),
    ("orangeColor", "semantic.color.status.warning"),
]


# --------------------------------------------------------------- helper


def bt():
    """Importa il modulo di produzione al momento dell'uso."""
    return importlib.import_module("tools.build_tokens")


def raw_tokens():
    with TOKENS_JSON.open(encoding="utf-8") as f:
        return json.load(f)


def flat(mode):
    return bt().resolve(raw_tokens(), mode, "comfortable")


def family(mode, name, count):
    """Valori risolti di `semantic.color.data.<name>.1..count`, in ordine."""
    f = flat(mode)
    return [f[f"semantic.color.data.{name}.{i}"] for i in range(1, count + 1)]


@pytest.fixture
def repo_copy(tmp_path):
    (tmp_path / "tokens").mkdir()
    shutil.copy(TOKENS_JSON, tmp_path / "tokens" / "tokens.json")
    return tmp_path


@pytest.fixture
def config(repo_copy):
    """Config generato dalla build, riletto con tomllib."""
    bt().build(repo_copy)
    text = (repo_copy / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    return tomllib.loads(text)


# ------------------------------------------------ interpolate_palette


def test_interpolate_con_n_uguale_alla_lunghezza_restituisce_gli_stessi_colori():
    colors = ["#112233", "#445566", "#778899", "#AABBCC"]
    assert bt().interpolate_palette(colors, 4) == colors


def test_interpolate_due_colori_con_n_2_restituisce_i_due_colori():
    assert bt().interpolate_palette(["#000000", "#FFFFFF"], 2) == [
        "#000000",
        "#FFFFFF",
    ]


def test_interpolate_esempio_noto_nero_bianco_in_tre_punti():
    # 127.5 arrotondato per eccesso a 128 = 0x80.
    assert bt().interpolate_palette(["#000000", "#FFFFFF"], 3) == [
        "#000000",
        "#808080",
        "#FFFFFF",
    ]


def test_interpolate_esempio_noto_su_tre_colori_in_cinque_punti():
    # Punti equispaziati su tutta la sequenza, non solo tra i primi due colori.
    out = bt().interpolate_palette(["#000000", "#FFFFFF", "#000000"], 5)
    assert out == ["#000000", "#808080", "#FFFFFF", "#808080", "#000000"]


def test_interpolate_per_canale_rgb_in_modo_indipendente():
    out = bt().interpolate_palette(["#FF0000", "#0000FF"], 3)
    assert out == ["#FF0000", "#800080", "#0000FF"]


def test_interpolate_da_sette_a_dieci_ha_lunghezza_esatta_ed_estremi_identici():
    colors = ["#112233", "#223344", "#334455", "#445566", "#556677",
              "#667788", "#778899"]
    out = bt().interpolate_palette(colors, 10)
    assert len(out) == 10
    assert out[0] == colors[0]
    assert out[-1] == colors[-1]


def test_interpolate_da_sette_a_dieci_e_monotona_su_scala_di_grigi():
    grays = [f"#{v:02X}{v:02X}{v:02X}" for v in (0, 20, 50, 90, 140, 200, 255)]
    out = bt().interpolate_palette(grays, 10)
    channel = [int(c[1:3], 16) for c in out]
    assert channel == sorted(channel)
    assert len(set(channel)) == 10, "interpolando 7->10 non ci sono duplicati"


def test_interpolate_restituisce_stringhe_hex_maiuscole_anche_da_minuscolo():
    out = bt().interpolate_palette(["#aabbcc", "#001122"], 5)
    assert len(out) == 5
    for color in out:
        assert HEX6_RE.match(color), color
        assert color == color.upper()
    assert out[0] == "#AABBCC"
    assert out[-1] == "#001122"


def test_interpolate_e_deterministica_e_non_modifica_l_ingresso():
    colors = ["#0072B2", "#D55E00", "#007F73"]
    snapshot = list(colors)
    first = bt().interpolate_palette(colors, 10)
    second = bt().interpolate_palette(colors, 10)
    assert first == second
    assert colors == snapshot


@pytest.mark.parametrize("n", [1, 0, -3])
def test_interpolate_con_n_minore_di_2_solleva_token_error(n):
    with pytest.raises(bt().TokenError):
        bt().interpolate_palette(["#000000", "#FFFFFF"], n)


def test_interpolate_con_lista_vuota_solleva_token_error():
    with pytest.raises(bt().TokenError):
        bt().interpolate_palette([], 5)


@pytest.mark.parametrize("bad", ["rosso", "#12345", "#GGGGGG", "", "123456"])
def test_interpolate_con_colore_non_valido_solleva_token_error(bad):
    with pytest.raises(bt().TokenError):
        bt().interpolate_palette(["#000000", bad], 5)


# ------------------------------------------ config: sezione [theme]


def test_config_e_toml_valido_con_sezione_theme(config):
    assert "theme" in config
    for mode in MODES:
        assert isinstance(config["theme"][mode], dict)


def test_config_raggio_dei_bordi_dal_token_radius_md(config):
    expected = flat("light")["primitive.radius.md"]
    assert expected == "8px"
    assert config["theme"]["baseRadius"] == expected
    assert config["theme"]["buttonRadius"] == expected


def test_config_base_font_size_e_intero_in_px_dal_token_base(config):
    size = flat("light")["primitive.font.size.base"]
    expected = int(size.removesuffix("px"))
    value = config["theme"]["baseFontSize"]
    assert isinstance(value, int) and not isinstance(value, bool)
    assert value == expected


def test_config_heading_font_sizes_da_2xl_a_xs(config):
    f = flat("light")
    expected = [f"primitive.font.size.{s}" for s in ("2xl", "xl", "lg", "base", "sm", "xs")]
    expected = [f[p] for p in expected]
    sizes = config["theme"]["headingFontSizes"]
    assert isinstance(sizes, list)
    assert len(sizes) == 6
    assert sizes == expected
    assert all(isinstance(s, str) and re.fullmatch(r"\d+px", s) for s in sizes)


# ------------------------------------- config: sezioni per modo


@pytest.mark.parametrize("mode", MODES)
def test_config_mantiene_le_quattro_chiavi_originali(config, mode):
    section = config["theme"][mode]
    f = flat(mode)
    expected = {
        "backgroundColor": f["semantic.color.background.page"],
        "primaryColor": f["semantic.color.action.default"],
        "secondaryBackgroundColor": f["semantic.color.background.surface"],
        "textColor": f["semantic.color.text.primary"],
    }
    assert ORIGINAL_MODE_KEYS <= set(section)
    for key, value in expected.items():
        assert section[key].lower() == value.lower(), f"{mode}.{key}"


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("key,path", SINGLE_COLORS)
def test_config_colori_singoli_uguali_ai_token_del_modo(config, mode, key, path):
    section = config["theme"][mode]
    assert key in section, f"theme.{mode}.{key} mancante"
    assert HEX6_RE.match(section[key]), f"{key}={section[key]}"
    assert section[key].lower() == flat(mode)[path].lower()


@pytest.mark.parametrize("mode", MODES)
def test_config_palette_categorica_ha_otto_colori_uguali_ai_token(config, mode):
    colors = config["theme"][mode]["chartCategoricalColors"]
    expected = family(mode, "categorical", 8)
    assert isinstance(colors, list)
    assert len(colors) == 8
    assert [c.lower() for c in colors] == [e.lower() for e in expected]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    "key,name",
    [("chartSequentialColors", "sequential"), ("chartDivergingColors", "diverging")],
)
def test_config_palette_continue_hanno_dieci_colori_con_estremi_dei_token(
    config, mode, key, name
):
    colors = config["theme"][mode][key]
    tokens = family(mode, name, 7)
    assert isinstance(colors, list)
    assert len(colors) == 10
    assert colors[0].lower() == tokens[0].lower()
    assert colors[-1].lower() == tokens[-1].lower()


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    "key,name",
    [("chartSequentialColors", "sequential"), ("chartDivergingColors", "diverging")],
)
def test_config_palette_continue_sono_l_interpolazione_dei_sette_token(
    config, mode, key, name
):
    expected = bt().interpolate_palette(family(mode, name, 7), 10)
    colors = config["theme"][mode][key]
    assert [c.upper() for c in colors] == [e.upper() for e in expected]


@pytest.mark.parametrize("mode", MODES)
def test_config_tutti_i_colori_sono_hex_rrggbb(config, mode):
    section = config["theme"][mode]
    colors = [section[k] for k in ORIGINAL_MODE_KEYS | {k for k, _ in SINGLE_COLORS}]
    for key in ("chartCategoricalColors", "chartSequentialColors",
                "chartDivergingColors"):
        assert isinstance(section[key], list), key
        colors += section[key]
    assert len(colors) >= 4 + 5 + 8 + 10 + 10
    for color in colors:
        assert isinstance(color, str) and HEX6_RE.match(color), color


# ------------------------------- config: solo chiavi note a Streamlit


@pytest.mark.parametrize("mode", MODES)
def test_config_nessuna_chiave_sconosciuta_nei_temi_per_modo(config, mode):
    keys = set(config["theme"][mode])
    unknown = keys - ALLOWED_MODE_KEYS
    assert not unknown, f"chiavi non ammesse in theme.{mode}: {sorted(unknown)}"
    # Il test non deve passare a vuoto: le chiavi nuove ci sono davvero.
    assert ALLOWED_MODE_KEYS <= keys


def test_config_nessuna_chiave_sconosciuta_nella_sezione_theme(config):
    keys = {k for k, v in config["theme"].items() if not isinstance(v, dict)}
    unknown = keys - ALLOWED_SHARED_KEYS
    assert not unknown, f"chiavi non ammesse in theme: {sorted(unknown)}"
    assert ALLOWED_SHARED_KEYS <= keys


def test_config_le_sottosezioni_di_theme_sono_solo_light_e_dark(config):
    tables = {k for k, v in config["theme"].items() if isinstance(v, dict)}
    assert tables == {"light", "dark"}


# ---------------------------------------------- config: determinismo


def test_config_build_e_deterministica_col_nuovo_contenuto(repo_copy):
    path = repo_copy / ".streamlit" / "config.toml"
    bt().build(repo_copy)
    first = path.read_bytes()
    bt().build(repo_copy)
    second = path.read_bytes()
    assert first == second
    assert b"chartSequentialColors" in first, "contenuto nuovo assente"
    assert b"\r\n" not in first
