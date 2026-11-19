"""Test di `templates/dashboard.py` (fase rossa): il template `dashboard`.

Strato 3 del design system: uno scheletro di pagina senza contenuto specifico,
fatto solo di composizione di core e datakit (regola 2). Contratto:

    @dataclass(frozen=True)
    class Section:
        key: str
        title: str
        render: Callable[[Any], None]      # riceve ctx
        description: str | None = None
        span: str = "full"                 # "full" | "half"

    dashboard(title, *, key, source, description=None, controls=None, kpis=(),
              sections=(), updated=None, warnings=(), state=None,
              state_message=None) -> ctx

Tutto sta dentro `st.container(key=f"ds-dashboard-{key}")`, nell'ordine:
intestazione (`st.title`, poi `st.caption(description)` se c'e'), controlli in
`ds-dashboard-<key>-controls` (il loro valore di ritorno e' `ctx`), stato dei
dati (`ds-state-<stato>-<key>__state`), KPI in `ds-dashboard-<key>-kpis` (una
`st.columns(n)`), sezioni in `ds-dashboard-<key>-section-<chiave>`, infine
`ds-source-<key>__source`. Con `state` loading/empty/error contenuto e sezioni
non si renderizzano ne' si chiamano; con `partial` si mostra lo stato e anche il
contenuto. Le sezioni "half" consecutive si accoppiano in `st.columns(2)`; una
"half" sola occupa la prima colonna di una `st.columns(2)`.

Come si leggono i blocchi in AppTest (Streamlit 1.67): `at.get_by_key(k)`
restituisce un `Block`; `block.children` e' un dict indice -> nodo (i figli
diretti, da ordinare per indice); `for n in block` visita in profondita' il
blocco stesso e tutti i discendenti. Una `st.columns(n)` e' un blocco senza
chiave i cui figli diretti sono `n` nodi di tipo `column`. `st.subheader` ha il
tipo `subheader` (il contratto lo chiama h2 in senso lato: si verifica il tipo
del nodo, non il tag HTML).

Gli script di prova registrano ogni chiamata in una lista `calls` e la
riscrivono in una riga `RESULT=...`, cosi' si controlla cosa e' stato chiamato,
in che ordine e con quale `ctx`, senza dipendere dal solo albero.

Il modulo `templates` si importa dentro gli script e i test (non a livello di
file): ogni test fallisce da solo finche' il template non esiste.
"""

import ast
import dataclasses
import inspect
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

STATES = ["loading", "empty", "error"]
DEFAULT_ERROR_MESSAGE = "Controlla la connessione e riprova."
# Spie di un messaggio scritto in inglese. "empty" manca di proposito: e' il nome
# di uno stato e compare nell'elenco dei valori ammessi di `state`.
ENGLISH_MARKERS = (
    "must", "cannot", "can't", "invalid", "duplicate", "required",
    "too many", "should", "not allowed",
)
CTX = {"periodo": "7g"}

# Intestazione e prelude comuni degli script di prova.
PRELUDE = textwrap.dedent(
    """
    import streamlit as st
    import datakit
    from templates import dashboard, Section

    calls = []


    def make_kpi(name):
        def render(ctx):
            calls.append(("kpi", name, ctx))
            datakit.kpi("Utenti attivi " + name, "12.480", key=name)
        return render


    def make_render(name):
        def render(ctx):
            calls.append(("section", name, ctx))
            st.text("contenuto " + name)
        return render


    def make_section(name, span="full", description=None):
        return Section(
            name, "Sezione " + name, make_render(name), description=description, span=span
        )


    def make_controls(value=None):
        def controls():
            calls.append(("controls",))
            st.text("controlli")
            return value
        return controls


    def text_controls():
        calls.append(("controls",))
        return st.text_input("Cerca", key="q")

    """
)


# --------------------------------------------------------------- helper


def run_dash(extra="", title='"Panoramica"', setup=""):
    """Esegue `dashboard(title, key="d", source="GA4", ...)` e riscrive `(ctx, calls)`."""
    script = (
        PRELUDE
        + textwrap.dedent(setup)
        + f'\nctx = dashboard({title}, key="d", source="GA4"{extra})\n'
        + 'st.text("RESULT=" + repr((ctx, calls)))\n'
    )
    at = AppTest.from_string(script, default_timeout=15).run()
    assert not at.exception, at.exception
    return at


def result(at):
    vals = [t.value for t in at.text if t.value.startswith("RESULT=")]
    assert len(vals) == 1, f"attesa una riga RESULT=, trovate {vals}"
    return vals[0][len("RESULT="):]


def outcome(at):
    """(ctx, calls) letti dalla riga RESULT."""
    return ast.literal_eval(result(at))


def calls_of(at):
    return outcome(at)[1]


def has_key(at, key):
    try:
        at.get_by_key(key)
    except KeyError:
        return False
    return True


def dash(at, key="d"):
    return at.get_by_key(f"ds-dashboard-{key}")


def children(node):
    """Figli diretti di un blocco, ordinati per indice."""
    return [child for _, child in sorted(node.children.items())]


