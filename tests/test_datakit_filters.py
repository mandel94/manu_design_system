"""Test di `datakit/filters.py` (fase rossa): `Filter` e `filter_bar`.

`Filter(name, label, kind="select", options=(), default=None, placeholder=None,
help=None)` e' una dataclass immutabile; `kind` e' "select", "multiselect",
"search" o "toggle". `filter_bar(key, filters, *, all_label="Tutte",
reset_label="Azzera i filtri")` mostra, dentro
`st.container(key=f"ds-filters-{key}")`, una riga con una colonna per filtro;
sotto, solo se almeno un filtro e' diverso dal suo default, la caption di
conteggio ("1 filtro attivo" / "N filtri attivi") e il pulsante terziario
`<key>__reset`. Restituisce un dict `{name: valore}` nell'ordine dei filtri.

Widget e valori:
- select: `core.select` con [all_label] + options; None se e' all_label;
- multiselect: `st.multiselect`; lista (vuota = tutti);
- search: `core.text_field`; stringa ("" se vuoto);
- toggle: `core.checkbox`; bool.
Chiavi dei widget: `<key>__<name>`.

Si usa `AppTest.from_string`: il dict restituito si legge con
`st.text("RESULT=<repr>")`. I moduli del progetto si importano dentro gli
script e dentro i test (non a livello di file) cosi' ogni test fallisce da
solo se la funzionalita' manca.
"""

import ast
import dataclasses
import re
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

PREAMBLE = """
import streamlit as st
from datakit.filters import Filter, filter_bar


def show(values):
    st.text("RESULT=" + repr(values))


FILTERS = [
    Filter("q", "Cerca", kind="search", placeholder="Nome o codice"),
    Filter("cat", "Categoria", options=("Scarpe", "Borse", "Cappelli"), help="Scegli una categoria"),
    Filter("tags", "Etichette", kind="multiselect", options=("nuovo", "saldo", "limitato")),
    Filter("only", "Solo disponibili", kind="toggle"),
]
"""
NAMES = ["q", "cat", "tags", "only"]
DEFAULTS = {"q": "", "cat": None, "tags": [], "only": False}
ACTIVE_RE = re.compile(r"\d+ filtr[io] attiv[io]")


# --------------------------------------------------------------- helper


def run(body):
    """Esegue uno script di prova con gli import di rito e lo restituisce."""
    script = textwrap.dedent(PREAMBLE) + textwrap.dedent(body)
    return AppTest.from_string(script, default_timeout=15).run()


def result(at):
    """Dict scritto dallo script con `st.text("RESULT=...")`."""
    vals = [t.value for t in at.text if t.value.startswith("RESULT=")]
    assert len(vals) == 1, f"attesa una riga RESULT=, trovate {vals}"
    return ast.literal_eval(vals[0][len("RESULT="):])


def bar(extra="", filters="FILTERS"):
    """Barra con i quattro filtri di prova (chiave 'f') e valori mostrati."""
    # Lo script si costruisce senza rientri comuni: `filters` puo' essere
    # un'espressione su piu' righe e `textwrap.dedent` non deve confondersi.
    at = run(f'values = filter_bar("f", {filters}{extra})\nshow(values)\n')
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


def captions(at):
    return [c.value for c in at.caption]


def active_captions(at):
    return [c for c in captions(at) if ACTIVE_RE.search(c)]


def filters_module():
    import importlib

    return importlib.import_module("datakit.filters")


def make(*args, **kwargs):
    return filters_module().Filter(*args, **kwargs)


# --------------------------------------------------------- 1. costanti


def test_costanti_dei_testi():
    module = filters_module()
    assert module.ALL_LABEL == "Tutte"
    assert module.RESET_LABEL == "Azzera i filtri"


# ----------------------------------------------------------- 2. Filter


def test_filter_e_una_dataclass_con_i_campi_attesi():
    cls = filters_module().Filter
    assert dataclasses.is_dataclass(cls)
    assert [f.name for f in dataclasses.fields(cls)] == [
        "name", "label", "kind", "options", "default", "placeholder", "help",
    ]


def test_filter_ha_i_valori_di_default_attesi():
    f = make("q", "Cerca", kind="search")
    assert f.kind == "search"
    assert f.options == ()
    assert f.default is None
    assert f.placeholder is None
    assert f.help is None


