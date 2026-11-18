"""Test di `datakit/__init__.py` (fase rossa): cosa esporta il pacchetto.

Deve esportare `formats` (il modulo), `data_state`, `kpi`, `source_line`,
`Rule`, `evaluate` e `signal`, con `__all__` coerente. Attenzione: i nomi
`source_line` e `signal` sono sia sotto-moduli sia funzioni; da `datakit`
devono essere le funzioni.
"""

import inspect

import pytest

PIECES = ["data_state", "kpi", "source_line", "evaluate", "signal"]
EXPORTED = ["formats", "data_state", "kpi", "source_line", "Rule", "evaluate", "signal"]


def datakit_module():
    import datakit

    return datakit


@pytest.mark.parametrize("name", EXPORTED)
def test_datakit_esporta_il_nome(name):
    assert hasattr(datakit_module(), name), f"datakit.{name} non esportato"


def test_formats_e_il_modulo_dei_formattatori():
    datakit = datakit_module()
    assert inspect.ismodule(datakit.formats)
    assert datakit.formats.number(1234.56, 2) == "1.234,56"
    assert datakit.formats.number(1234.56, 2, locale="en") == "1,234.56"


@pytest.mark.parametrize("name", PIECES)
def test_i_pezzi_esportati_sono_funzioni_e_non_sotto_moduli(name):
    piece = getattr(datakit_module(), name)
    assert not inspect.ismodule(piece), f"datakit.{name} e' il sotto-modulo, non la funzione"
    assert callable(piece)


def test_rule_esportata_e_una_classe():
    assert inspect.isclass(datakit_module().Rule)


def test_all_e_coerente_con_i_nomi_esportati():
    datakit = datakit_module()
    assert hasattr(datakit, "__all__"), "manca __all__"
    assert set(EXPORTED) <= set(datakit.__all__)
    missing = [name for name in datakit.__all__ if not hasattr(datakit, name)]
    assert not missing, f"in __all__ ma non definiti: {missing}"
    assert len(datakit.__all__) == len(set(datakit.__all__)), "nomi doppi in __all__"
