"""Test di distinguibilita' dei colori per la visione dei colori alterata (fase rossa).

Regola 14: mai solo il colore per distinguere gli stati. Qui si verifica almeno
che i colori dei token restino distinguibili per chi ha protanopia, deuteranopia
o tritanopia.

Metodo: matrici di Machado et al. 2009 a severita' 1.0, applicate in RGB lineare
(sRGB -> lineare con la formula standard, matrice, clamp 0..1, ritorno a sRGB);
poi distanza CIE76 (Delta E) in Lab con illuminante D65.

Soglie:
- palette categorica `semantic.color.data.categorical.1..8`: ogni coppia ha
  Delta E >= 6 sotto ciascuna simulazione e >= 14 con visione normale;
- stati: `status.error` contro `status.success` hanno Delta E >= 8 sotto
  ciascuna simulazione (`warning` e' escluso: lo stato porta sempre icona e testo).

Nessun colore e' scritto qui: vengono da `tools.build_tokens.resolve`.
"""

import importlib
import itertools
import math

import pytest

MODES = ["light", "dark"]

# Matrici di Machado et al. 2009, severita' 1.0 (righe).
MACHADO = {
    "protanopia": [
        [0.152286, 1.052583, -0.204868],
        [0.114503, 0.786281, 0.099216],
        [-0.003882, -0.048116, 1.051998],
    ],
    "deuteranopia": [
        [0.367322, 0.860646, -0.227968],
        [0.280085, 0.672501, 0.047413],
        [-0.011820, 0.042940, 0.968881],
    ],
    "tritanopia": [
        [1.255528, -0.076749, -0.178779],
        [-0.078411, 0.930809, 0.147602],
        [0.004733, 0.691367, 0.303900],
    ],
}
DEFICIENCIES = list(MACHADO)

MIN_DE_CATEGORICAL_SIM = 6.0
MIN_DE_CATEGORICAL_NORMAL = 14.0
MIN_DE_STATUS_SIM = 8.0

CATEGORICAL = [f"semantic.color.data.categorical.{i}" for i in range(1, 9)]
STATUS_ERROR = "semantic.color.status.error"
STATUS_SUCCESS = "semantic.color.status.success"

# Bianco di riferimento D65 e matrice sRGB lineare -> XYZ (D65).
WHITE_D65 = (0.95047, 1.0, 1.08883)
SRGB_TO_XYZ = (
    (0.4124564, 0.3575761, 0.1804375),
    (0.2126729, 0.7151522, 0.0721750),
    (0.0193339, 0.1191920, 0.9503041),
)


# --------------------------------------------------------------- helper


def bt():
    """Importa il modulo di produzione al momento dell'uso."""
    return importlib.import_module("tools.build_tokens")


def flat(mode):
    tokens = bt().load_tokens()
    return bt().resolve(tokens, mode, "comfortable")


def hex_to_unit_rgb(color):
    """`#RRGGBB` (o `#RGB`) -> tripla sRGB con canali in 0..1."""
    h = color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    assert len(h) == 6, f"colore non esadecimale: {color!r}"
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def simulate(rgb, deficiency):
    """Applica la matrice in RGB lineare, clamp 0..1, ritorno a sRGB."""
    lin = [srgb_to_linear(c) for c in rgb]
    matrix = MACHADO[deficiency]
    out = [
        min(1.0, max(0.0, sum(matrix[i][j] * lin[j] for j in range(3))))
        for i in range(3)
    ]
    return tuple(linear_to_srgb(c) for c in out)


def to_lab(rgb):
    lin = [srgb_to_linear(c) for c in rgb]
    xyz = [sum(SRGB_TO_XYZ[i][j] * lin[j] for j in range(3)) for i in range(3)]

    def f(t):
        eps = (6 / 29) ** 3
        return t ** (1 / 3) if t > eps else t / (3 * (6 / 29) ** 2) + 4 / 29

    fx, fy, fz = (f(xyz[i] / WHITE_D65[i]) for i in range(3))
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e(rgb_a, rgb_b):
    """Distanza CIE76 tra due colori sRGB (canali 0..1)."""
    return math.dist(to_lab(rgb_a), to_lab(rgb_b))