def test_filter_kind_predefinito_e_select():
    assert make("cat", "Categoria", options=("A", "B")).kind == "select"


def test_filter_e_immutabile():
    f = make("cat", "Categoria", options=("A", "B"))
    with pytest.raises(dataclasses.FrozenInstanceError):
        f.label = "Altro"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"kind": "select", "options": ("A", "B")},
        {"kind": "multiselect", "options": ("A", "B")},
        {"kind": "search"},
        {"kind": "toggle"},
    ],
)
def test_filter_accetta_i_quattro_tipi(kwargs):
    assert make("x", "Etichetta", **kwargs).kind == kwargs["kind"]


def test_filter_con_tipo_sconosciuto_solleva_value_error():
    with pytest.raises(ValueError):
        make("x", "Etichetta", kind="slider", options=("A", "B"))


def test_filter_con_nome_vuoto_solleva_value_error():
    with pytest.raises(ValueError):
        make("", "Etichetta", kind="search")


@pytest.mark.parametrize("kind", ["select", "multiselect"])
def test_filter_select_e_multiselect_senza_opzioni_solleva_value_error(kind):
    with pytest.raises(ValueError):
        make("x", "Etichetta", kind=kind)
    with pytest.raises(ValueError):
        make("x", "Etichetta", kind=kind, options=())


def test_filter_di_default_senza_opzioni_e_un_select_quindi_non_valido():
    with pytest.raises(ValueError):
        make("x", "Etichetta")


# ---------------------------------------- 3. struttura, chiavi e widget


def test_il_contenitore_ha_la_chiave_ds_filters_key():
    at = bar()
    assert has_key(at, "ds-filters-f")


def test_i_widget_hanno_chiavi_key_name_e_stanno_nel_contenitore():
    at = bar()
    inner = keys_in(at.get_by_key("ds-filters-f"))
    assert {"f__q", "f__cat", "f__tags", "f__only"} <= inner, inner
    assert len(at.text_input) == 1
    assert len(at.selectbox) == 1
    assert len(at.multiselect) == 1
    assert len(at.checkbox) == 1


def test_c_e_una_colonna_per_filtro_e_ognuna_ha_il_suo_widget():
    at = bar()
    assert len(at.columns) == len(NAMES)
    per_column = [
        [k for k in keys_in(col) if k.startswith("f__")] for col in at.columns
    ]
    assert per_column == [[f"f__{n}"] for n in NAMES], per_column


def test_i_campi_di_testo_e_selezione_sono_pezzi_del_core():
    at = bar()
    assert has_key(at, "ds-field-f__q")
    assert has_key(at, "ds-field-f__cat")
    assert has_key(at, "ds-field-f__only")


def test_le_etichette_sono_quelle_dei_filtri():
    at = bar()
    assert at.text_input(key="f__q").label == "Cerca"
    assert at.selectbox(key="f__cat").label == "Categoria"
    assert at.multiselect(key="f__tags").label == "Etichette"
    assert at.checkbox(key="f__only").label == "Solo disponibili"


def test_il_placeholder_della_ricerca_viene_dal_filtro():
    at = bar()
    assert at.text_input(key="f__q").placeholder == "Nome o codice"


def test_l_aiuto_del_filtro_arriva_al_widget():
    at = bar()
    assert at.selectbox(key="f__cat").help == "Scegli una categoria"


def test_il_select_ha_tutte_come_prima_opzione():
    at = bar()
    assert at.selectbox(key="f__cat").options == ["Tutte", "Scarpe", "Borse", "Cappelli"]


def test_il_multiselect_ha_solo_le_opzioni_del_filtro():
    at = bar()
    assert at.multiselect(key="f__tags").options == ["nuovo", "saldo", "limitato"]


# ------------------------------------------------- 4. valori di default


def test_senza_modifiche_restituisce_i_valori_di_riposo():
    at = bar()
    assert result(at) == DEFAULTS


def test_il_dict_ha_le_chiavi_nell_ordine_dei_filtri():
    at = bar()
    assert list(result(at)) == NAMES


