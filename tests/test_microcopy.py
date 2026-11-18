"""Test dei testi della galleria (fase rossa, fetta 3c, giro 1).

Verificano `gallery.texts.TEXTS` contro le regole verificabili di
`docs/microcopy-best-practices.md`: limiti di lunghezza per tipo di testo,
parole e formule vietate, punti esclamativi, lunghezza delle frasi, apostrofi
al posto degli accenti, pulsanti generici, maiuscole.

Il modulo `gallery.texts` si importa dentro i test (non a livello di file)
cosi' ogni test fallisce da solo se la funzionalita' manca.
"""

import re

import pytest

ALLOWED_PREFIXES = (
    "button.", "label.", "help.", "placeholder.", "error.", "empty.",
    "loading.", "title.", "body.", "caption.", "confirm.",
)
REQUIRED_PREFIXES = ("button.", "label.", "error.", "title.", "body.")

# Limite massimo di caratteri per prefisso (tabella del documento).
MAX_CHARS = {
    "button.": 20,
    "label.": 30,
    "help.": 90,
    "title.": 50,
    "error.": 120,
    "body.": 120,
    "caption.": 120,
    "empty.": 120,
    "confirm.": 60,
}

MAX_WORDS_PER_SENTENCE = 22
MAX_AVG_WORDS = 20
MAX_ERROR_SENTENCES = 2

APOSTROPHE_RE = re.compile(r"[A-Za-zàèéìòù]'(?=\s|$|[.,;:!?])")

# Parole singole (con confini di parola) e formule vietate, dal documento.
FORBIDDEN_WORDS = [
    r"soluzion[ei]", r"esperienz[ae]", r"innovativ[oaie]", r"potent[ei]",
    r"intuitiv[oaie]", r"ottimizzare", r"potenziare", r"scopri", r"semplicemente",
    r"oops",
]
FORBIDDEN_PHRASES = [
    "in un click", "in un clic", "basta un click", "basta un clic",
    "si e' verificato un errore", "si è verificato un errore",
    "si e’ verificato un errore", "si e verificato un errore",
    "si sono verificati errori",
    "qualcosa e' andato storto", "qualcosa è andato storto",
    "operazione non riuscita", "hai sbagliato", "input non valido",
    "errore dell'utente", "errore dell’utente",
]

GENERIC_BUTTONS = {"ok", "si", "no", "invia", "procedi"}
PROPER_NOUNS = {"Streamlit", "Python", "Excel", "GitHub"}


# --------------------------------------------------------------- helper


def texts_module():
    from gallery import texts

    return texts


def all_texts():
    """Il dizionario TEXTS, controllato che non sia vuoto."""
    texts = texts_module().TEXTS
    assert texts, "TEXTS e' vuoto"
    return texts


def with_prefix(prefix):
    items = {k: v for k, v in all_texts().items() if k.startswith(prefix)}
    assert items, f"nessun testo con prefisso {prefix!r}"
    return items


def sentences(text):
    parts = re.split(r"(?<=[.?!…])\s+", text.strip())
    return [p for p in parts if p]


def words(text):
    return text.split()


def normalize(text):
    """Minuscolo, apostrofi e accenti sulle e/o neutralizzati, spazi singoli."""
    text = text.lower()
    for a, b in (("è", "e"), ("é", "e"), ("à", "a"), ("ò", "o"), ("ì", "i"), ("ù", "u")):
        text = text.replace(a, b)
    text = text.replace("'", " ").replace("’", " ")
    return re.sub(r"\s+", " ", text).strip()


def bare(text):
    """Solo lettere minuscole senza accenti: per confronti senza punteggiatura."""
    return re.sub(r"[^a-z]", "", normalize(text))


# ------------------------------------------------- struttura di TEXTS


def test_il_modulo_gallery_texts_si_importa():
    import gallery.texts  # noqa: F401


def test_texts_non_e_vuoto_e_ha_chiavi_e_valori_stringa_non_vuoti():
    texts = all_texts()
    assert isinstance(texts, dict)
    for key, value in texts.items():
        assert isinstance(key, str) and key.strip(), repr(key)
        assert isinstance(value, str) and value.strip(), f"{key}: testo vuoto"


