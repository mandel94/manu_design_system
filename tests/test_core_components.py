"""Test dei pezzi del core (fase rossa, fetta 3b).

Descrivono il comportamento voluto di `core/` (pacchetto, `core/styles.py`).
Si usa `AppTest.from_string`: ogni script importa `streamlit` e `core` da se'.
I valori restituiti dai pezzi si leggono con `st.text("RESULT=<repr>")`.
Il modulo `core` viene importato dentro gli script e dentro i test (non a
livello di file) cosi' ogni test fallisce da solo se la funzionalita' manca.
"""

import re
import textwrap

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.errors import AppTestError

ELLIPSIS = "…"
LOADING = f"Caricamento{ELLIPSIS}"
EMPTY = "Nessuna opzione disponibile"
ERROR_ICON = ":material/error:"
HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
PX_RE = re.compile(r"\d+(\.\d+)?px")
VAR_DECL_RE = re.compile(r"--ds-[\w-]+\s*:\s*[^;}]*;?")


# --------------------------------------------------------------- helper


def run(body):
    """Esegue uno script di prova con gli import di rito e lo restituisce."""
    script = "import streamlit as st\nimport core\n" + textwrap.dedent(body)
    return AppTest.from_string(script, default_timeout=15).run()


def result(at):
    """Valore (repr) scritto dallo script con `st.text("RESULT=...")`."""
    vals = [t.value for t in at.text if t.value.startswith("RESULT=")]
    assert len(vals) == 1, f"attesa una riga RESULT=, trovate {vals}"
    return vals[0][len("RESULT="):]


def has_key(at, key):
    """Vero se nell'albero esiste un elemento/contenitore con questa chiave."""
    try:
        at.get_by_key(key)
    except KeyError:
        return False
    return True


def captions(at):
    return [c.value for c in at.caption]


def error_captions(at, message):
    """Caption che contengono il messaggio di errore e l'icona."""
    return [c for c in captions(at) if message in c and ERROR_ICON in c]


# ------------------------------------------------------------- 1. button


@pytest.mark.parametrize("variant", ["primary", "secondary", "tertiary", "danger"])
def test_button_ogni_variante_si_renderizza_senza_eccezioni(variant):
    at = run(f"""
        clicked = core.button("Salva", key="b", variant="{variant}")
        st.text(f"RESULT={{clicked!r}}")
    """)
    assert not at.exception
    assert at.button(key="b").label == "Salva"
    assert result(at) == "False"


def test_button_variante_di_default_e_primary():
    at = run("""
        core.button("Salva", key="b")
    """)
    assert not at.exception
    assert at.button(key="b").proto.type == "primary"


@pytest.mark.parametrize("variant", ["primary", "secondary", "tertiary"])
def test_button_varianti_mappano_sul_type_di_streamlit(variant):
    at = run(f"""
        core.button("Salva", key="b", variant="{variant}")
    """)
    assert not at.exception
    assert at.button(key="b").proto.type == variant


def test_button_danger_e_un_secondary_in_un_contenitore_dedicato():
    at = run("""
        core.button("Elimina", key="b", variant="danger")
    """)
    assert not at.exception
    assert at.button(key="b").proto.type == "secondary"
    assert has_key(at, "ds-danger-b")


def test_button_non_danger_non_crea_il_contenitore_danger():
    at = run("""
        core.button("Salva", key="b", variant="secondary")
    """)
    assert not at.exception
    assert at.button(key="b").label == "Salva"
    assert not has_key(at, "ds-danger-b")


def test_button_variante_non_valida_solleva_value_error():
    at = run("""
        try:
            core.button("Salva", key="b", variant="arcobaleno")
        except ValueError:
            st.text("RESULT='ValueError'")
    """)
    assert not at.exception
    assert result(at) == "'ValueError'"


@pytest.mark.parametrize("flag", ["disabled", "loading"])
def test_button_disattivato_o_in_caricamento_non_accetta_click(flag):
    at = run(f"""
        clicked = core.button("Salva", key="b", {flag}=True)
        st.text(f"RESULT={{clicked!r}}")
    """)
    assert not at.exception
    button = at.button(key="b")
    assert button.disabled
    assert result(at) == "False"
    with pytest.raises(AppTestError):
        button.click()