def test_i_tipi_dei_valori_di_riposo():
    at = bar()
    values = result(at)
    assert values["cat"] is None
    assert isinstance(values["q"], str)
    assert isinstance(values["tags"], list)
    assert values["only"] is False


def test_il_select_di_riposo_mostra_tutte():
    at = bar()
    assert at.selectbox(key="f__cat").value == "Tutte"


DEFAULT_FILTERS = """[
    Filter("q", "Cerca", kind="search", default="abc"),
    Filter("cat", "Categoria", options=("Scarpe", "Borse", "Cappelli"), default="Borse"),
    Filter("tags", "Etichette", kind="multiselect", options=("nuovo", "saldo"), default=("nuovo",)),
    Filter("only", "Solo disponibili", kind="toggle", default=True),
]"""


def test_i_default_del_filtro_sono_i_valori_iniziali():
    at = bar(filters=DEFAULT_FILTERS)
    assert result(at) == {"q": "abc", "cat": "Borse", "tags": ["nuovo"], "only": True}
    assert at.text_input(key="f__q").value == "abc"
    assert at.selectbox(key="f__cat").value == "Borse"
    assert at.multiselect(key="f__tags").value == ["nuovo"]
    assert at.checkbox(key="f__only").value is True


def test_con_i_valori_uguali_ai_default_nessun_filtro_e_attivo():
    at = bar(filters=DEFAULT_FILTERS)
    assert active_captions(at) == []
    assert not has_key(at, "f__reset")


# ----------------------------------------------------- 5. modifica dei filtri


def test_la_ricerca_restituisce_il_testo():
    at = bar()
    at.text_input(key="f__q").input("sci").run()
    assert not at.exception, at.exception
    assert result(at) == {**DEFAULTS, "q": "sci"}


def test_il_select_restituisce_l_opzione_scelta():
    at = bar()
    at.selectbox(key="f__cat").select("Borse").run()
    assert not at.exception, at.exception
    assert result(at) == {**DEFAULTS, "cat": "Borse"}


def test_il_select_tornato_su_tutte_restituisce_none():
    at = bar()
    at.selectbox(key="f__cat").select("Borse").run()
    at.selectbox(key="f__cat").select("Tutte").run()
    assert result(at)["cat"] is None


def test_il_multiselect_restituisce_la_lista_scelta():
    at = bar()
    at.multiselect(key="f__tags").select("nuovo").select("limitato").run()
    assert not at.exception, at.exception
    assert result(at) == {**DEFAULTS, "tags": ["nuovo", "limitato"]}


def test_il_toggle_restituisce_true_quando_e_attivo():
    at = bar()
    at.checkbox(key="f__only").check().run()
    assert not at.exception, at.exception
    assert result(at) == {**DEFAULTS, "only": True}


def test_piu_filtri_insieme():
    at = bar()
    at.text_input(key="f__q").input("sci")
    at.selectbox(key="f__cat").select("Scarpe")
    at.multiselect(key="f__tags").select("saldo")
    at.checkbox(key="f__only").check()
    at.run()
    assert result(at) == {"q": "sci", "cat": "Scarpe", "tags": ["saldo"], "only": True}


def test_il_valore_si_mantiene_al_run_successivo():
    at = bar()
    at.text_input(key="f__q").input("sci").run()
    at.run()
    assert result(at)["q"] == "sci"


# ------------------------------------------------------- 6. filtri attivi


def test_senza_filtri_attivi_non_c_e_il_conteggio():
    at = bar()
    assert active_captions(at) == []


def test_un_filtro_attivo_usa_il_singolare():
    at = bar()
    at.text_input(key="f__q").input("sci").run()
    assert "1 filtro attivo" in captions(at), captions(at)


def test_piu_filtri_attivi_usano_il_plurale():
    at = bar()
    at.text_input(key="f__q").input("sci")
    at.selectbox(key="f__cat").select("Borse")
    at.run()
    assert "2 filtri attivi" in captions(at), captions(at)
    assert "1 filtro attivo" not in captions(at)


def test_il_conteggio_dei_quattro_filtri():
    at = bar()
    at.text_input(key="f__q").input("sci")
    at.selectbox(key="f__cat").select("Borse")
    at.multiselect(key="f__tags").select("saldo")
    at.checkbox(key="f__only").check()
    at.run()
    assert "4 filtri attivi" in captions(at), captions(at)


