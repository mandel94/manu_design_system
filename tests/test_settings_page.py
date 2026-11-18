"""Test della pagina impostazioni (fase rossa, fetta 3c, giro 2).

Descrivono il comportamento voluto di `gallery/app_pages/settings.py`, terza
pagina della galleria: una pagina di impostazioni DI PROVA (nessun salvataggio
vero, dati solo in `st.session_state` tramite le chiavi dei widget) con tre
schede native: Profilo, Notifiche, Zona pericolosa.

Le pagine si provano con `AppTest.from_file` sul punto di ingresso e poi con
`switch_page`. Il contenuto di `st.dialog` non e' in `at.main`: i bottoni della
finestra di conferma si leggono con `at.button`. Il modulo `gallery.texts` si
importa dentro i test (non a livello di file) cosi' ogni test fallisce da solo
se la funzionalita' manca.
"""

import ast
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "gallery"
APP = GALLERY / "app.py"
PAGE_SETTINGS = GALLERY / "app_pages" / "settings.py"

ERROR_ICON = ":material/error:"

VALID_NAME = "Mario Rossi"
VALID_EMAIL = "mario.rossi@example.com"

# Chiavi dei testi che la pagina deve leggere con t(...).
REQUIRED_TEXT_KEYS = [
    "title.settings",
    "label.tab_profile",
    "label.tab_notifications",
    "label.tab_danger",
    "title.profile",
    "caption.profile",
    "label.name",
    "label.email",
    "placeholder.email",
    "label.language",
    "label.language_it",
    "label.language_en",
    "button.save_changes",
    "error.name_required",
    "error.email_invalid",
    "confirm.settings_saved",
    "title.notifications",
    "caption.notifications",
    "label.weekly_report",
    "label.data_alerts",
    "title.delete_account",
    "caption.delete_account",
    "button.delete_account",
    "title.delete_account_dialog",
    "body.delete_account_dialog",
    "button.cancel",
    "confirm.account_deleted",
]

# Regola (a): unici `st.<nome>(...)` ammessi nella pagina.
ALLOWED_ST_CALLS = {
    "tabs", "columns", "container", "title", "header", "subheader", "caption",
    "markdown", "write", "success", "toast", "divider", "empty", "rerun",
    "set_page_config",
}
FORBIDDEN_NATIVE_WIDGETS = [
    "button", "text_input", "text_area", "selectbox", "multiselect", "checkbox",
    "toggle", "radio", "slider", "select_slider", "number_input", "date_input",
    "time_input", "file_uploader", "form", "form_submit_button", "data_editor",
    "pills", "segmented_control", "menu_button", "popover", "dialog",
]

# Regola (d): moduli importabili dalla pagina.
ALLOWED_IMPORTS = {"streamlit", "re", "sys", "pathlib", "core", "gallery.texts"}

# Regola (e): pezzi del core che la pagina deve usare.
CORE_PIECES = ["button", "text_field", "select", "checkbox", "card", "confirm_dialog"]

# Regola (f): chiamate che mostrano testo e parole chiave che lo ricevono.
ST_TEXT_CALLS = {
    "title", "header", "subheader", "caption", "markdown", "write", "success",
    "toast", "tabs",
}
TEXT_KEYWORDS = {
    "label", "help", "placeholder", "error", "message", "trigger_label", "title",
    "description", "confirm_label", "cancel_label", "empty_message",
}
NON_TEXT_KEYWORDS = {"key", "variant"}

HEX_COLOR_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")


# --------------------------------------------------------------- helper


def texts_module():
    from gallery import texts

    return texts


def t(key):
    return texts_module().t(key)


def open_app():
    assert APP.is_file(), "manca gallery/app.py"
    at = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not at.exception, at.exception
    return at


def open_page(name):
    """Avvia l'app e passa alla pagina `app_pages/<name>.py`."""
    at = open_app()
    at.switch_page(f"app_pages/{name}.py").run()
    assert not at.exception, at.exception
    return at


def open_settings():
    return open_page("settings")


def captions(at):
    return [c.value for c in at.caption]


def error_captions(at):
    return [c for c in captions(at) if ERROR_ICON in c]


def has_error(at, text):
    """C'e' un caption di errore (con icona) che contiene `text`."""
    return any(text in c for c in error_captions(at))


def successes(at):
    return [s.value for s in at.success]


def fill_and_save(at, name, email):
    """Scrive nome e email e clicca Salva; restituisce `at` dopo l'ultimo run."""
    at.text_input(key="settings_name").input(name).run()
    assert not at.exception, at.exception
    at.text_input(key="settings_email").input(email).run()
    assert not at.exception, at.exception
    at.button(key="settings_save").click().run()
    assert not at.exception, at.exception
    return at