def describe(node):
    """Etichetta di un nodo: tipo per gli elementi, chiave per i contenitori con chiave,
    `("row", n)` per una `st.columns(n)`."""
    kind = getattr(node, "type", None)
    if kind in ("title", "subheader", "caption", "text"):
        return kind
    key = getattr(node, "key", None)
    if isinstance(key, str) and key:
        return key
    kids = children(node) if hasattr(node, "children") else []
    if kids and all(getattr(k, "type", None) == "column" for k in kids):
        return ("row", len(kids))
    return kind


def layout(at, key="d"):
    """Etichette dei figli diretti del contenitore del dashboard, nell'ordine."""
    return [describe(n) for n in children(dash(at, key))]


def captions_in(node):
    return [
        n.value
        for n in node
        if getattr(n, "type", None) == "caption" and isinstance(getattr(n, "value", None), str)
    ]


def keys_in(node):
    return [getattr(n, "key", None) for n in node if isinstance(getattr(n, "key", None), str)]


def section_layout(at, key="d"):
    """Sezioni come compaiono: `"a"` se a tutta larghezza, `("a", "b")` per una riga di
    due colonne (stringa vuota = colonna senza sezione)."""
    prefix = f"ds-dashboard-{key}-section-"
    shown = []
    for node in children(dash(at, key)):
        label = describe(node)
        if isinstance(label, str) and label.startswith(prefix):
            shown.append(label[len(prefix):])
        elif isinstance(label, tuple):
            row = []
            for column in children(node):
                names = [
                    d[len(prefix):]
                    for d in (describe(c) for c in children(column))
                    if isinstance(d, str) and d.startswith(prefix)
                ]
                assert len(names) <= 1, f"piu' sezioni in una colonna: {names}"
                row.append(names[0] if names else "")
            shown.append(tuple(row))
    return shown


def run_outcome(call):
    """Esegue `call` in uno script e restituisce (tipo dell'eccezione o "ok", messaggio)."""
    script = (
        PRELUDE
        + "try:\n"
        + textwrap.indent(call, "    ")
        + "\nexcept Exception as exc:\n"
        + '    st.text("RESULT=" + repr((type(exc).__name__, str(exc))))\n'
        + "else:\n"
        + '    st.text("RESULT=" + repr(("ok", "")))\n'
    )
    at = AppTest.from_string(script, default_timeout=15).run()
    assert not at.exception, at.exception
    return ast.literal_eval(result(at))


# ------------------------------------------------ 1. esportazione e Section


def test_si_importano_dashboard_e_section_dal_pacchetto():
    from templates import Section, dashboard  # noqa: F401


def test_dashboard_e_una_funzione_e_non_il_modulo():
    import templates

    assert inspect.isfunction(templates.dashboard), "templates.dashboard deve essere la funzione"


def test_all_del_pacchetto_elenca_dashboard_e_section():
    import templates

    assert {"dashboard", "Section"} <= set(templates.__all__)


def test_section_e_un_dataclass_immutabile_con_i_campi_e_i_default_del_contratto():
    from templates import Section

    assert dataclasses.is_dataclass(Section)
    assert [f.name for f in dataclasses.fields(Section)] == [
        "key", "title", "render", "description", "span",
    ]
    section = Section("a", "Titolo", lambda ctx: None)
    assert section.description is None
    assert section.span == "full"
    with pytest.raises(dataclasses.FrozenInstanceError):
        section.key = "b"