def delta_e_hex(a, b, deficiency=None):
    rgb_a, rgb_b = hex_to_unit_rgb(a), hex_to_unit_rgb(b)
    if deficiency is not None:
        rgb_a, rgb_b = simulate(rgb_a, deficiency), simulate(rgb_b, deficiency)
    return delta_e(rgb_a, rgb_b)


def categorical(mode):
    colors = flat(mode)
    return [(path.rsplit(".", 1)[1], colors[path]) for path in CATEGORICAL]


def weak_pairs(mode, minimum, deficiency=None):
    """Coppie della palette categorica sotto la soglia, con il loro Delta E."""
    found = []
    for (i, a), (j, b) in itertools.combinations(categorical(mode), 2):
        de = delta_e_hex(a, b, deficiency)
        if de < minimum:
            found.append(f"{i} ({a}) contro {j} ({b}): Delta E {de:.1f}")
    return found


# ------------------ verifica del simulatore (se sbaglia lui, i test sono falsi)


def test_simulatore_bianco_e_nero_in_lab():
    assert to_lab((1.0, 1.0, 1.0)) == pytest.approx((100.0, 0.0, 0.0), abs=0.01)
    assert to_lab((0.0, 0.0, 0.0)) == pytest.approx((0.0, 0.0, 0.0), abs=0.01)
    assert delta_e((0.0, 0.0, 0.0), (1.0, 1.0, 1.0)) == pytest.approx(100.0, abs=0.01)


@pytest.mark.parametrize("deficiency", DEFICIENCIES)
def test_simulatore_lascia_invariati_i_grigi(deficiency):
    for level in (0.0, 0.25, 0.5, 1.0):
        sim = simulate((level, level, level), deficiency)
        assert sim == pytest.approx((level, level, level), abs=1e-3)


@pytest.mark.parametrize("deficiency", DEFICIENCIES)
def test_simulatore_cambia_almeno_un_primario_saturo(deficiency):
    shifts = [
        delta_e(rgb, simulate(rgb, deficiency))
        for rgb in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    ]
    assert max(shifts) > 5.0, shifts


# -------------------------------------------------- palette categorica


@pytest.mark.parametrize("mode", MODES)
def test_palette_categorica_ha_otto_colori_esadecimali(mode):
    colors = categorical(mode)
    assert [n for n, _ in colors] == [str(i) for i in range(1, 9)]
    for _, color in colors:
        hex_to_unit_rgb(color)


@pytest.mark.parametrize("mode", MODES)
def test_palette_categorica_distinguibile_a_visione_normale(mode):
    weak = weak_pairs(mode, MIN_DE_CATEGORICAL_NORMAL)
    assert not weak, f"coppie con Delta E < {MIN_DE_CATEGORICAL_NORMAL} ({mode}): {weak}"


@pytest.mark.parametrize("deficiency", DEFICIENCIES)
@pytest.mark.parametrize("mode", MODES)
def test_palette_categorica_distinguibile_con_carenza_dei_colori(mode, deficiency):
    weak = weak_pairs(mode, MIN_DE_CATEGORICAL_SIM, deficiency)
    assert not weak, (
        f"coppie con Delta E < {MIN_DE_CATEGORICAL_SIM} in {deficiency} ({mode}): {weak}"
    )


# ------------------------------------------------------------ stati


@pytest.mark.parametrize("deficiency", DEFICIENCIES)
@pytest.mark.parametrize("mode", MODES)
def test_errore_e_successo_distinguibili_con_carenza_dei_colori(mode, deficiency):
    colors = flat(mode)
    error, success = colors[STATUS_ERROR], colors[STATUS_SUCCESS]
    de = delta_e_hex(error, success, deficiency)
    assert de >= MIN_DE_STATUS_SIM, (
        f"errore {error} contro successo {success} in {deficiency} ({mode}): "
        f"Delta E {de:.1f} < {MIN_DE_STATUS_SIM}"
    )