def button_keys(at):
    return [b.key for b in at.button if b.key]


def parse(path):
    assert path.is_file(), f"manca {path.relative_to(ROOT)}"
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def source(path):
    assert path.is_file(), f"manca {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def call_name(node):
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def st_calls(tree):
    """Chiamate del tipo `st.<nome>(...)`: lista di (nome, nodo)."""
    found = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "st"
        ):
            found.append((node.func.attr, node))
    return found


def is_t_call(node):
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "t"
    )


def literal_strings(node):
    """Stringhe letterali dentro `node`, senza entrare nelle chiamate a `t(...)`."""
    if is_t_call(node):
        return []
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    found = []
    for child in ast.iter_child_nodes(node):
        found.extend(literal_strings(child))
    return found


def text_arguments(call, skip_first_positional=False):
    """Argomenti che portano testo visibile: tutti tranne `key=` e `variant=`."""
    args = call.args[1:] if skip_first_positional else call.args
    nodes = list(args)
    nodes += [kw.value for kw in call.keywords if kw.arg not in NON_TEXT_KEYWORDS]
    return nodes


# ------------------------------------- 1. file e registrazione nella galleria


def test_il_file_della_pagina_impostazioni_esiste():
    assert PAGE_SETTINGS.is_file(), "manca gallery/app_pages/settings.py"


def test_app_registra_la_pagina_impostazioni_con_icona_e_in_terza_posizione():
    pages = [
        node
        for node in ast.walk(parse(APP))
        if isinstance(node, ast.Call) and call_name(node) == "Page"
    ]
    paths = [
        p.args[0].value
        for p in pages
        if p.args and isinstance(p.args[0], ast.Constant)
    ]
    assert "app_pages/settings.py" in paths, "gallery/app.py non registra app_pages/settings.py"
    # Le pagine aggiunte dopo (es. quella del kit dati) non spostano le prime tre.
    assert paths[:3] == ["app_pages/tokens.py", "app_pages/core.py", "app_pages/settings.py"]
    settings_page = pages[paths.index("app_pages/settings.py")]
    icons = [
        kw.value.value
        for kw in settings_page.keywords
        if kw.arg == "icon" and isinstance(kw.value, ast.Constant)
    ]
    assert icons == [":material/settings:"]


# ----------------------------------------- 2. apertura, titolo e schede


def test_la_pagina_impostazioni_si_apre_senza_eccezioni():
    at = open_settings()
    assert not at.exception


def test_la_pagina_ha_un_solo_titolo_che_viene_da_t():
    at = open_settings()
    assert [x.value for x in at.title] == [t("title.settings")]


def test_la_pagina_ha_tre_schede_con_le_etichette_attese_in_ordine():
    at = open_settings()
    assert [tab.label for tab in at.tabs] == [
        t("label.tab_profile"),
        t("label.tab_notifications"),
        t("label.tab_danger"),
    ]


def test_la_pagina_ha_le_card_delle_tre_schede():
    at = open_settings()
    keys = {n.key for n in at.main if isinstance(getattr(n, "key", None), str)}
    for card_key in ("settings_profile", "settings_notifications", "settings_danger"):
        assert f"ds-card-{card_key}" in keys, f"manca la card {card_key}"
    subheaders = [s.value for s in at.subheader]
    for title_key in ("title.profile", "title.notifications", "title.delete_account"):
        assert t(title_key) in subheaders, f"manca il titolo di card {title_key}"
    for caption_key in ("caption.profile", "caption.notifications", "caption.delete_account"):
        assert t(caption_key) in captions(at), f"manca la descrizione {caption_key}"


# ------------------------------------------- scheda Profilo: campi e select


def test_i_campi_del_profilo_hanno_etichette_e_valori_iniziali_vuoti():
    at = open_settings()
    assert at.text_input(key="settings_name").label == t("label.name")
    assert at.text_input(key="settings_name").value == ""
    assert at.text_input(key="settings_email").label == t("label.email")
    assert at.text_input(key="settings_email").value == ""


def test_i_campi_hanno_un_segnaposto_letto_da_t():
    texts = texts_module()
    at = open_settings()
    assert at.text_input(key="settings_email").placeholder == t("placeholder.email")
    name_placeholder = at.text_input(key="settings_name").placeholder
    assert name_placeholder, "il campo nome non ha un segnaposto"
    assert name_placeholder in texts.TEXTS.values(), "il segnaposto del nome non viene da t(...)"


def test_il_bottone_salva_e_primary_con_l_etichetta_attesa():
    at = open_settings()
    save = at.button(key="settings_save")
    assert save.label == t("button.save_changes")
    assert save.proto.type == "primary"