def test_un_multiselect_con_piu_scelte_conta_come_un_solo_filtro():
    at = bar()
    at.multiselect(key="f__tags").select("saldo").select("nuovo").run()
    assert "1 filtro attivo" in captions(at), captions(at)


def test_il_conteggio_sta_dentro_il_contenitore_della_barra():
    at = bar()
    at.text_input(key="f__q").input("sci").run()
    inside = [
        n.value for n in walk(at.get_by_key("ds-filters-f"))
        if getattr(n, "type", None) == "caption"
    ]
    assert "1 filtro attivo" in inside, inside


def test_un_filtro_riportato_al_valore_di_riposo_non_e_piu_attivo():
    at = bar()
    at.text_input(key="f__q").input("sci").run()
    at.text_input(key="f__q").input("").run()
    assert active_captions(at) == []
    assert result(at)["q"] == ""


def test_un_filtro_diverso_dal_suo_default_e_attivo():
    at = bar(filters=DEFAULT_FILTERS)
    at.selectbox(key="f__cat").select("Scarpe").run()
    assert "1 filtro attivo" in captions(at), captions(at)
    assert result(at)["cat"] == "Scarpe"


# ------------------------------------------------- 7. pulsante di azzeramento


def test_il_pulsante_non_c_e_se_nessun_filtro_e_attivo():
    at = bar()
    assert not has_key(at, "f__reset")
    assert len(at.button) == 0


def test_il_pulsante_compare_quando_un_filtro_e_attivo():
    at = bar()
    at.checkbox(key="f__only").check().run()
    button = at.button(key="f__reset")
    assert button.label == "Azzera i filtri"
    assert button.proto.type == "tertiary"


def test_il_pulsante_e_il_conteggio_stanno_sotto_la_riga_dei_filtri():
    at = bar()
    at.checkbox(key="f__only").check().run()
    assert "f__reset" in keys_in(at.get_by_key("ds-filters-f"))


def test_il_pulsante_sparisce_quando_il_filtro_torna_a_riposo():
    at = bar()
    at.checkbox(key="f__only").check().run()
    at.checkbox(key="f__only").uncheck().run()
    assert not has_key(at, "f__reset")


def test_il_reset_riporta_tutti_i_filtri_ai_valori_di_riposo():
    at = bar()
    at.text_input(key="f__q").input("sci")
    at.selectbox(key="f__cat").select("Scarpe")
    at.multiselect(key="f__tags").select("saldo")
    at.checkbox(key="f__only").check()
    at.run()
    assert result(at)["only"] is True
    at.button(key="f__reset").click().run()
    assert not at.exception, at.exception
    assert result(at) == DEFAULTS


def test_dopo_il_reset_anche_i_widget_tornano_a_riposo():
    at = bar()
    at.text_input(key="f__q").input("sci")
    at.selectbox(key="f__cat").select("Scarpe")
    at.multiselect(key="f__tags").select("saldo")
    at.checkbox(key="f__only").check()
    at.run()
    at.button(key="f__reset").click().run()
    assert at.text_input(key="f__q").value == ""
    assert at.selectbox(key="f__cat").value == "Tutte"
    assert at.multiselect(key="f__tags").value == []
    assert at.checkbox(key="f__only").value is False


def test_dopo_il_reset_il_pulsante_e_il_conteggio_spariscono():
    at = bar()
    at.text_input(key="f__q").input("sci").run()
    at.button(key="f__reset").click().run()
    assert not has_key(at, "f__reset")
    assert active_captions(at) == []


@pytest.mark.parametrize(
    "activate",
    [
        lambda at: at.text_input(key="f__q").input("sci"),
        lambda at: at.selectbox(key="f__cat").select("Borse"),
        lambda at: at.multiselect(key="f__tags").select("nuovo"),
        lambda at: at.checkbox(key="f__only").check(),
    ],
    ids=["search", "select", "multiselect", "toggle"],
)
def test_il_reset_funziona_per_ogni_tipo_di_filtro(activate):
    at = bar()
    activate(at)
    at.run()
    assert result(at) != DEFAULTS
    at.button(key="f__reset").click().run()
    assert not at.exception, at.exception
    assert result(at) == DEFAULTS


