"""Test della galleria navigabile (fase rossa, fetta 3c, giro 1).

Descrivono il comportamento voluto di `gallery/`:
- `gallery/app.py` e' il punto di ingresso (`st.navigation` con le pagine
  `app_pages/tokens.py` e `app_pages/core.py`; `settings.py` arrivera' dopo e
  qui non e' ne' richiesto ne' vietato);
- i testi visibili stanno in `gallery/texts.py` e si leggono con `t(...)`;
- `RULES.md` ha la regola 22 sul registro; `README.md` indica il nuovo avvio.

Le pagine si provano con `AppTest.from_file` sul punto di ingresso e poi con
`switch_page`: il percorso e' relativo alla cartella di `app.py`
("app_pages/core.py"). Il modulo `gallery.texts` si importa dentro i test (non
a livello di file) cosi' ogni test fallisce da solo se la funzionalita' manca.
"""

import ast
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
GALLERY = ROOT / "gallery"
APP = GALLERY / "app.py"
PAGES = GALLERY / "app_pages"
PAGE_TOKENS = PAGES / "tokens.py"
PAGE_CORE = PAGES / "core.py"
TEXTS_PY = GALLERY / "texts.py"
OLD_PAGE = GALLERY / "tokens_page.py"

ERROR_ICON = ":material/error:"
APOSTROPHE_RE = re.compile(r"[A-Za-zàèéìòù]'(?=\s|$|[.,;:!?])")
# Testo visibile passato come primo argomento (o per nome) a questi pezzi.
HEADING_CALLS = {"title", "header", "subheader", "caption"}
LABEL_CALLS = {"button", "text_field", "select", "checkbox"}
TEXT_KEYWORDS = {
    "label", "help", "placeholder", "error", "title", "description",
    "message", "trigger_label", "confirm_label", "cancel_label", "empty_message",
}


# --------------------------------------------------------------- helper


def parse(path):
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def call_name(node):
    """Nome (ultimo pezzo) della funzione chiamata: `st.title` -> 'title'."""
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def called_names(path):
    return [call_name(n) for n in ast.walk(parse(path)) if isinstance(n, ast.Call)]


def string_constants(path):
    return [
        n.value
        for n in ast.walk(parse(path))
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    ]


def gallery_python_files():
    return sorted(p for p in GALLERY.rglob("*.py") if "__pycache__" not in p.parts)


def texts_module():
    from gallery import texts

    return texts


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


def nodes(at):
    """Tutti i nodi (elementi e contenitori) del corpo principale."""
    return list(at.main)


def keys(at):
    return [n.key for n in nodes(at) if isinstance(getattr(n, "key", None), str)]


def keys_with_prefix(at, prefix):
    return [k[len(prefix):] for k in keys(at) if k.startswith(prefix)]


def captions(at):
    return [c.value for c in at.caption]


# -------------------------------------------------- 1. file e struttura


@pytest.mark.parametrize("path", [APP, PAGE_TOKENS, PAGE_CORE, TEXTS_PY], ids=lambda p: p.name)
def test_i_file_della_galleria_esistono(path):
    assert path.is_file(), f"manca {path.relative_to(ROOT)}"


def test_il_vecchio_tokens_page_non_esiste_piu():
    assert not OLD_PAGE.exists(), "gallery/tokens_page.py va spostato in app_pages/tokens.py"


# ----------------------------------------------- 2. esecuzione con AppTest


def test_app_si_avvia_senza_eccezioni():
    at = open_app()
    assert not at.exception


@pytest.mark.parametrize("name", ["core", "tokens"])
def test_ogni_pagina_si_renderizza_senza_eccezioni(name):
    at = open_page(name)
    assert not at.exception


# ------------------------------------------------ 3. analisi statica (ast)


@pytest.mark.parametrize("name", ["set_page_config", "use_tokens", "navigation"])
def test_app_chiama_le_funzioni_di_ingresso(name):
    assert APP.is_file(), "manca gallery/app.py"
    assert name in called_names(APP), f"gallery/app.py non chiama {name}"


