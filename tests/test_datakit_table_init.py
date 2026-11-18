"""Test di `datakit/__init__.py` per il pezzo tabella (fase rossa).

Oltre ai nomi gia' esportati (vedi `test_datakit_init.py`), il pacchetto deve
esportare `data_table` (la funzione) e `Column` (la dataclass di
`datakit/table.py`), e includerli in `__all__`.
"""

import dataclasses
import inspect

import pytest

NEW_NAMES = ["data_table", "Column"]
PREVIOUS_NAMES = ["formats", "data_state", "kpi", "source_line", "Rule", "evaluate", "signal"]


def datakit_module():
    import datakit

    return datakit


@pytest.mark.parametrize("name", NEW_NAMES)
def test_datakit_esporta_il_nome(name):
    assert hasattr(datakit_module(), name), f"datakit.{name} non esportato"


def test_data_table_e_una_funzione_richiamabile():
    piece = datakit_module().data_table
    assert not inspect.ismodule(piece)
    assert callable(piece)


def test_column_e_una_dataclass():
    column = datakit_module().Column
    assert inspect.isclass(column)
    assert dataclasses.is_dataclass(column)


def test_i_nomi_esportati_sono_quelli_di_datakit_table():
    datakit = datakit_module()
    from datakit import table

    assert datakit.data_table is table.data_table
    assert datakit.Column is table.Column


def test_column_esportata_si_usa_come_dal_modulo():
    column = datakit_module().Column("titolo", "Titolo", "text")
    assert (column.name, column.label, column.kind) == ("titolo", "Titolo", "text")


@pytest.mark.parametrize("name", NEW_NAMES)
def test_all_include_i_nuovi_nomi(name):
    datakit = datakit_module()
    assert hasattr(datakit, "__all__"), "manca __all__"
    assert name in datakit.__all__


def test_all_resta_coerente_e_conserva_i_nomi_precedenti():
    datakit = datakit_module()
    assert set(PREVIOUS_NAMES + NEW_NAMES) <= set(datakit.__all__)
    missing = [name for name in datakit.__all__ if not hasattr(datakit, name)]
    assert not missing, f"in __all__ ma non definiti: {missing}"
    assert len(datakit.__all__) == len(set(datakit.__all__)), "nomi doppi in __all__"


def test_i_nomi_precedenti_restano_funzioni_e_non_sotto_moduli():
    """L'aggiunta del sotto-modulo `table` non deve rompere `signal` e `source_line`."""
    datakit = datakit_module()
    datakit.data_table  # forza l'import di datakit.table
    for name in ("data_state", "kpi", "source_line", "signal"):
        assert not inspect.ismodule(getattr(datakit, name)), name
