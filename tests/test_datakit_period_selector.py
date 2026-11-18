"""Test di `datakit/period_selector.py` (fase rossa).

`period_selector(key, *, today=None, presets=PRESETS, default="last_7_days",
compare_options=("none", "previous", "last_year"), default_compare="previous",
labels=None)` mostra, dentro `st.container(key=f"ds-period-{key}")`, un
`core.select` per il preset (`<key>__preset`, etichetta "Periodo", opzioni =
i preset dati + "custom") e, se le opzioni di confronto sono piu' di una, un
`core.select` per il confronto (`<key>__compare`, etichetta "Confronto").
Con "custom" compare un `st.date_input` a intervallo (`<key>__range`).
Restituisce una `PeriodSelection` (dataclass immutabile).

Si usa `AppTest.from_string`: la selezione si legge con una riga
`st.text("RESULT=inizio|fine|preset|confronto|inizio_conf|fine_conf")` scritta
dalla funzione `show` dello script (le date in formato ISO, `None` come testo).
I moduli del progetto si importano dentro gli script e dentro i test (non a
livello di file) cosi' ogni test fallisce da solo se la funzionalita' manca.

Nota su AppTest: `selectbox.value` e `selectbox.select(...)` lavorano con il
valore grezzo (es. "last_28_days"); `selectbox.options` contiene i testi
mostrati (dopo `format_func`).
"""

import dataclasses
import re
import textwrap
from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

PRESET_NAMES = ["last_7_days", "last_28_days", "last_week", "this_month", "last_month"]
PRESET_TEXTS = [
    "Ultimi 7 giorni",
    "Ultime 4 settimane",
    "Settimana scorsa",
    "Questo mese",
    "Mese scorso",
]
CUSTOM_TEXT = "Periodo personalizzato"
COMPARE_NAMES = ["none", "previous", "last_year"]
COMPARE_TEXTS = ["Nessun confronto", "Periodo precedente", "Stesso periodo dell'anno scorso"]
APOSTROPHE_RE = re.compile(r"[A-Za-zàèéìòù]'(?=\s|$|[.,;:!?])")

PREAMBLE = """
import streamlit as st
from datetime import date
from datakit.period_selector import period_selector

TODAY = date(2026, 11, 18)


def show(sel):
    fields = (sel.start, sel.end, sel.preset, sel.compare, sel.compare_start, sel.compare_end)
    st.text("RESULT=" + "|".join(str(v) for v in fields))
"""


# --------------------------------------------------------------- helper


def run(body):
    """Esegue uno script di prova con gli import di rito e lo restituisce."""
    script = textwrap.dedent(PREAMBLE) + textwrap.dedent(body)
    return AppTest.from_string(script, default_timeout=15).run()


def fields(at):
    """Campi scritti da `show`: inizio, fine, preset, confronto, inizio_conf, fine_conf."""
    vals = [t.value for t in at.text if t.value.startswith("RESULT=")]
    assert len(vals) == 1, f"attesa una riga RESULT=, trovate {vals}"
    return vals[0][len("RESULT="):].split("|")


def standard(extra=""):
    """Selettore di prova con oggi fisso al 18/11/2026."""
    at = run(f'show(period_selector("p", today=TODAY{extra}))')
    assert not at.exception, at.exception
    return at


def has_key(at, key):
    try:
        at.get_by_key(key)
    except KeyError:
        return False
    return True


def walk(node):
    """Tutti i discendenti di un nodo dell'albero di AppTest."""
    for child in getattr(node, "children", {}).values():
        yield child
        yield from walk(child)


def keys_in(node):
    return {getattr(n, "key", None) for n in walk(node)} - {None}


def module():
    # import_module: se datakit esporta la funzione `period_selector`, il nome
    # `datakit.period_selector` non designerebbe piu' il modulo.
    import importlib

    return importlib.import_module("datakit.period_selector")


def sel_class():
    return module().PeriodSelection


def sample(**changes):
    values = dict(
        start=date(2026, 11, 10),
        end=date(2026, 11, 16),
        preset="last_week",
        compare="previous",
        compare_start=date(2026, 11, 3),
        compare_end=date(2026, 11, 9),
    )
    values.update(changes)
    return sel_class()(**values)