def test_button_in_caricamento_mostra_un_icona():
    at = run("""
        core.button("Salva", key="b", loading=True)
    """)
    assert not at.exception
    assert at.button(key="b").proto.icon, "nessuna icona di avanzamento"


def test_button_attivo_non_e_disattivato():
    at = run("""
        core.button("Salva", key="b")
    """)
    assert not at.exception
    assert not at.button(key="b").disabled


def test_button_click_restituisce_true_solo_nel_run_del_click():
    at = run("""
        clicked = core.button("Salva", key="b")
        st.text(f"RESULT={clicked!r}")
    """)
    assert result(at) == "False"
    at.button(key="b").click().run()
    assert result(at) == "True"
    at.run()
    assert result(at) == "False"


def test_button_click_su_danger_restituisce_true():
    at = run("""
        clicked = core.button("Elimina", key="b", variant="danger")
        st.text(f"RESULT={clicked!r}")
    """)
    at.button(key="b").click().run()
    assert not at.exception
    assert result(at) == "True"


def test_button_icona_e_help_passano_a_streamlit():
    at = run("""
        core.button("Salva", key="b", icon=":material/save:", help="Salva la bozza")
    """)
    assert not at.exception
    button = at.button(key="b")
    assert button.proto.icon == ":material/save:"
    assert button.help == "Salva la bozza"


def test_button_on_click_viene_chiamato():
    at = run("""
        def fatto():
            st.session_state["fatto"] = True

        core.button("Salva", key="b", on_click=fatto)
    """)
    at.button(key="b").click().run()
    assert not at.exception
    assert at.session_state["fatto"] is True


# ---------------------------------------------------------- 2. text_field