def test_la_firma_di_dashboard_ha_i_parametri_solo_per_nome_del_contratto():
    from templates import dashboard

    params = inspect.signature(dashboard).parameters
    assert list(params) == [
        "title", "key", "source", "description", "controls", "kpis", "sections",
        "updated", "warnings", "state", "state_message",
    ]
    assert params["title"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    for name in list(params)[1:]:
        assert params[name].kind is inspect.Parameter.KEYWORD_ONLY, name
    assert params["key"].default is inspect.Parameter.empty
    assert params["source"].default is inspect.Parameter.empty
    assert params["description"].default is None
    assert params["controls"].default is None
    assert params["updated"].default is None
    assert params["state"].default is None
    assert params["state_message"].default is None
    assert tuple(params["kpis"].default) == ()
    assert tuple(params["sections"].default) == ()
    assert tuple(params["warnings"].default) == ()


# ------------------------------------------------------- 2. validazioni

VALIDATIONS = [
    ("title_vuoto", 'dashboard("", key="d", source="GA4")', ValueError, "title"),
    ("title_solo_spazi", 'dashboard("   ", key="d", source="GA4")', ValueError, "title"),
    ("key_vuota", 'dashboard("T", key="", source="GA4")', ValueError, "key"),
    ("source_vuota", 'dashboard("T", key="d", source="")', ValueError, "source"),
    ("state_non_valido", 'dashboard("T", key="d", source="GA4", state="boh")', ValueError, "state"),
    ("state_maiuscolo", 'dashboard("T", key="d", source="GA4", state="Loading")', ValueError, "state"),
    ("state_di_un_altro_pezzo", 'dashboard("T", key="d", source="GA4", state="ready")', ValueError, "state"),
    (
        "span_non_valido",
        'dashboard("T", key="d", source="GA4", sections=[make_section("a", span="third")])',
        ValueError,
        "span",
    ),
    (
        "piu_di_quattro_kpi",
        'dashboard("T", key="d", source="GA4", kpis=[make_kpi(n) for n in "abcde"])',
        ValueError,
        "kpis",
    ),
    (
        "chiavi_di_sezione_doppie",
        'dashboard("T", key="d", source="GA4", '
        'sections=[make_section("andamento"), make_section("altro"), make_section("andamento")])',
        ValueError,
        "key",
    ),
    (
        "titolo_di_sezione_vuoto",
        'dashboard("T", key="d", source="GA4", '
        'sections=[Section("a", "", make_render("a"))])',
        ValueError,
        "title",
    ),
    (
        "titolo_di_sezione_solo_spazi",
        'dashboard("T", key="d", source="GA4", '
        'sections=[Section("a", "  ", make_render("a"))])',
        ValueError,
        "title",
    ),
    (
        "warnings_come_stringa",
        'dashboard("T", key="d", source="GA4", warnings="attenzione")',
        TypeError,
        None,
    ),
]


@pytest.mark.parametrize(
    "call, error, parameter",
    [pytest.param(c, e, p, id=name) for name, c, e, p in VALIDATIONS],
)
def test_input_non_valido_solleva_l_errore_giusto(call, error, parameter):
    kind, message = run_outcome(call)
    assert kind == error.__name__, f"atteso {error.__name__}, ottenuto {kind}: {message}"


@pytest.mark.parametrize(
    "call, parameter",
    [pytest.param(c, p, id=name) for name, c, e, p in VALIDATIONS if e is ValueError],
)
def test_il_messaggio_nomina_il_parametro_ed_e_in_italiano(call, parameter):
    kind, message = run_outcome(call)
    assert kind == "ValueError", f"atteso ValueError, ottenuto {kind}: {message}"
    assert parameter in message, f"il messaggio non nomina {parameter!r}: {message}"
    lowered = message.lower()
    assert not any(marker in lowered for marker in ENGLISH_MARKERS), (
        f"il messaggio non sembra in italiano: {message}"
    )


def test_il_messaggio_sulle_chiavi_doppie_dice_quale_chiave():
    call = (
        'dashboard("T", key="d", source="GA4", '
        'sections=[make_section("andamento"), make_section("andamento")])'
    )
    kind, message = run_outcome(call)
    assert kind == "ValueError"
    assert "andamento" in message, message


def test_quattro_kpi_e_zero_sezioni_sono_validi():
    call = 'dashboard("T", key="d", source="GA4", kpis=[make_kpi(n) for n in "abcd"])'
    assert run_outcome(call) == ("ok", "")


def test_warnings_come_lista_e_come_tupla_sono_validi():
    assert run_outcome('dashboard("T", key="d", source="GA4", warnings=["uno"])') == ("ok", "")
    assert run_outcome('dashboard("T", key="d", source="GA4", warnings=("uno", "due"))') == (
        "ok",
        "",
    )


# ------------------------------------- 3. contenitore, intestazione, ordine


def test_tutto_sta_dentro_il_contenitore_del_dashboard():
    at = run_dash(
        ', description="Una descrizione", controls=make_controls(), kpis=[make_kpi("a")], '
        'sections=[make_section("a")]'
    )
    assert has_key(at, "ds-dashboard-d")
    top = [describe(n) for n in children(at.main)]
    assert top == ["ds-dashboard-d", "text"], top  # il testo e' la riga RESULT di prova


def test_il_titolo_e_uno_st_title_dentro_il_contenitore():
    at = run_dash()
    block = dash(at)
    assert [t.value for t in block.title] == ["Panoramica"]
    assert len(at.title) == 1


def test_senza_descrizione_dopo_il_titolo_non_c_e_nessuna_caption_di_intestazione():
    at = run_dash()
    assert layout(at)[:2] == ["title", "ds-source-d__source"]


def test_la_descrizione_e_una_caption_subito_dopo_il_titolo():
    at = run_dash(', description="Dati dell\'ultimo trimestre"')
    shown = children(dash(at))
    assert [describe(n) for n in shown][:2] == ["title", "caption"]
    assert shown[1].value == "Dati dell'ultimo trimestre"


def test_il_layout_completo_segue_l_ordine_del_contratto():
    at = run_dash(
        ', description="Descrizione", controls=make_controls(), '
        'kpis=[make_kpi("a"), make_kpi("b")], '
        'sections=[make_section("a"), make_section("b")], updated="alle 07:30"'
    )
    assert layout(at) == [
        "title",
        "caption",
        "ds-dashboard-d-controls",
        "ds-dashboard-d-kpis",
        "ds-dashboard-d-section-a",
        "ds-dashboard-d-section-b",
        "ds-source-d__source",
    ]


def test_il_layout_minimo_ha_solo_titolo_e_riga_di_fonte():
    at = run_dash()
    assert layout(at) == ["title", "ds-source-d__source"]


# ------------------------------------------------------ 4. controls e ctx


def test_senza_controls_non_esiste_il_contenitore_dei_controlli_e_ctx_e_none():
    at = run_dash(', kpis=[make_kpi("a")], sections=[make_section("a")]')
    assert not has_key(at, "ds-dashboard-d-controls")
    ctx, calls = outcome(at)
    assert ctx is None
    assert calls == [("kpi", "a", None), ("section", "a", None)]


def test_i_controls_sono_chiamati_dentro_il_loro_contenitore():
    at = run_dash(", controls=make_controls()")
    block = at.get_by_key("ds-dashboard-d-controls")
    assert [t.value for t in block.text] == ["controlli"]
    assert calls_of(at) == [("controls",)]


def test_il_valore_dei_controls_e_ctx_per_kpi_e_sezioni_e_viene_restituito():
    at = run_dash(
        f", controls=make_controls({CTX!r}), kpis=[make_kpi('a'), make_kpi('b')], "
        "sections=[make_section('a'), make_section('b', span='half')]"
    )
    ctx, calls = outcome(at)
    assert ctx == CTX
    assert calls == [
        ("controls",),
        ("kpi", "a", CTX),
        ("kpi", "b", CTX),
        ("section", "a", CTX),
        ("section", "b", CTX),
    ]


def test_i_controls_vengono_eseguiti_per_primi_sotto_l_intestazione():
    at = run_dash(
        f", controls=make_controls({CTX!r}), state='partial', kpis=[make_kpi('a')], "
        "sections=[make_section('a')]"
    )
    assert calls_of(at)[0] == ("controls",)
    assert layout(at)[:2] == ["title", "ds-dashboard-d-controls"]


def test_un_widget_dei_controls_e_dentro_il_contenitore_dei_controlli():
    at = run_dash(", controls=text_controls")
    assert len(at.get_by_key("ds-dashboard-d-controls").text_input) == 1


def test_un_valore_cambiato_nei_controls_arriva_a_ctx_dopo_il_run():
    at = run_dash(", controls=text_controls, sections=[make_section('a')]")
    assert outcome(at)[0] == ""
    at.text_input(key="q").input("scarpe").run()
    assert not at.exception, at.exception
    ctx, calls = outcome(at)
    assert ctx == "scarpe"
    assert ("section", "a", "scarpe") in calls


# ------------------------------------------------------------ 5. stati


@pytest.mark.parametrize("state", STATES)
def test_con_loading_empty_o_error_kpi_e_sezioni_non_vengono_chiamati(state):
    at = run_dash(
        f", state={state!r}, controls=make_controls({CTX!r}), "
        "kpis=[make_kpi('a'), make_kpi('b')], "
        "sections=[make_section('a'), make_section('b', span='half')]"
    )
    ctx, calls = outcome(at)
    assert calls == [("controls",)], f"chiamati anche contenuti: {calls}"
    assert ctx == CTX
    assert len(at.metric) == 0
    assert not has_key(at, "ds-dashboard-d-kpis")
    assert not [k for k in keys_in(dash(at)) if k.startswith("ds-dashboard-d-section-")]
    assert not any("contenuto" in t.value for t in at.text)


@pytest.mark.parametrize("state", STATES)
def test_con_uno_stato_senza_contenuto_il_layout_e_titolo_controlli_stato_fonte(state):
    at = run_dash(
        f", state={state!r}, controls=make_controls(), kpis=[make_kpi('a')], "
        "sections=[make_section('a')]"
    )
    assert layout(at) == [
        "title",
        "ds-dashboard-d-controls",
        f"ds-state-{state}-d__state",
        "ds-source-d__source",
    ]


@pytest.mark.parametrize("state", STATES)
def test_con_uno_stato_senza_controls_il_dashboard_non_chiama_nulla(state):
    at = run_dash(
        f", state={state!r}, kpis=[make_kpi('a')], sections=[make_section('a')]"
    )
    ctx, calls = outcome(at)
    assert calls == []
    assert ctx is None
    assert layout(at) == ["title", f"ds-state-{state}-d__state", "ds-source-d__source"]


@pytest.mark.parametrize("state", STATES)
def test_i_controls_restano_visibili_e_attivi_in_uno_stato_senza_contenuto(state):
    at = run_dash(f", state={state!r}, controls=text_controls, sections=[make_section('a')]")
    field = at.text_input(key="q")
    assert field.disabled is False
    field.input("borse").run()
    assert not at.exception, at.exception
    ctx, calls = outcome(at)
    assert ctx == "borse"
    assert calls == [("controls",)]
    assert has_key(at, f"ds-state-{state}-d__state")


def test_il_messaggio_dello_stato_di_default_e_quello_di_data_state():
    at = run_dash(", state='error'")
    shown = captions_in(at.get_by_key("ds-state-error-d__state"))
    assert any(DEFAULT_ERROR_MESSAGE in c for c in shown), shown


def test_state_message_sostituisce_il_messaggio_di_default():
    at = run_dash(", state='error', state_message='Fonte non raggiungibile.'")
    shown = captions_in(at.get_by_key("ds-state-error-d__state"))
    assert any("Fonte non raggiungibile." in c for c in shown), shown
    assert not any(DEFAULT_ERROR_MESSAGE in c for c in shown), shown


def test_con_partial_compare_lo_stato_e_anche_il_contenuto():
    at = run_dash(
        f", state='partial', controls=make_controls({CTX!r}), kpis=[make_kpi('a'), make_kpi('b')], "
        "sections=[make_section('a')]"
    )
    assert calls_of(at) == [
        ("controls",),
        ("kpi", "a", CTX),
        ("kpi", "b", CTX),
        ("section", "a", CTX),
    ]
    assert len(at.metric) == 2
    assert layout(at) == [
        "title",
        "ds-dashboard-d-controls",
        "ds-state-partial-d__state",
        "ds-dashboard-d-kpis",
        "ds-dashboard-d-section-a",
        "ds-source-d__source",
    ]


def test_con_partial_il_messaggio_personalizzato_va_nello_stato():
    at = run_dash(", state='partial', state_message='Mancano gli ultimi due giorni.'")
    shown = captions_in(at.get_by_key("ds-state-partial-d__state"))
    assert any("Mancano gli ultimi due giorni." in c for c in shown), shown


def test_senza_state_non_compare_nessuno_stato():
    at = run_dash(", kpis=[make_kpi('a')], sections=[make_section('a')]")
    assert not [k for k in keys_in(dash(at)) if k.startswith("ds-state-")]


# ------------------------------------------------------------- 6. KPI


@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_i_kpi_stanno_in_una_riga_con_tante_colonne_quanti_sono(count):
    names = "abcd"[:count]
    kpis = ", ".join(f"make_kpi({n!r})" for n in names)
    at = run_dash(f", kpis=[{kpis}]")
    block = at.get_by_key("ds-dashboard-d-kpis")
    assert len(block.columns) == count
    per_column = [
        [k for k in keys_in(column) if k.startswith("ds-kpi-")] for column in block.columns
    ]
    assert per_column == [[f"ds-kpi-{n}"] for n in names]
    assert len(at.metric) == count


def test_ogni_kpi_riceve_ctx_ed_e_chiamato_nell_ordine_dato():
    at = run_dash(f", controls=make_controls({CTX!r}), kpis=[make_kpi('c'), make_kpi('a')]")
    assert calls_of(at) == [("controls",), ("kpi", "c", CTX), ("kpi", "a", CTX)]
    assert [m.label for m in at.metric] == ["Utenti attivi c", "Utenti attivi a"]


def test_con_zero_kpi_non_c_e_il_contenitore_dei_kpi():
    at = run_dash(", sections=[make_section('a')]")
    assert not has_key(at, "ds-dashboard-d-kpis")


def test_i_kpi_vengono_prima_delle_sezioni():
    at = run_dash(", kpis=[make_kpi('a')], sections=[make_section('a')]")
    labels = layout(at)
    assert labels.index("ds-dashboard-d-kpis") < labels.index("ds-dashboard-d-section-a")
    assert [c[0] for c in calls_of(at)] == ["kpi", "section"]


# ----------------------------------------------------------- 7. sezioni


def test_una_sezione_ha_sottotitolo_e_poi_il_suo_contenuto():
    at = run_dash(", sections=[make_section('a')]")
    block = at.get_by_key("ds-dashboard-d-section-a")
    assert [describe(n) for n in children(block)] == ["subheader", "text"]
    assert children(block)[0].value == "Sezione a"
    assert children(block)[1].value == "contenuto a"


def test_la_descrizione_della_sezione_sta_tra_sottotitolo_e_contenuto():
    at = run_dash(", sections=[make_section('a', description='Utenti attivi per settimana')]")
    block = at.get_by_key("ds-dashboard-d-section-a")
    assert [describe(n) for n in children(block)] == ["subheader", "caption", "text"]
    assert children(block)[1].value == "Utenti attivi per settimana"


def test_senza_descrizione_la_sezione_non_ha_caption():
    at = run_dash(", sections=[make_section('a')]")
    assert captions_in(at.get_by_key("ds-dashboard-d-section-a")) == []


def test_i_sottotitoli_del_dashboard_sono_solo_quelli_delle_sezioni_nell_ordine_dato():
    at = run_dash(
        ", sections=[make_section('b'), make_section('a', span='half'), make_section('c')]"
    )
    assert [s.value for s in dash(at).subheader] == ["Sezione b", "Sezione a", "Sezione c"]
    assert [c[1] for c in calls_of(at)] == ["b", "a", "c"]


def test_senza_sezioni_non_ci_sono_contenitori_di_sezione():
    at = run_dash(", kpis=[make_kpi('a')]")
    assert not [k for k in keys_in(dash(at)) if k.startswith("ds-dashboard-d-section-")]


# span, sezioni attese: stringa = tutta larghezza; tupla = riga di due colonne
SPANS = [
    ("full", ["a"]),
    ("full full", ["a", "b"]),
    ("half half", [("a", "b")]),
    ("half", [("a", "")]),
    ("half full", [("a", ""), "b"]),
    ("full half", ["a", ("b", "")]),
    ("half half half", [("a", "b"), ("c", "")]),
    ("half half full half", [("a", "b"), "c", ("d", "")]),
    ("half full half", [("a", ""), "b", ("c", "")]),
    ("full half half full", ["a", ("b", "c"), "d"]),
    ("half half half half", [("a", "b"), ("c", "d")]),
    ("half half full half half", [("a", "b"), "c", ("d", "e")]),
]


@pytest.mark.parametrize(
    "spans, expected", [pytest.param(s, e, id=s.replace(" ", "-")) for s, e in SPANS]
)
def test_le_sezioni_half_si_accoppiano_e_quelle_full_occupano_la_riga(spans, expected):
    sections = ", ".join(
        f"make_section({name!r}, span={span!r})" for name, span in zip("abcde", spans.split())
    )
    at = run_dash(f", sections=[{sections}]")
    assert section_layout(at) == expected


def test_il_numero_di_blocchi_colonna_per_half_half_full_half_e_quattro():
    at = run_dash(
        ", sections=[make_section('a', span='half'), make_section('b', span='half'), "
        "make_section('c'), make_section('d', span='half')]"
    )
    rows = [d for d in layout(at) if isinstance(d, tuple)]
    assert rows == [("row", 2), ("row", 2)]
    assert len(dash(at).columns) == 4
    assert layout(at) == [
        "title",
        ("row", 2),
        "ds-dashboard-d-section-c",
        ("row", 2),
        "ds-source-d__source",
    ]


def test_una_sezione_a_tutta_larghezza_non_crea_colonne():
    at = run_dash(", sections=[make_section('a'), make_section('b')]")
    assert len(dash(at).columns) == 0


def test_una_half_sola_resta_nella_prima_colonna_e_la_seconda_e_vuota():
    at = run_dash(", sections=[make_section('a', span='half')]")
    columns = list(dash(at).columns)
    assert len(columns) == 2
    assert "ds-dashboard-d-section-a" in keys_in(columns[0])
    assert not [k for k in keys_in(columns[1]) if k.startswith("ds-dashboard-d-section-")]
    assert len(columns[1].children) == 0


def test_l_ordine_di_rendering_con_layout_misto_e_quello_della_lista():
    at = run_dash(
        ", sections=[make_section('a', span='half'), make_section('b', span='half'), "
        "make_section('c'), make_section('d', span='half')]"
    )
    assert [c[1] for c in calls_of(at)] == ["a", "b", "c", "d"]
    assert [s.value for s in at.subheader] == [f"Sezione {n}" for n in "abcd"]


def test_ogni_sezione_riceve_ctx_anche_dentro_una_colonna():
    at = run_dash(
        f", controls=make_controls({CTX!r}), "
        "sections=[make_section('a', span='half'), make_section('b', span='half')]"
    )
    assert calls_of(at) == [("controls",), ("section", "a", CTX), ("section", "b", CTX)]


# ------------------------------------------------------ 8. riga di fonte


def test_la_riga_di_fonte_e_l_ultimo_elemento_del_dashboard():
    at = run_dash(", kpis=[make_kpi('a')], sections=[make_section('a')]")
    assert layout(at)[-1] == "ds-source-d__source"


def test_la_riga_di_fonte_mostra_fonte_e_aggiornamento():
    at = run_dash(', updated="alle 07:30"')
    assert captions_in(at.get_by_key("ds-source-d__source")) == [
        "Fonte: GA4 · Aggiornato alle 07:30"
    ]


def test_la_riga_di_fonte_senza_aggiornamento_mostra_solo_la_fonte():
    at = run_dash()
    assert captions_in(at.get_by_key("ds-source-d__source")) == ["Fonte: GA4"]


def test_le_avvertenze_sono_una_riga_ciascuna_nella_riga_di_fonte():
    at = run_dash(', updated="alle 07:30", warnings=["18 articoli tolti", "Dati del 12 non finali"]')
    assert captions_in(at.get_by_key("ds-source-d__source")) == [
        "Fonte: GA4 · Aggiornato alle 07:30",
        ":orange[:material/warning: 18 articoli tolti]",
        ":orange[:material/warning: Dati del 12 non finali]",
    ]


@pytest.mark.parametrize("state", STATES + ["partial"])
def test_la_riga_di_fonte_c_e_in_ogni_stato(state):
    at = run_dash(f", state={state!r}, updated='alle 07:30', warnings=['Campione piccolo']")
    assert layout(at)[-1] == "ds-source-d__source"
    assert captions_in(at.get_by_key("ds-source-d__source")) == [
        "Fonte: GA4 · Aggiornato alle 07:30",
        ":orange[:material/warning: Campione piccolo]",
    ]


# ------------------------------------------------- 9. valore di ritorno


def test_il_valore_di_ritorno_e_quello_dei_controls_anche_se_non_e_un_dizionario():
    at = run_dash(", controls=make_controls(42)")
    assert outcome(at)[0] == 42


def test_senza_controls_il_valore_di_ritorno_e_none():
    at = run_dash()
    assert outcome(at)[0] is None


@pytest.mark.parametrize("state", STATES)
def test_il_valore_di_ritorno_c_e_anche_negli_stati_senza_contenuto(state):
    at = run_dash(f", state={state!r}, controls=make_controls({CTX!r})")
    assert outcome(at)[0] == CTX


# ----------------------------------- 10. due dashboard con chiavi diverse


def test_due_dashboard_con_chiavi_diverse_convivono():
    script = PRELUDE + textwrap.dedent(
        """
        dashboard("Primo", key="uno", source="GA4", sections=[make_section("a")])
        dashboard("Secondo", key="due", source="GA4", sections=[make_section("b")])
        """
    )
    at = AppTest.from_string(script, default_timeout=15).run()
    assert not at.exception, at.exception
    assert [t.value for t in at.title] == ["Primo", "Secondo"]
    assert has_key(at, "ds-dashboard-uno-section-a")
    assert has_key(at, "ds-dashboard-due-section-b")
    assert has_key(at, "ds-source-uno__source") and has_key(at, "ds-source-due__source")


# ------------------------- 11. `state` come funzione (estensione additiva)
#
# `state` puo' essere anche una funzione `Callable[[Any], str | None]`: viene
# chiamata UNA volta per run con `ctx` (il ritorno di `controls`, o None senza
# controls), dopo i controls e prima di stato/kpi/sezioni; il ritorno e' lo stato
# effettivo (loading/empty/error/partial oppure None). Un ritorno non valido
# solleva ValueError che nomina `state`. Con la funzione valgono le stesse regole
# della stringa statica.

CONTENT = "kpis=[make_kpi('a'), make_kpi('b')], sections=[make_section('a')]"


def picker(returns="None"):
    """Setup di uno script: `pick(ctx)` registra ("state", ctx) e restituisce `returns`."""
    return (
        "def pick(ctx):\n"
        "    calls.append(('state', ctx))\n"
        f"    return {returns}\n"
    )


def state_calls(at):
    return [c for c in calls_of(at) if c[0] == "state"]


def run_recording(call):
    """Esegue `call` e riscrive (tipo eccezione o "ok", messaggio, calls)."""
    script = (
        PRELUDE
        + "try:\n"
        + textwrap.indent(call, "    ")
        + "\nexcept Exception as exc:\n"
        + '    st.text("RESULT=" + repr((type(exc).__name__, str(exc), calls)))\n'
        + "else:\n"
        + '    st.text("RESULT=" + repr(("ok", "", calls)))\n'
    )
    at = AppTest.from_string(script, default_timeout=15).run()
    assert not at.exception, at.exception
    return ast.literal_eval(result(at))


def test_la_funzione_di_stato_viene_chiamata_una_volta_sola_per_run():
    at = run_dash(
        f", controls=make_controls({CTX!r}), state=pick, {CONTENT}", setup=picker("None")
    )
    assert len(state_calls(at)) == 1, calls_of(at)
    at.run()
    assert not at.exception, at.exception
    assert len(state_calls(at)) == 1, calls_of(at)  # un nuovo run, di nuovo una sola chiamata


@pytest.mark.parametrize("value", [CTX, 42, 0, "", [1, 2]], ids=["dict", "int", "zero", "vuota", "lista"])
def test_la_funzione_di_stato_riceve_il_ctx_dei_controls_anche_se_non_e_un_dizionario(value):
    at = run_dash(f", controls=make_controls({value!r}), state=pick", setup=picker("None"))
    assert state_calls(at) == [("state", value)]


def test_senza_controls_la_funzione_di_stato_riceve_none():
    at = run_dash(", state=pick", setup=picker("None"))
    assert state_calls(at) == [("state", None)]


def test_la_funzione_di_stato_gira_dopo_i_controls_e_prima_di_kpi_e_sezioni():
    at = run_dash(
        f", controls=make_controls({CTX!r}), state=pick, {CONTENT}", setup=picker("None")
    )
    assert calls_of(at) == [
        ("controls",),
        ("state", CTX),
        ("kpi", "a", CTX),
        ("kpi", "b", CTX),
        ("section", "a", CTX),
    ]


@pytest.mark.parametrize("state", STATES)
def test_la_funzione_che_restituisce_uno_stato_senza_contenuto_toglie_kpi_e_sezioni(state):
    at = run_dash(
        f", controls=make_controls({CTX!r}), state=pick, {CONTENT}",
        setup=picker(repr(state)),
    )
    ctx, calls = outcome(at)
    assert calls == [("controls",), ("state", CTX)], f"chiamati anche contenuti: {calls}"
    assert ctx == CTX
    assert len(at.metric) == 0
    assert not any("contenuto" in t.value for t in at.text)
    assert layout(at) == [
        "title",
        "ds-dashboard-d-controls",
        f"ds-state-{state}-d__state",
        "ds-source-d__source",
    ]


def test_con_la_funzione_e_uno_stato_vuoto_la_riga_di_fonte_resta_con_i_suoi_testi():
    at = run_dash(
        f", controls=make_controls({CTX!r}), state=pick, updated='alle 07:30', {CONTENT}",
        setup=picker("'empty'"),
    )
    assert captions_in(at.get_by_key("ds-source-d__source")) == [
        "Fonte: GA4 · Aggiornato alle 07:30"
    ]


def test_la_funzione_che_restituisce_partial_mette_lo_stato_sopra_al_contenuto():
    at = run_dash(
        f", controls=make_controls({CTX!r}), state=pick, {CONTENT}",
        setup=picker("'partial'"),
    )
    assert calls_of(at) == [
        ("controls",),
        ("state", CTX),
        ("kpi", "a", CTX),
        ("kpi", "b", CTX),
        ("section", "a", CTX),
    ]
    assert len(at.metric) == 2
    assert layout(at) == [
        "title",
        "ds-dashboard-d-controls",
        "ds-state-partial-d__state",
        "ds-dashboard-d-kpis",
        "ds-dashboard-d-section-a",
        "ds-source-d__source",
    ]


def test_la_funzione_che_restituisce_none_non_mostra_nessuno_stato_e_lascia_il_contenuto():
    at = run_dash(
        f", controls=make_controls({CTX!r}), state=pick, {CONTENT}", setup=picker("None")
    )
    assert not [k for k in keys_in(dash(at)) if k.startswith("ds-state-")]
    assert len(at.metric) == 2
    assert layout(at) == [
        "title",
        "ds-dashboard-d-controls",
        "ds-dashboard-d-kpis",
        "ds-dashboard-d-section-a",
        "ds-source-d__source",
    ]


def test_una_funzione_lambda_vale_come_una_funzione_qualsiasi():
    at = run_dash(
        f", controls=make_controls({CTX!r}), state=lambda ctx: 'empty', {CONTENT}"
    )
    assert calls_of(at) == [("controls",)]
    assert has_key(at, "ds-state-empty-d__state")


def test_lo_stato_cambia_al_run_dopo_un_valore_dei_controls_che_cambia():
    setup = (
        "def pick(ctx):\n"
        "    calls.append(('state', ctx))\n"
        "    return 'empty' if not ctx else None\n"
    )
    at = run_dash(", controls=text_controls, state=pick, sections=[make_section('a')]", setup=setup)
    assert has_key(at, "ds-state-empty-d__state"), "con la ricerca vuota si attendeva empty"
    assert calls_of(at) == [("controls",), ("state", "")]

    at.text_input(key="q").input("scarpe").run()
    assert not at.exception, at.exception
    assert not has_key(at, "ds-state-empty-d__state")
    assert calls_of(at) == [("controls",), ("state", "scarpe"), ("section", "a", "scarpe")]

    at.text_input(key="q").input("").run()
    assert not at.exception, at.exception
    assert has_key(at, "ds-state-empty-d__state")
    assert calls_of(at) == [("controls",), ("state", "")]


@pytest.mark.parametrize(
    "returned",
    ['"boom"', "3", '"EMPTY"', '""', '["empty"]'],
    ids=["fuori_elenco", "intero", "maiuscolo", "stringa_vuota", "lista"],
)
def test_un_ritorno_non_valido_della_funzione_solleva_value_error_che_nomina_state(returned):
    call = (
        f"def pick(ctx):\n    return {returned}\n"
        'dashboard("T", key="d", source="GA4", state=pick)'
    )
    kind, message = run_outcome(call)
    assert kind == "ValueError", f"atteso ValueError, ottenuto {kind}: {message}"
    assert "state" in message, f"il messaggio non nomina state: {message}"
    lowered = message.lower()
    assert not any(marker in lowered for marker in ENGLISH_MARKERS), (
        f"il messaggio non sembra in italiano: {message}"
    )


def test_con_un_ritorno_non_valido_kpi_e_sezioni_non_vengono_chiamati():
    call = (
        "def pick(ctx):\n    calls.append(('state', ctx))\n    return 'boom'\n"
        f'dashboard("T", key="d", source="GA4", controls=make_controls({CTX!r}), '
        f"state=pick, {CONTENT})"
    )
    kind, message, calls = run_recording(call)
    assert kind == "ValueError", f"atteso ValueError, ottenuto {kind}: {message}"
    assert calls == [("controls",), ("state", CTX)], calls


def test_una_stringa_statica_non_valida_solleva_prima_di_qualunque_rendering():
    call = (
        f'dashboard("T", key="d", source="GA4", controls=make_controls({CTX!r}), '
        f"state='boh', {CONTENT})"
    )
    kind, message, calls = run_recording(call)
    assert kind == "ValueError", f"atteso ValueError, ottenuto {kind}: {message}"
    assert "state" in message
    assert calls == [], f"qualcosa e' stato disegnato prima della validazione: {calls}"


def test_state_message_si_applica_anche_quando_lo_stato_viene_dalla_funzione():
    at = run_dash(
        ", state=pick, state_message='Fonte non raggiungibile.'", setup=picker("'error'")
    )
    shown = captions_in(at.get_by_key("ds-state-error-d__state"))
    assert any("Fonte non raggiungibile." in c for c in shown), shown
    assert not any(DEFAULT_ERROR_MESSAGE in c for c in shown), shown


def test_senza_state_message_con_la_funzione_vale_il_messaggio_di_default():
    at = run_dash(", state=pick", setup=picker("'error'"))
    shown = captions_in(at.get_by_key("ds-state-error-d__state"))
    assert any(DEFAULT_ERROR_MESSAGE in c for c in shown), shown


def test_state_message_con_la_funzione_va_nello_stato_partial():
    at = run_dash(
        ", state=pick, state_message='Mancano gli ultimi due giorni.'",
        setup=picker("'partial'"),
    )
    shown = captions_in(at.get_by_key("ds-state-partial-d__state"))
    assert any("Mancano gli ultimi due giorni." in c for c in shown), shown