def test_ogni_chiave_ha_un_prefisso_consentito():
    bad = [k for k in all_texts() if not k.startswith(ALLOWED_PREFIXES)]
    assert not bad, f"prefissi non consentiti: {bad}"


@pytest.mark.parametrize("prefix", REQUIRED_PREFIXES)
def test_esiste_almeno_un_testo_per_ogni_prefisso_principale(prefix):
    assert with_prefix(prefix)


# ------------------------------------------------------------ funzione t


def test_t_con_chiave_inesistente_solleva_key_error():
    texts = texts_module()
    with pytest.raises(KeyError):
        texts.t("chiave inesistente")


def test_t_restituisce_il_testo_della_chiave():
    texts = texts_module()
    assert texts.TEXTS
    for key, value in texts.TEXTS.items():
        assert texts.t(key) == value, key


# ------------------------------------------------------------- lunghezze


@pytest.mark.parametrize("prefix", sorted(MAX_CHARS))
def test_limite_di_caratteri_per_prefisso(prefix):
    too_long = {
        k: len(v) for k, v in with_prefix(prefix).items() if len(v) > MAX_CHARS[prefix]
    }
    assert not too_long, f"oltre {MAX_CHARS[prefix]} caratteri: {too_long}"


def test_i_pulsanti_hanno_da_una_a_tre_parole():
    bad = {k: v for k, v in with_prefix("button.").items() if not 1 <= len(words(v)) <= 3}
    assert not bad, bad


def test_i_messaggi_di_errore_hanno_al_massimo_due_frasi():
    bad = {
        k: len(sentences(v))
        for k, v in with_prefix("error.").items()
        if len(sentences(v)) > MAX_ERROR_SENTENCES
    }
    assert not bad, bad


# --------------------------------------------------------- stile e parole


def test_nessun_punto_esclamativo():
    bad = [k for k, v in all_texts().items() if "!" in v]
    assert not bad, bad


@pytest.mark.parametrize("pattern", FORBIDDEN_WORDS)
def test_nessuna_parola_vietata(pattern):
    regex = re.compile(rf"\b{pattern}\b")
    bad = {k: v for k, v in all_texts().items() if regex.search(normalize(v))}
    assert not bad, bad


@pytest.mark.parametrize("phrase", FORBIDDEN_PHRASES)
def test_nessuna_formula_vietata(phrase):
    needle = normalize(phrase)
    bad = {k: v for k, v in all_texts().items() if needle in normalize(v)}
    assert not bad, bad


def test_ogni_frase_ha_al_massimo_22_parole():
    bad = {}
    for key, value in all_texts().items():
        longest = max(len(words(s)) for s in sentences(value))
        if longest > MAX_WORDS_PER_SENTENCE:
            bad[key] = longest
    assert not bad, bad


def test_la_media_delle_parole_per_frase_e_al_massimo_20():
    bad = {}
    for key, value in all_texts().items():
        counts = [len(words(s)) for s in sentences(value)]
        avg = sum(counts) / len(counts)
        if avg > MAX_AVG_WORDS:
            bad[key] = avg
    assert not bad, bad


def test_nessun_apostrofo_al_posto_della_lettera_accentata():
    bad = {k: v for k, v in all_texts().items() if APOSTROPHE_RE.search(v)}
    assert not bad, bad


def test_i_pulsanti_non_sono_generici():
    bad = {k: v for k, v in with_prefix("button.").items() if bare(v) in GENERIC_BUTTONS}
    assert not bad, bad


@pytest.mark.parametrize("prefix", ["button.", "label.", "title."])
def test_maiuscola_solo_a_inizio_frase(prefix):
    bad = {}
    for key, value in with_prefix(prefix).items():
        for word in words(value)[1:]:
            clean = word.strip(".,;:?!…«»\"“”()")
            if clean and clean[0].isupper() and clean not in PROPER_NOUNS:
                bad.setdefault(key, []).append(clean)
    assert not bad, bad