# ------------------------------------------------ 1. costanti dei testi


def test_default_labels_ha_i_testi_attesi():
    labels = module().DEFAULT_LABELS
    assert labels == {
        "last_7_days": "Ultimi 7 giorni",
        "last_28_days": "Ultime 4 settimane",
        "last_week": "Settimana scorsa",
        "this_month": "Questo mese",
        "last_month": "Mese scorso",
        "custom": "Periodo personalizzato",
    }


def test_compare_labels_ha_i_testi_attesi():
    assert module().COMPARE_LABELS == {
        "none": "Nessun confronto",
        "previous": "Periodo precedente",
        "last_year": "Stesso periodo dell'anno scorso",
    }


def test_etichette_dei_due_campi():
    ps = module()
    assert ps.PERIOD_LABEL == "Periodo"
    assert ps.COMPARE_LABEL == "Confronto"


def test_i_testi_non_hanno_apostrofi_al_posto_degli_accenti():
    ps = module()
    texts = [*ps.DEFAULT_LABELS.values(), *ps.COMPARE_LABELS.values(), ps.PERIOD_LABEL, ps.COMPARE_LABEL]
    for text in texts:
        assert not APOSTROPHE_RE.search(text), text


# ---------------------------------------------------- 2. PeriodSelection


def test_period_selection_e_una_dataclass_con_i_campi_attesi():
    cls = sel_class()
    assert dataclasses.is_dataclass(cls)
    assert [f.name for f in dataclasses.fields(cls)] == [
        "start", "end", "preset", "compare", "compare_start", "compare_end",
    ]


def test_period_selection_e_immutabile():
    selection = sample()
    with pytest.raises(dataclasses.FrozenInstanceError):
        selection.start = date(2026, 1, 1)


def test_label_usa_formats_period_in_italiano_di_default():
    from datakit import formats

    selection = sample()
    assert selection.label() == formats.period(selection.start, selection.end, "it")
    assert selection.label() == "10-16 nov 2026"


def test_label_accetta_la_lingua():
    assert sample().label("en") == "10-16 Nov 2026"
    assert sample().label(locale="en") == "10-16 Nov 2026"


def test_compare_label_usa_formats_period_sul_confronto():
    selection = sample()
    assert selection.compare_label() == "3-9 nov 2026"
    assert selection.compare_label("en") == "3-9 Nov 2026"


def test_compare_label_senza_confronto_e_none():
    selection = sample(compare="none", compare_start=None, compare_end=None)
    assert selection.compare_label() is None
    assert selection.compare_label("en") is None


# ------------------------------------------------------ 3. valori di default


def test_default_seleziona_gli_ultimi_7_giorni_con_confronto_sul_periodo_precedente():
    at = standard()
    assert fields(at) == [
        "2026-11-12", "2026-11-18", "last_7_days", "previous", "2026-11-05", "2026-11-11",
    ]


def test_default_il_select_del_periodo_mostra_ultimi_7_giorni():
    at = standard()
    box = at.selectbox(key="p__preset")
    assert box.value == "last_7_days"
    assert box.options[box.index] == "Ultimi 7 giorni"


def test_default_il_select_del_confronto_mostra_periodo_precedente():
    at = standard()
    box = at.selectbox(key="p__compare")
    assert box.value == "previous"
    assert box.options[box.index] == "Periodo precedente"


def test_il_select_del_periodo_ha_etichetta_e_opzioni_attese():
    at = standard()
    box = at.selectbox(key="p__preset")
    assert box.label == "Periodo"
    assert box.options == [*PRESET_TEXTS, CUSTOM_TEXT]


def test_il_select_del_confronto_ha_etichetta_e_opzioni_attese():
    at = standard()
    box = at.selectbox(key="p__compare")
    assert box.label == "Confronto"
    assert box.options == COMPARE_TEXTS


def test_la_selezione_restituita_ha_il_tipo_atteso_e_le_etichette():
    at = run("""
        sel = period_selector("p", today=TODAY)
        st.text("RESULT=" + type(sel).__name__ + "|" + sel.label() + "|" + str(sel.compare_label()))
    """)
    assert not at.exception, at.exception
    assert fields(at) == ["PeriodSelection", "12-18 nov 2026", "5-11 nov 2026"]