# ---------------------------------------- 3. primo caricamento senza errori


def test_al_primo_caricamento_non_ci_sono_errori_ne_successo():
    at = open_settings()
    assert not error_captions(at), error_captions(at)
    assert not successes(at), successes(at)


# ----------------------------------------------- 4. salva con campi vuoti


def test_salva_con_campi_vuoti_mostra_entrambi_gli_errori_e_nessun_successo():
    at = open_settings()
    at.button(key="settings_save").click().run()
    assert not at.exception, at.exception
    assert has_error(at, t("error.name_required")), captions(at)
    assert has_error(at, t("error.email_invalid")), captions(at)
    assert not successes(at), successes(at)


def test_gli_errori_compaiono_nei_contenitori_dei_campi_interessati():
    at = open_settings()
    at.button(key="settings_save").click().run()
    keys = {n.key for n in at.main if isinstance(getattr(n, "key", None), str)}
    assert "ds-error-settings_name" in keys
    assert "ds-error-settings_email" in keys


# ------------------------------------------- 5. nome valido, email diversa


@pytest.mark.parametrize("email", ["abc", "a@b", "a b@c.it"])
def test_email_invalida_con_nome_valido_mostra_solo_l_errore_email(email):
    at = fill_and_save(open_settings(), VALID_NAME, email)
    assert has_error(at, t("error.email_invalid")), captions(at)
    assert not has_error(at, t("error.name_required")), captions(at)
    assert not successes(at), successes(at)


def test_nome_ed_email_validi_mostrano_la_conferma_e_nessun_errore():
    at = fill_and_save(open_settings(), VALID_NAME, VALID_EMAIL)
    assert any(t("confirm.settings_saved") in s for s in successes(at)), successes(at)
    assert not error_captions(at), error_captions(at)


def test_email_valida_con_nome_vuoto_mostra_solo_l_errore_del_nome():
    at = fill_and_save(open_settings(), "", VALID_EMAIL)
    assert has_error(at, t("error.name_required")), captions(at)
    assert not has_error(at, t("error.email_invalid")), captions(at)
    assert not successes(at), successes(at)


# ---------------------------------------------- 6. nome di soli spazi


def test_il_nome_di_soli_spazi_conta_come_vuoto():
    at = fill_and_save(open_settings(), "   ", VALID_EMAIL)
    assert has_error(at, t("error.name_required")), captions(at)
    assert not successes(at), successes(at)


# ------------------------------------------------------- 7. select lingua


def test_la_lingua_ha_due_opzioni_e_la_prima_e_selezionata():
    at = open_settings()
    language = at.selectbox(key="settings_language")
    assert language.label == t("label.language")
    assert list(language.options) == [t("label.language_it"), t("label.language_en")]
    assert language.index == 0
    assert language.value == t("label.language_it")


def test_la_lingua_si_puo_cambiare_e_il_valore_resta():
    at = open_settings()
    at.selectbox(key="settings_language").select(t("label.language_en")).run()
    assert not at.exception, at.exception
    assert at.selectbox(key="settings_language").value == t("label.language_en")


# --------------------------------------------------------- 8. notifiche


def test_le_notifiche_hanno_le_etichette_e_i_valori_iniziali_attesi():
    at = open_settings()
    weekly = at.checkbox(key="settings_weekly")
    alerts = at.checkbox(key="settings_alerts")
    assert weekly.label == t("label.weekly_report")
    assert alerts.label == t("label.data_alerts")
    assert weekly.value is True
    assert alerts.value is False


def test_le_notifiche_si_possono_cambiare_e_il_valore_resta_dopo_il_run():
    at = open_settings()
    at.checkbox(key="settings_weekly").uncheck().run()
    assert not at.exception, at.exception
    at.checkbox(key="settings_alerts").check().run()
    assert not at.exception, at.exception
    assert at.checkbox(key="settings_weekly").value is False
    assert at.checkbox(key="settings_alerts").value is True
    at.run()
    assert at.checkbox(key="settings_weekly").value is False
    assert at.checkbox(key="settings_alerts").value is True


# --------------------------------------------------------- 9. eliminazione


def test_eliminazione_senza_click_il_dialogo_non_e_aperto():
    at = open_settings()
    keys = button_keys(at)
    assert "settings_delete" in keys, "manca il bottone settings_delete"
    assert "settings_delete__confirm" not in keys
    assert "settings_delete__cancel" not in keys
    assert not successes(at), successes(at)


def test_il_trigger_di_eliminazione_ha_l_etichetta_attesa():
    at = open_settings()
    assert at.button(key="settings_delete").label == t("button.delete_account")