def test_app_chiama_set_page_config_una_sola_volta():
    assert APP.is_file(), "manca gallery/app.py"
    assert called_names(APP).count("set_page_config") == 1


def test_le_pagine_non_chiamano_set_page_config():
    pages = sorted(PAGES.glob("*.py")) if PAGES.is_dir() else []
    assert PAGE_TOKENS in pages and PAGE_CORE in pages, "mancano le pagine in app_pages/"
    for page in pages:
        assert "set_page_config" not in called_names(page), page.name


def test_le_pagine_leggono_i_testi_con_t():
    """Titoli e etichette non sono stringhe letterali: arrivano da `t(...)`."""
    for page in (PAGE_TOKENS, PAGE_CORE):
        assert page.is_file(), f"manca {page.relative_to(ROOT)}"
        offenders = []
        for node in ast.walk(parse(page)):
            if not isinstance(node, ast.Call):
                continue
            name = call_name(node)
            first = node.args[0] if node.args else None
            literal_first = isinstance(first, ast.Constant) and isinstance(first.value, str)
            if name in HEADING_CALLS | LABEL_CALLS and literal_first:
                offenders.append((node.lineno, name, first.value))
            for kw in node.keywords:
                is_text = isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str)
                if kw.arg in TEXT_KEYWORDS and is_text:
                    offenders.append((node.lineno, f"{name}({kw.arg}=)", kw.value.value))
        assert not offenders, f"{page.name}: testi letterali invece di t(...): {offenders}"
        assert "t" in called_names(page), f"{page.name} non chiama t(...)"


@pytest.mark.parametrize(
    "piece", ["button", "text_field", "select", "checkbox", "card", "confirm_dialog"]
)
def test_la_pagina_core_usa_ogni_pezzo_del_core(piece):
    assert PAGE_CORE.is_file(), "manca gallery/app_pages/core.py"
    assert piece in called_names(PAGE_CORE), f"la pagina core non mostra {piece}"


# ---------------------------------------- 4. contenuto della pagina core


def test_pagina_core_ha_un_bottone_per_ogni_variante():
    at = open_page("core")
    danger_keys = set(keys_with_prefix(at, "ds-danger-"))
    buttons = list(at.button)
    types = [b.proto.type for b in buttons]
    assert "primary" in types, "nessun bottone primary"
    assert "tertiary" in types, "nessun bottone tertiary"
    plain_secondary = [b for b in buttons if b.proto.type == "secondary" and b.key not in danger_keys]
    assert plain_secondary, "nessun bottone secondary"
    # danger = secondary dentro un contenitore dedicato `ds-danger-<key>`
    danger = [b for b in buttons if b.key in danger_keys]
    assert danger, "nessun bottone danger"


def test_pagina_core_ha_un_bottone_disattivato_e_uno_in_caricamento():
    at = open_page("core")
    disabled = [b for b in at.button if b.disabled]
    loading = [b for b in disabled if b.proto.icon]
    plain_disabled = [b for b in disabled if not b.proto.icon]
    assert loading, "nessun bottone in caricamento (disattivato con icona)"
    assert plain_disabled, "nessun bottone solo disattivato"


def test_pagina_core_ha_un_campo_testo_con_errore_visibile():
    at = open_page("core")
    assert len(at.text_input) >= 1, "nessun text_input"
    error_keys = keys_with_prefix(at, "ds-error-")
    input_keys = {w.key for w in at.text_input}
    assert input_keys & set(error_keys), "nessun text_input in stato di errore"
    assert [c for c in captions(at) if ERROR_ICON in c], "nessun caption con :material/error:"


def test_pagina_core_ha_un_campo_testo_disattivato_e_uno_attivo():
    at = open_page("core")
    states = {w.disabled for w in at.text_input}
    assert states == {True, False}, "servono un text_input attivo e uno disattivato"