def test_senza_today_usa_la_data_di_oggi():
    at = run('show(period_selector("p"))')
    assert not at.exception, at.exception
    values = fields(at)
    assert values[1] == date.today().isoformat()
    assert values[2] == "last_7_days"


def test_default_diverso_dal_predefinito():
    at = standard(', default="this_month"')
    values = fields(at)
    assert values[:3] == ["2026-11-01", "2026-11-18", "this_month"]
    assert at.selectbox(key="p__preset").value == "this_month"


def test_default_compare_diverso_dal_predefinito():
    at = standard(', default_compare="last_year"')
    values = fields(at)
    assert values[3:] == ["last_year", "2025-11-12", "2025-11-18"]
    assert at.selectbox(key="p__compare").value == "last_year"


def test_default_compare_none_non_da_confronto():
    at = standard(', default_compare="none"')
    values = fields(at)
    assert values[3] in ("none", "None")
    assert values[4:] == ["None", "None"]


# ---------------------------------------------------------- 4. cambio preset


@pytest.mark.parametrize(
    "preset, first, last, prev_first, prev_last",
    [
        ("last_28_days", "2026-10-22", "2026-11-18", "2026-09-24", "2026-10-21"),
        ("last_week", "2026-11-09", "2026-11-15", "2026-11-02", "2026-11-08"),
        ("this_month", "2026-11-01", "2026-11-18", "2026-10-14", "2026-10-31"),
        ("last_month", "2026-10-01", "2026-10-31", "2026-08-31", "2026-09-30"),
    ],
)
def test_cambiando_preset_cambiano_periodo_e_confronto(preset, first, last, prev_first, prev_last):
    at = standard()
    at.selectbox(key="p__preset").select(preset).run()
    assert not at.exception, at.exception
    assert fields(at) == [first, last, preset, "previous", prev_first, prev_last]


def test_il_select_mostra_il_testo_del_preset_scelto():
    at = standard()
    at.selectbox(key="p__preset").select("last_week").run()
    box = at.selectbox(key="p__preset")
    assert box.options[box.index] == "Settimana scorsa"


def test_il_preset_scelto_resta_dopo_un_nuovo_run():
    at = standard()
    at.selectbox(key="p__preset").select("last_month").run()
    at.run()
    assert fields(at)[2] == "last_month"


# --------------------------------------------------------- 5. cambio confronto


def test_confronto_sullo_stesso_periodo_dell_anno_scorso():
    at = standard()
    at.selectbox(key="p__compare").select("last_year").run()
    assert not at.exception, at.exception
    assert fields(at) == [
        "2026-11-12", "2026-11-18", "last_7_days", "last_year", "2025-11-12", "2025-11-18",
    ]


def test_senza_confronto_le_date_di_confronto_sono_none():
    at = standard()
    at.selectbox(key="p__compare").select("none").run()
    assert not at.exception, at.exception
    values = fields(at)
    assert values[:3] == ["2026-11-12", "2026-11-18", "last_7_days"]
    assert values[3] in ("none", "None")
    assert values[4:] == ["None", "None"]


def test_senza_confronto_compare_label_e_none():
    at = run("""
        sel = period_selector("p", today=TODAY, default_compare="none")
        st.text("RESULT=" + str(sel.compare_label()))
    """)
    assert not at.exception, at.exception
    assert fields(at) == ["None"]


def test_cambiare_preset_mantiene_il_confronto_scelto():
    at = standard()
    at.selectbox(key="p__compare").select("last_year").run()
    at.selectbox(key="p__preset").select("this_month").run()
    assert fields(at) == [
        "2026-11-01", "2026-11-18", "this_month", "last_year", "2025-11-01", "2025-11-18",
    ]


# ------------------------------------------------------------- 6. opzioni


def test_presets_ristretti_il_select_ha_solo_quelli_piu_custom():
    at = standard(', presets=("last_7_days", "this_month")')
    box = at.selectbox(key="p__preset")
    assert box.options == ["Ultimi 7 giorni", "Questo mese", CUSTOM_TEXT]