def test_click_su_elimina_apre_il_dialogo_con_conferma_e_annulla():
    at = open_settings()
    at.button(key="settings_delete").click().run()
    assert not at.exception, at.exception
    keys = button_keys(at)
    assert "settings_delete__confirm" in keys
    assert "settings_delete__cancel" in keys
    assert at.button(key="settings_delete__confirm").label == t("button.delete_account")
    assert at.button(key="settings_delete__cancel").label == t("button.cancel")
    assert not successes(at), successes(at)


def test_confermare_l_eliminazione_mostra_il_successo_e_chiude_il_dialogo():
    at = open_settings()
    at.button(key="settings_delete").click().run()
    at.button(key="settings_delete__confirm").click().run()
    assert not at.exception, at.exception
    assert any(t("confirm.account_deleted") in s for s in successes(at)), successes(at)
    keys = button_keys(at)
    assert "settings_delete__confirm" not in keys
    assert "settings_delete__cancel" not in keys


def test_annullare_l_eliminazione_non_mostra_successo_e_chiude_il_dialogo():
    at = open_settings()
    at.button(key="settings_delete").click().run()
    at.button(key="settings_delete__cancel").click().run()
    assert not at.exception, at.exception
    assert not successes(at), successes(at)
    keys = button_keys(at)
    assert "settings_delete__confirm" not in keys
    assert "settings_delete__cancel" not in keys


# ------------------------------------------------ 10. chiavi dei testi


@pytest.mark.parametrize("key", REQUIRED_TEXT_KEYS)
def test_la_chiave_dei_testi_esiste(key):
    texts = texts_module()
    assert key in texts.TEXTS, f"manca {key!r} in gallery/texts.py"
    assert texts.TEXTS[key].strip()


# ---------------------------------------------- 11. regole statiche (ast)


def test_regola_a_solo_chiamate_st_consentite():
    offenders = sorted(
        {name for name, _ in st_calls(parse(PAGE_SETTINGS)) if name not in ALLOWED_ST_CALLS}
    )
    assert not offenders, f"chiamate st.* non consentite: {offenders}"


@pytest.mark.parametrize("widget", FORBIDDEN_NATIVE_WIDGETS)
def test_regola_a_nessun_widget_nativo(widget):
    used = [name for name, _ in st_calls(parse(PAGE_SETTINGS))]
    assert widget not in used, f"la pagina usa st.{widget}: usa i pezzi del core"


def test_regola_b_nessun_html_e_nessun_unsafe_allow_html():
    tree = parse(PAGE_SETTINGS)
    assert "html" not in [name for name, _ in st_calls(tree)], "st.html non ammesso"
    keywords = [
        kw.arg
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        for kw in node.keywords
    ]
    assert "unsafe_allow_html" not in keywords
    assert "unsafe_allow_html" not in source(PAGE_SETTINGS)


def test_regola_c_nessun_colore_esadecimale_e_nessuna_misura_in_px():
    text = source(PAGE_SETTINGS)
    assert not HEX_COLOR_RE.findall(text), HEX_COLOR_RE.findall(text)
    assert not PX_RE.search(text), PX_RE.search(text).group(0)


def test_regola_d_importazioni_solo_dalla_lista_consentita():
    imported = []
    for node in ast.walk(parse(PAGE_SETTINGS)):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append("." * node.level + (node.module or ""))
    offenders = [name for name in imported if name not in ALLOWED_IMPORTS]
    assert not offenders, f"importazioni non consentite: {offenders}"


@pytest.mark.parametrize("piece", CORE_PIECES)
def test_regola_e_la_pagina_usa_ogni_pezzo_del_core(piece):
    names = [
        call_name(n) for n in ast.walk(parse(PAGE_SETTINGS)) if isinstance(n, ast.Call)
    ]
    assert piece in names, f"la pagina impostazioni non usa {piece}"


def test_regola_f_nessuna_stringa_letterale_come_testo_visibile():
    tree = parse(PAGE_SETTINGS)
    offenders = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = call_name(node)
        is_st = (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "st"
        )
        if is_st and name in ST_TEXT_CALLS:
            arguments = text_arguments(node)
        elif not is_st and name in set(CORE_PIECES):
            # confirm_dialog: il primo argomento posizionale e' la chiave.
            arguments = text_arguments(node, skip_first_positional=name == "confirm_dialog")
        else:
            continue
        for argument in arguments:
            for value in literal_strings(argument):
                offenders.append((node.lineno, name, value))
    assert not offenders, f"testi letterali invece di t(...): {offenders}"
    # La pagina deve davvero leggere i testi con t(...).
    assert any(is_t_call(n) for n in ast.walk(tree)), "la pagina non chiama t(...)"