def test_il_reset_riporta_ai_default_del_filtro_non_a_vuoto():
    at = bar(filters=DEFAULT_FILTERS)
    at.text_input(key="f__q").input("altro")
    at.selectbox(key="f__cat").select("Cappelli")
    at.multiselect(key="f__tags").select("saldo")
    at.checkbox(key="f__only").uncheck()
    at.run()
    at.button(key="f__reset").click().run()
    assert not at.exception, at.exception
    assert result(at) == {"q": "abc", "cat": "Borse", "tags": ["nuovo"], "only": True}
    assert at.selectbox(key="f__cat").value == "Borse"


def test_il_reset_non_tocca_i_widget_fuori_dalla_barra():
    at = run("""
        values = filter_bar("f", FILTERS)
        other = st.text_input("Altro", key="other")
        show(values)
    """)
    at.text_input(key="other").input("resta")
    at.text_input(key="f__q").input("sci")
    at.run()
    at.button(key="f__reset").click().run()
    assert at.text_input(key="other").value == "resta"
    assert result(at)["q"] == ""


# ---------------------------------------------- 8. etichette personalizzate


def test_all_label_personalizzata_nel_select():
    at = bar(', all_label="Tutti"')
    assert at.selectbox(key="f__cat").options == ["Tutti", "Scarpe", "Borse", "Cappelli"]
    assert result(at)["cat"] is None


def test_all_label_personalizzata_scelta_restituisce_none():
    at = bar(', all_label="Tutti"')
    at.selectbox(key="f__cat").select("Borse").run()
    at.selectbox(key="f__cat").select("Tutti").run()
    assert result(at)["cat"] is None


def test_il_reset_riporta_il_select_all_label_personalizzata():
    at = bar(', all_label="Tutti"')
    at.selectbox(key="f__cat").select("Borse").run()
    at.button(key="f__reset").click().run()
    assert at.selectbox(key="f__cat").value == "Tutti"
    assert result(at)["cat"] is None


def test_reset_label_personalizzata():
    at = bar(', reset_label="Pulisci"')
    at.checkbox(key="f__only").check().run()
    assert at.button(key="f__reset").label == "Pulisci"


# ------------------------------------------------------------- 9. errori


def error_message(body):
    at = run(f"""
        try:
            {body}
        except ValueError as e:
            st.text("RESULT=" + repr(str(e)))
    """)
    assert not at.exception, at.exception
    return result_text(at), at


def result_text(at):
    vals = [t.value for t in at.text if t.value.startswith("RESULT=")]
    assert len(vals) == 1, "attesa una ValueError"
    return ast.literal_eval(vals[0][len("RESULT="):])


def test_nome_doppio_solleva_value_error_che_cita_il_nome():
    message, at = error_message(
        'filter_bar("f", [Filter("a", "Uno", kind="toggle"), Filter("a", "Due", kind="toggle")])'
    )
    assert "a" in message
    assert len(at.checkbox) == 0


def test_elenco_vuoto_solleva_value_error():
    for empty in ("[]", "()"):
        message, at = error_message(f'filter_bar("f", {empty})')
        assert message


def test_filtri_di_tipi_diversi_in_una_barra_piccola():
    at = run("""
        values = filter_bar("f", [Filter("a", "Uno", kind="toggle"), Filter("b", "Due", kind="search")])
        show(values)
    """)
    assert not at.exception, at.exception
    assert result(at) == {"a": False, "b": ""}


# ------------------------------------------------------ 10. piu' barre


def test_due_barre_con_chiavi_diverse_convivono():
    at = run("""
        one = filter_bar("one", [Filter("a", "Uno", kind="toggle")])
        two = filter_bar("two", [Filter("a", "Uno", kind="toggle")])
        show({"one": one["a"], "two": two["a"]})
    """)
    assert not at.exception, at.exception
    assert has_key(at, "ds-filters-one") and has_key(at, "ds-filters-two")
    at.checkbox(key="two__a").check().run()
    assert result(at) == {"one": False, "two": True}
    assert has_key(at, "two__reset") and not has_key(at, "one__reset")