def test_presets_ristretti_non_cambiano_il_risultato_del_preset_scelto():
    at = standard(', presets=("last_7_days", "this_month")')
    at.selectbox(key="p__preset").select("this_month").run()
    assert fields(at)[:3] == ["2026-11-01", "2026-11-18", "this_month"]


def test_compare_options_ristrette_il_select_ha_solo_quelle():
    at = standard(', compare_options=("none", "previous")')
    box = at.selectbox(key="p__compare")
    assert box.options == ["Nessun confronto", "Periodo precedente"]


def test_con_una_sola_opzione_di_confronto_non_c_e_il_select_del_confronto():
    at = standard(', compare_options=("previous",)')
    assert not has_key(at, "p__compare")
    assert [s.key for s in at.selectbox] == ["p__preset"]


def test_con_una_sola_opzione_di_confronto_il_confronto_si_calcola_lo_stesso():
    at = standard(', compare_options=("previous",)')
    assert fields(at) == [
        "2026-11-12", "2026-11-18", "last_7_days", "previous", "2026-11-05", "2026-11-11",
    ]


def test_con_una_sola_opzione_diversa_da_previous_usa_quella():
    at = standard(', compare_options=("last_year",), default_compare="last_year"')
    assert not has_key(at, "p__compare")
    assert fields(at)[3:] == ["last_year", "2025-11-12", "2025-11-18"]


# --------------------------------------------------------------- 7. errori


def error_message(body):
    at = run(f"""
        try:
            {body}
        except ValueError as e:
            st.text("RESULT=" + str(e))
    """)
    assert not at.exception, at.exception
    vals = [t.value for t in at.text if t.value.startswith("RESULT=")]
    assert len(vals) == 1, "attesa una ValueError"
    return vals[0][len("RESULT="):]


def test_default_che_non_e_nei_presets_solleva_value_error():
    message = error_message('period_selector("p", today=TODAY, presets=("this_month",))')
    assert "last_7_days" in message


def test_default_sconosciuto_solleva_value_error():
    error_message('period_selector("p", today=TODAY, default="quest_anno")')


def test_default_compare_che_non_e_nelle_opzioni_solleva_value_error():
    message = error_message(
        'period_selector("p", today=TODAY, compare_options=("none", "last_year"))'
    )
    assert "previous" in message


def test_default_compare_sconosciuto_solleva_value_error():
    error_message('period_selector("p", today=TODAY, default_compare="boh")')


# --------------------------------------------------- 8. etichette personalizzate


def test_labels_sovrascrive_per_voce_e_lascia_le_altre():
    at = standard(
        ', labels={"last_7_days": "Settimana mobile", "custom": "Scegli tu", '
        '"previous": "Prima", "none": "Niente"}'
    )
    assert at.selectbox(key="p__preset").options == [
        "Settimana mobile", *PRESET_TEXTS[1:], "Scegli tu",
    ]
    assert at.selectbox(key="p__compare").options == ["Niente", "Prima", COMPARE_TEXTS[2]]


def test_labels_non_modifica_le_costanti_del_modulo():
    at = run("""
        import importlib
        ps = importlib.import_module("datakit.period_selector")
        before = (dict(ps.DEFAULT_LABELS), dict(ps.COMPARE_LABELS))
        period_selector("p", today=TODAY, labels={"last_7_days": "Altro", "previous": "Altro"})
        after = (ps.DEFAULT_LABELS, ps.COMPARE_LABELS)
        st.text("RESULT=" + str(before == after))
    """)
    assert not at.exception, at.exception
    assert fields(at) == ["True"]


def test_senza_labels_i_testi_sono_quelli_di_default():
    at = standard()
    assert at.selectbox(key="p__preset").options == [*PRESET_TEXTS, CUSTOM_TEXT]


# ------------------------------------------------------- 9. chiavi e struttura


def test_il_contenitore_ha_la_chiave_ds_period_key():
    at = standard()
    assert has_key(at, "ds-period-p")


def test_i_widget_stanno_dentro_il_contenitore():
    at = standard()
    inner = keys_in(at.get_by_key("ds-period-p"))
    assert {"p__preset", "p__compare"} <= inner, inner


def test_i_select_sono_pezzi_del_core_con_il_loro_contenitore():
    at = standard()
    assert has_key(at, "ds-field-p__preset")
    assert has_key(at, "ds-field-p__compare")


