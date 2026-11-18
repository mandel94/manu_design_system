"""Test di `datakit/__init__.py` per il pezzo grafici (fase rossa).

Oltre ai nomi gia' esportati (vedi `test_datakit_init.py` e
`test_datakit_table_init.py`), il pacchetto deve esportare `bar_chart` e
`line_chart` (le funzioni di `datakit/charts.py`) e includerli in `__all__`.
"""

import inspect

import pytest

NEW_NAMES = ["bar_chart", "line_chart"]
PREVIOUS_NAMES = [
    "formats", "data_state", "kpi", "source_line", "Rule", "evaluate", "signal",
    "period_selector", "PeriodSelection", "filter_bar", "Filter",
]


def datakit_module():
    import datakit

    return datakit


@pytest.mark.parametrize("name", NEW_NAMES)
def test_datakit_esporta_il_nome(name):
    assert hasattr(datakit_module(), name), f"datakit.{name} non esportato"


@pytest.mark.parametrize("name", NEW_NAMES)
def test_il_pezzo_e_una_funzione_richiamabile(name):
    piece = getattr(datakit_module(), name)
    assert not inspect.ismodule(piece)
    assert inspect.isfunction(piece)


def test_i_nomi_esportati_sono_quelli_di_datakit_charts():
    datakit = datakit_module()
    from datakit import charts

    assert datakit.bar_chart is charts.bar_chart
    assert datakit.line_chart is charts.line_chart


def test_le_funzioni_esportate_hanno_summary_solo_per_nome():
    datakit = datakit_module()
    for name in NEW_NAMES:
        parameter = inspect.signature(getattr(datakit, name)).parameters["summary"]
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY, name
        assert parameter.default is inspect.Parameter.empty, name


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


def test_i_nomi_precedenti_restano_com_erano_dopo_l_aggiunta_dei_grafici():
    """L'aggiunta del sotto-modulo `charts` non deve rompere gli altri pezzi."""
    datakit = datakit_module()
    datakit.bar_chart  # forza l'import di datakit.charts
    for name in ("data_state", "kpi", "source_line", "signal", "period_selector", "filter_bar"):
        assert not inspect.ismodule(getattr(datakit, name)), name
    assert inspect.ismodule(datakit.formats)