def test_text_field_restituisce_il_valore_iniziale():
    at = run("""
        v = core.text_field("Nome", key="n", value="Ada")
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    assert at.text_input(key="n").label == "Nome"
    assert result(at) == "'Ada'"


def test_text_field_restituisce_stringa_vuota_se_vuoto():
    at = run("""
        v = core.text_field("Nome", key="n")
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    assert result(at) == "''"


def test_text_field_restituisce_il_testo_digitato():
    at = run("""
        v = core.text_field("Nome", key="n")
        st.text(f"RESULT={v!r}")
    """)
    at.text_input(key="n").input("Grace").run()
    assert not at.exception
    assert result(at) == "'Grace'"


def test_text_field_con_errore_mostra_testo_e_icona_e_resta_attivo():
    at = run("""
        core.text_field("Nome", key="n", error="Campo obbligatorio")
    """)
    assert not at.exception
    assert error_captions(at, "Campo obbligatorio"), captions(at)
    assert not at.text_input(key="n").disabled
    assert has_key(at, "ds-error-n")
    assert not has_key(at, "ds-field-n")


def test_text_field_senza_errore_nessun_caption_di_errore():
    at = run("""
        core.text_field("Nome", key="n")
    """)
    assert not at.exception
    assert not [c for c in captions(at) if ERROR_ICON in c]
    assert has_key(at, "ds-field-n")
    assert not has_key(at, "ds-error-n")


def test_text_field_errore_vuoto_conta_come_nessun_errore():
    at = run("""
        core.text_field("Nome", key="n", error="")
    """)
    assert not at.exception
    assert has_key(at, "ds-field-n")
    assert not has_key(at, "ds-error-n")
    assert not [c for c in captions(at) if ERROR_ICON in c]


def test_text_field_in_caricamento_e_disattivato_con_placeholder():
    at = run("""
        v = core.text_field("Nome", key="n", loading=True)
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    field = at.text_input(key="n")
    assert field.disabled
    assert field.placeholder == LOADING
    assert result(at) == "''"


def test_text_field_disabled_e_disattivato():
    at = run("""
        core.text_field("Nome", key="n", value="Ada", disabled=True)
    """)
    assert not at.exception
    assert at.text_input(key="n").disabled


def test_text_field_placeholder_passa_al_campo():
    at = run("""
        core.text_field("Nome", key="n", placeholder="Es. Ada")
    """)
    assert not at.exception
    assert at.text_input(key="n").placeholder == "Es. Ada"


def test_text_field_accetta_required_e_max_chars():
    at = run("""
        core.text_field("Nome", key="n", required=True, max_chars=5, help="Aiuto")
    """)
    assert not at.exception
    field = at.text_input(key="n")
    assert field.max_chars == 5
    assert not field.disabled


# -------------------------------------------------------------- 3. select


def test_select_restituisce_l_opzione_scelta():
    at = run("""
        v = core.select("Colore", ["rosso", "verde", "blu"], key="s")
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    assert result(at) == "'rosso'"
    at.selectbox(key="s").select("blu").run()
    assert not at.exception
    assert result(at) == "'blu'"


def test_select_rispetta_index():
    at = run("""
        v = core.select("Colore", ["rosso", "verde", "blu"], key="s", index=1)
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    assert result(at) == "'verde'"


def test_select_rispetta_format_func():
    at = run("""
        core.select("Colore", ["a", "b"], key="s", format_func=str.upper)
    """)
    assert not at.exception
    assert at.selectbox(key="s").options == ["A", "B"]


def test_select_senza_opzioni_e_disattivato_con_messaggio_e_restituisce_none():
    at = run("""
        v = core.select("Colore", [], key="s")
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    box = at.selectbox(key="s")
    assert box.disabled
    assert box.proto.placeholder == EMPTY
    assert result(at) == "None"


def test_select_senza_opzioni_usa_empty_message_personalizzato():
    at = run("""
        core.select("Colore", [], key="s", empty_message="Niente da scegliere")
    """)
    assert not at.exception
    assert at.selectbox(key="s").proto.placeholder == "Niente da scegliere"


def test_select_in_caricamento_e_disattivato_e_restituisce_none():
    at = run("""
        v = core.select("Colore", ["rosso", "verde"], key="s", loading=True)
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    box = at.selectbox(key="s")
    assert box.disabled
    assert box.proto.placeholder == LOADING
    assert result(at) == "None"


def test_select_disabled_e_disattivato():
    at = run("""
        core.select("Colore", ["rosso", "verde"], key="s", disabled=True)
    """)
    assert not at.exception
    assert at.selectbox(key="s").disabled


def test_select_attivo_non_e_disattivato():
    at = run("""
        core.select("Colore", ["rosso", "verde"], key="s")
    """)
    assert not at.exception
    assert not at.selectbox(key="s").disabled


def test_select_con_errore_mostra_testo_e_icona_e_resta_attivo():
    at = run("""
        core.select("Colore", ["rosso", "verde"], key="s", error="Scegli un colore")
    """)
    assert not at.exception
    assert error_captions(at, "Scegli un colore"), captions(at)
    assert not at.selectbox(key="s").disabled
    assert has_key(at, "ds-error-s")
    assert not has_key(at, "ds-field-s")


def test_select_senza_errore_usa_il_contenitore_field():
    at = run("""
        core.select("Colore", ["rosso", "verde"], key="s")
    """)
    assert not at.exception
    assert not [c for c in captions(at) if ERROR_ICON in c]
    assert has_key(at, "ds-field-s")
    assert not has_key(at, "ds-error-s")


# ------------------------------------------------------------ 4. checkbox


def test_checkbox_restituisce_false_di_default():
    at = run("""
        v = core.checkbox("Accetto", key="c")
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    assert at.checkbox(key="c").label == "Accetto"
    assert result(at) == "False"


def test_checkbox_restituisce_lo_stato_dopo_il_check():
    at = run("""
        v = core.checkbox("Accetto", key="c")
        st.text(f"RESULT={v!r}")
    """)
    at.checkbox(key="c").check().run()
    assert not at.exception
    assert result(at) == "True"
    at.checkbox(key="c").uncheck().run()
    assert result(at) == "False"


def test_checkbox_rispetta_il_valore_iniziale():
    at = run("""
        v = core.checkbox("Accetto", key="c", value=True)
        st.text(f"RESULT={v!r}")
    """)
    assert not at.exception
    assert result(at) == "True"


def test_checkbox_con_errore_mostra_testo_e_icona():
    at = run("""
        core.checkbox("Accetto", key="c", error="Devi accettare")
    """)
    assert not at.exception
    assert error_captions(at, "Devi accettare"), captions(at)
    assert not at.checkbox(key="c").disabled
    assert has_key(at, "ds-error-c")


def test_checkbox_senza_errore_nessun_caption_di_errore():
    at = run("""
        core.checkbox("Accetto", key="c")
    """)
    assert not at.exception
    assert not [c for c in captions(at) if ERROR_ICON in c]
    assert has_key(at, "ds-field-c")
    assert not has_key(at, "ds-error-c")


def test_checkbox_disabled_non_accetta_interazioni():
    at = run("""
        core.checkbox("Accetto", key="c", disabled=True)
    """)
    assert not at.exception
    box = at.checkbox(key="c")
    assert box.disabled
    with pytest.raises(AppTestError):
        box.check()


# ---------------------------------------------------------------- 5. card


def test_card_mostra_titolo_descrizione_e_contenuto_dentro_il_contenitore():
    at = run("""
        with core.card(key="c1", title="Titolo", description="Una descrizione"):
            st.text_input("Dentro", key="dentro")
        st.text_input("Fuori", key="fuori")
    """)
    assert not at.exception
    assert [s.value for s in at.subheader] == ["Titolo"]
    assert captions(at) == ["Una descrizione"]
    assert at.text_input(key="dentro").label == "Dentro"
    card = at.get_by_key("ds-card-c1")
    inside = {getattr(n, "key", None) for n in card}
    assert "dentro" in inside
    assert "fuori" not in inside


def test_card_solo_titolo_non_mostra_caption():
    at = run("""
        with core.card(key="c1", title="Titolo"):
            st.text_input("Dentro", key="dentro")
    """)
    assert not at.exception
    assert [s.value for s in at.subheader] == ["Titolo"]
    assert captions(at) == []


def test_card_senza_titolo_ne_descrizione_non_mostra_testi():
    at = run("""
        with core.card(key="c1"):
            st.text_input("Dentro", key="dentro")
    """)
    assert not at.exception
    assert len(at.subheader) == 0
    assert len(at.caption) == 0
    assert has_key(at, "ds-card-c1")
    assert at.text_input(key="dentro").label == "Dentro"


# ------------------------------------------------------ 6. confirm_dialog

DIALOG_SCRIPT = """
    ok = core.confirm_dialog(
        "d",
        trigger_label="Elimina",
        title="Eliminare?",
        message="Sei sicuro di voler procedere?",
        destructive={destructive},
    )
    st.text(f"RESULT={{ok!r}}")
"""


def dialog(destructive=False):
    return run(DIALOG_SCRIPT.format(destructive=destructive))


def flag_off(at):
    return "d__open" not in at.session_state or not at.session_state["d__open"]


def test_dialog_senza_click_restituisce_false_e_non_e_aperto():
    at = dialog()
    assert not at.exception
    assert at.button(key="d").label == "Elimina"
    assert result(at) == "False"
    assert not has_key(at, "d__confirm")
    assert not has_key(at, "d__cancel")


def test_dialog_click_sul_trigger_apre_il_dialog():
    at = dialog()
    at.button(key="d").click().run()
    assert not at.exception
    assert at.session_state["d__open"] is True
    assert at.button(key="d__confirm").label == "Conferma"
    assert at.button(key="d__cancel").label == "Annulla"
    assert result(at) == "False"


def test_dialog_mostra_il_messaggio():
    at = dialog()
    at.button(key="d").click().run()
    assert not at.exception
    assert any("Sei sicuro di voler procedere?" in m.value for m in at.markdown)


def test_dialog_resta_aperto_nei_run_successivi_senza_azioni():
    at = dialog()
    at.button(key="d").click().run()
    at.run()
    assert not at.exception
    assert has_key(at, "d__confirm")
    assert has_key(at, "d__cancel")
    assert result(at) == "False"


def test_dialog_conferma_restituisce_true_una_sola_volta():
    at = dialog()
    at.button(key="d").click().run()
    at.button(key="d__confirm").click().run()
    assert not at.exception
    assert result(at) == "True"
    assert flag_off(at)
    assert not has_key(at, "d__confirm")
    at.run()
    assert not at.exception
    assert result(at) == "False"
    assert not has_key(at, "d__confirm")


def test_dialog_annulla_restituisce_sempre_false_e_chiude():
    at = dialog()
    at.button(key="d").click().run()
    at.button(key="d__cancel").click().run()
    assert not at.exception
    assert result(at) == "False"
    assert flag_off(at)
    assert not has_key(at, "d__confirm")
    assert not has_key(at, "d__cancel")
    at.run()
    assert result(at) == "False"


def test_dialog_etichette_personalizzate():
    at = run("""
        core.confirm_dialog(
            "d",
            trigger_label="Rimuovi",
            title="T",
            message="M",
            confirm_label="Si', rimuovi",
            cancel_label="No, torna indietro",
        )
    """)
    at.button(key="d").click().run()
    assert not at.exception
    assert at.button(key="d").label == "Rimuovi"
    assert at.button(key="d__confirm").label == "Si', rimuovi"
    assert at.button(key="d__cancel").label == "No, torna indietro"


def test_dialog_non_distruttivo_usa_varianti_secondary_primary_secondary():
    at = dialog(destructive=False)
    at.button(key="d").click().run()
    assert not at.exception
    assert at.button(key="d").proto.type == "secondary"
    assert at.button(key="d__confirm").proto.type == "primary"
    assert at.button(key="d__cancel").proto.type == "secondary"
    assert not has_key(at, "ds-danger-d")
    assert not has_key(at, "ds-danger-d__confirm")


def test_dialog_distruttivo_si_renderizza_e_usa_la_variante_danger():
    at = dialog(destructive=True)
    assert not at.exception
    assert has_key(at, "ds-danger-d")
    at.button(key="d").click().run()
    assert not at.exception
    assert has_key(at, "ds-danger-d__confirm")
    assert not has_key(at, "ds-danger-d__cancel")
    at.button(key="d__confirm").click().run()
    assert not at.exception
    assert result(at) == "True"


# --------------------------------------------------------- 7. use_tokens


def style_blocks(at):
    return [h.value for h in at.html if "<style" in h.value]


def test_use_tokens_inietta_un_blocco_style_con_le_variabili():
    at = run("""
        core.use_tokens()
    """)
    assert not at.exception
    blocks = style_blocks(at)
    assert blocks, "nessun st.html con <style>"
    assert any("--ds-color-background-page" in b for b in blocks)


def test_use_tokens_chiamato_due_volte_inietta_una_sola_volta():
    at = run("""
        core.use_tokens()
        core.use_tokens()
    """)
    assert not at.exception
    assert len(style_blocks(at)) == 1


def test_use_tokens_inietta_una_volta_anche_a_ogni_nuovo_run():
    at = run("""
        core.use_tokens()
    """)
    at.run()
    assert not at.exception
    assert len(style_blocks(at)) == 1


# ------------------------------------------- 8. build_css (core/styles.py)


def build_css():
    import core.styles

    return core.styles.build_css()


def rules_only(css):
    """Toglie le dichiarazioni di variabili `--ds-...: valore;` dal CSS."""
    return VAR_DECL_RE.sub("", css)


def test_build_css_restituisce_una_stringa_con_variabili_e_selettori():
    css = build_css()
    assert isinstance(css, str)
    assert "--ds-color-status-error" in css
    assert "--ds-color-background-page" in css
    assert "st-key-ds-danger" in css
    assert "st-key-ds-error" in css


def test_build_css_ha_le_variabili_con_i_valori_dei_token():
    from tools import build_tokens as bt

    flat = bt.resolve(bt.load_tokens(), "light", "comfortable")
    expected = flat["semantic.color.background.page"].lower()
    css = build_css()
    m = re.search(r"--ds-color-background-page\s*:\s*([^;]+);", css)
    assert m, "variabile --ds-color-background-page non dichiarata"
    assert m.group(1).strip().lower() == expected


def test_build_css_non_richiede_tokens_dist(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # cartella senza tokens/dist
    assert not (tmp_path / "tokens" / "dist").exists()
    css = build_css()
    assert "--ds-color-background-page" in css


def test_build_css_le_regole_non_hanno_esadecimali_ne_pixel():
    rules = rules_only(build_css())
    assert "st-key-ds-danger" in rules, "regole dei pezzi assenti"
    assert not HEX_RE.findall(rules), HEX_RE.findall(rules)
    assert not PX_RE.search(rules), PX_RE.search(rules)


def test_build_css_le_regole_usano_le_variabili_dei_token():
    rules = rules_only(build_css())
    assert "var(--ds-color-status-error)" in rules


def test_build_css_non_usa_selettori_privati_di_streamlit():
    css = build_css()
    assert "st-key-ds-danger" in css, "regole dei pezzi assenti"
    assert "data-testid" not in css
    assert "emotion" not in css
    assert not re.search(r"\.st[A-Z]", css), "classe privata tipo .stButton"