def test_di_default_non_c_e_il_selettore_di_date():
    at = standard()
    assert len(at.date_input) == 0
    assert not has_key(at, "p__range")


def test_due_selettori_con_chiavi_diverse_convivono():
    at = run("""
        a = period_selector("a", today=TODAY)
        b = period_selector("b", today=TODAY, default="this_month")
        st.text("RESULT=" + a.preset + "|" + b.preset)
    """)
    assert not at.exception, at.exception
    assert fields(at) == ["last_7_days", "this_month"]
    for key in ("ds-period-a", "ds-period-b", "a__preset", "b__preset"):
        assert has_key(at, key), key


def test_cambiare_un_selettore_non_tocca_l_altro():
    at = run("""
        a = period_selector("a", today=TODAY)
        b = period_selector("b", today=TODAY)
        st.text("RESULT=" + a.preset + "|" + b.preset)
    """)
    at.selectbox(key="b__preset").select("last_month").run()
    assert fields(at) == ["last_7_days", "last_month"]


# ------------------------------------------------------ 10. periodo personalizzato


def custom():
    """Selettore con oggi fisso, dopo aver scelto 'custom'."""
    at = standard()
    at.selectbox(key="p__preset").select("custom").run()
    assert not at.exception, at.exception
    return at


def test_scegliendo_custom_compare_il_selettore_di_date():
    at = custom()
    assert len(at.date_input) == 1
    assert at.date_input(key="p__range") is not None
    assert "p__range" in keys_in(at.get_by_key("ds-period-p"))


def test_custom_parte_dall_intervallo_del_preset_di_prima():
    at = custom()
    assert tuple(at.date_input(key="p__range").value) == (date(2026, 11, 12), date(2026, 11, 18))


def test_custom_parte_dall_intervallo_dell_ultimo_preset_valido():
    at = standard()
    at.selectbox(key="p__preset").select("last_28_days").run()
    at.selectbox(key="p__preset").select("custom").run()
    assert not at.exception, at.exception
    assert tuple(at.date_input(key="p__range").value) == (date(2026, 10, 22), date(2026, 11, 18))


def test_custom_senza_modifiche_restituisce_l_intervallo_di_partenza():
    at = custom()
    assert fields(at) == [
        "2026-11-12", "2026-11-18", "custom", "previous", "2026-11-05", "2026-11-11",
    ]


def test_custom_restituisce_le_date_scelte_con_il_confronto():
    at = custom()
    at.date_input(key="p__range").set_value((date(2026, 11, 3), date(2026, 11, 9))).run()
    assert not at.exception, at.exception
    assert fields(at) == [
        "2026-11-03", "2026-11-09", "custom", "previous", "2026-10-27", "2026-11-02",
    ]


def test_custom_con_confronto_sull_anno_scorso():
    at = custom()
    at.selectbox(key="p__compare").select("last_year").run()
    at.date_input(key="p__range").set_value((date(2026, 11, 3), date(2026, 11, 9))).run()
    assert fields(at) == [
        "2026-11-03", "2026-11-09", "custom", "last_year", "2025-11-03", "2025-11-09",
    ]


def test_custom_con_una_sola_data_inizio_e_fine_coincidono():
    at = custom()
    at.date_input(key="p__range").set_value((date(2026, 11, 10),)).run()
    assert not at.exception, at.exception
    assert fields(at) == [
        "2026-11-10", "2026-11-10", "custom", "previous", "2026-11-09", "2026-11-09",
    ]


def test_tornando_a_un_preset_il_selettore_di_date_sparisce():
    at = custom()
    at.selectbox(key="p__preset").select("last_week").run()
    assert not at.exception, at.exception
    assert len(at.date_input) == 0
    assert fields(at)[:3] == ["2026-11-09", "2026-11-15", "last_week"]


def test_custom_funziona_anche_se_i_presets_sono_ristretti():
    at = standard(', presets=("this_month",), default="this_month"')
    at.selectbox(key="p__preset").select("custom").run()
    assert not at.exception, at.exception
    assert tuple(at.date_input(key="p__range").value) == (date(2026, 11, 1), date(2026, 11, 18))