def test_pagina_core_ha_un_selectbox_disattivato_vuoto():
    at = open_page("core")
    empty = [s for s in at.selectbox if s.disabled and not s.options]
    assert empty, "nessun selectbox disattivato senza opzioni"
    assert empty[0].proto.placeholder, "il selectbox vuoto non spiega perche' e' vuoto"


def test_pagina_core_ha_un_selectbox_attivo():
    at = open_page("core")
    assert [s for s in at.selectbox if not s.disabled and s.options]


def test_pagina_core_ha_un_checkbox():
    at = open_page("core")
    assert len(at.checkbox) >= 1, "nessun checkbox"


def test_pagina_core_ha_un_checkbox_disattivato_e_uno_con_errore():
    at = open_page("core")
    assert [c for c in at.checkbox if c.disabled], "nessun checkbox disattivato"
    error_keys = set(keys_with_prefix(at, "ds-error-"))
    assert {c.key for c in at.checkbox} & error_keys, "nessun checkbox con errore"


def test_pagina_core_mostra_una_card():
    at = open_page("core")
    assert keys_with_prefix(at, "ds-card-"), "nessuna card (contenitore ds-card-<key>)"


def test_pagina_core_ha_il_dialogo_di_conferma_che_si_apre():
    """Cliccando un trigger chiuso compare un bottone `<key>__confirm`."""
    # Il contenuto di st.dialog non e' tra i figli diretti di at.main: si
    # cercano le chiavi tra tutti i bottoni dell'app (at.button).
    at = open_page("core")
    before = [b.key for b in at.button if b.key]
    assert not [k for k in before if k.endswith("__confirm")], "dialogo aperto di default"
    openers = [b for b in at.button if not b.disabled]
    opened = False
    for button in openers:
        at2 = open_page("core")
        at2.button(key=button.key).click().run()
        after = [b.key for b in at2.button if b.key]
        if any(k.endswith("__confirm") for k in after):
            assert not at2.exception, at2.exception
            opened = True
            break
    assert opened, "nessun bottone apre un confirm_dialog"


# ------------------------------------------------ 5. titoli letti con t()


def test_il_titolo_della_pagina_tokens_viene_da_t():
    texts = texts_module()
    at = open_page("tokens")
    assert [t.value for t in at.title] == [texts.t("title.tokens")]


def test_il_titolo_della_pagina_core_viene_da_t():
    texts = texts_module()
    at = open_page("core")
    assert [t.value for t in at.title] == [texts.t("title.core")]


# ------------------------------------------------------ 6. README e RULES


def test_readme_indica_il_nuovo_comando_di_avvio():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "streamlit run gallery/app.py" in readme
    assert "gallery/tokens_page.py" not in readme


def test_rules_ha_la_regola_22_sul_registro_con_il_tu():
    lines = (ROOT / "RULES.md").read_text(encoding="utf-8").splitlines()
    rule = [ln for ln in lines if re.match(r"\s*22\.\s", ln)]
    assert rule, "in RULES.md manca la regola numerata 22."
    text = rule[0].lower()
    assert re.search(r"\bregistro\b", text), rule[0]
    assert re.search(r"\btu\b", text), rule[0]


# ------------------------------------------------- 7. apostrofi in gallery/


def test_nessuna_stringa_della_galleria_ha_apostrofo_al_posto_dell_accento():
    files = gallery_python_files()
    assert TEXTS_PY in files, "gallery/texts.py non esiste: niente da controllare"
    assert PAGE_CORE in files and PAGE_TOKENS in files
    offenders = []
    for path in files:
        for value in string_constants(path):
            for m in APOSTROPHE_RE.finditer(value):
                start = max(0, m.start() - 15)
                offenders.append((path.relative_to(ROOT).as_posix(), value[start:m.end() + 5]))
    assert not offenders, offenders
