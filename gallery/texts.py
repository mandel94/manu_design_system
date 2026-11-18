"""Testi visibili della galleria: un posto solo, letti con `t(chiave)`.

Il prefisso della chiave dice il tipo di testo (button., label., help.,
placeholder., error., empty., loading., title., body., caption., confirm.) e
fissa il limite di lunghezza, come in `docs/microcopy-best-practices.md`.
Registro unico: si dà del tu.
"""

TEXTS: dict[str, str] = {
    # --- app e navigazione
    "title.app": "Galleria del design system",
    "title.nav_tokens": "Token",
    "title.nav_core": "Core",
    # --- pagina dei token
    "title.tokens": "Token del design system",
    "body.tokens_intro": (
        "Palette, tipografia, spaziature e densità lette da `tokens/tokens.json`. "
        "I due temi sono affiancati."
    ),
    "label.theme_light": "Tema chiaro",
    "label.theme_dark": "Tema scuro",
    "title.palette_categorical": "Palette categorica",
    "title.palette_sequential": "Palette sequenziale",
    "title.palette_diverging": "Palette divergente",
    "title.status_colors": "Colori di stato",
    "title.surface_colors": "Superficie, testo, bordo e azione",
    "label.status_success": "Successo",
    "label.status_warning": "Avviso",
    "label.status_error": "Errore",
    "label.surface_page": "Sfondo pagina",
    "label.surface_surface": "Superficie",
    "label.surface_text_primary": "Testo primario",
    "label.surface_text_secondary": "Testo secondario",
    "label.surface_border": "Bordo",
    "label.surface_action": "Azione",
    "label.surface_action_text": "Testo su azione",
    "label.contrast_pass": "supera 3:1",
    "label.contrast_fail": "sotto 3:1",
    "title.type_scale": "Scala tipografica",
    "caption.type_scale": "Le sei misure di `primitive.font.size`.",
    "body.type_sample": "Il design system parla italiano",
    "title.space_scale": "Scala delle spaziature",
    "caption.space_scale": "Ogni barra è larga quanto il valore del token.",
    "title.density": "Densità: comoda e compatta",
    "caption.density": "Cambiano solo i token di densità, mai i pezzi.",
    "label.density_comfortable": "Comoda",
    "label.density_compact": "Compatta",
    "label.density_inset": "Margine interno",
    "label.density_gap": "Spazio tra elementi",
    "label.density_row_height": "Altezza riga",
    # --- pagina del core: titoli e sezioni
    "title.core": "Pezzi del core",
    "body.core_intro": "Ogni pezzo del core è mostrato in tutti i suoi stati.",
    "title.section_buttons": "Pulsanti",
    "title.section_text_field": "Campo di testo",
    "title.section_select": "Menu a tendina",
    "title.section_checkbox": "Casella di spunta",
    "title.section_card": "Card",
    "title.section_dialog": "Finestra di conferma",
    # --- pagina del core: nomi degli stati
    "label.state_primary": "Primario",
    "label.state_secondary": "Secondario",
    "label.state_tertiary": "Terziario",
    "label.state_danger": "Pericolo",
    "label.state_disabled": "Disattivato",
    "label.state_disabled_f": "Disattivata",
    "label.state_loading": "In caricamento",
    "label.state_normal": "Normale",
    "label.state_error": "Con errore",
    "label.state_empty": "Vuoto",
    # --- pagina del core: pulsanti
    "button.save": "Salva modifiche",
    "button.saving": "Salvataggio in corso",
    "button.export": "Esporta dati",
    "button.details": "Vedi dettagli",
    "button.delete_report": "Elimina report",
    "button.cancel": "Annulla",
    # --- pagina del core: campo di testo
    "label.report_name": "Nome del report",
    "help.report_name": "Almeno 3 caratteri",
    "placeholder.report_name": "es. vendite del terzo trimestre",
    "error.report_name": "Il nome del report è troppo corto. Scrivi almeno 3 caratteri.",
    # --- pagina del core: menu a tendina
    "label.period": "Periodo",
    "label.period_week": "Ultima settimana",
    "label.period_month": "Ultimo mese",
    "label.period_quarter": "Ultimo trimestre",
    "help.period": "Scegli il periodo del report",
    "error.period": "Nessun dato per questo periodo. Scegli un altro periodo.",
    "empty.period": "Nessun periodo disponibile",
    "help.period_empty": "Carica un file per vederne uno.",
    # --- pagina del core: casella di spunta
    "label.weekly_report": "Ricevi il report ogni lunedì",
    "help.weekly_report": "Puoi cambiare scelta quando vuoi",
    "error.weekly_report": "Questa casella è obbligatoria. Spunta la casella per continuare.",
    # --- pagina del core: card
    "title.card_sales": "Vendite del mese",
    "caption.card_sales": "Aggiornato alle 07:30",
    "body.card_sales": "Il contenuto della card va qui.",
    # --- pagina del core: finestra di conferma
    "title.delete_report": "Eliminare il report?",
    "body.delete_report": "Sparirà per tutti e non si può recuperare.",
    "confirm.report_deleted": "Report eliminato",
    # --- pagina delle impostazioni
    "title.nav_settings": "Impostazioni",
    "title.settings": "Impostazioni",
    "label.tab_profile": "Profilo",
    "label.tab_notifications": "Notifiche",
    "label.tab_danger": "Zona pericolosa",
    "title.profile": "Profilo",
    "caption.profile": "Questi dati servono per i report che ricevi.",
    "label.name": "Nome",
    "label.email": "Email",
    "placeholder.name": "es. Maria Bianchi",
    "placeholder.email": "es. nome.cognome@azienda.it",
    "label.language": "Lingua",
    "label.language_it": "Italiano",
    "label.language_en": "English",
    "button.save_changes": "Salva modifiche",
    "error.name_required": "Il nome è obbligatorio. Scrivilo e riprova.",
    "error.email_invalid": "L'indirizzo email non è valido. Controlla che abbia una @ e un dominio.",
    "confirm.settings_saved": "Modifiche salvate",
    "title.notifications": "Notifiche",
    "caption.notifications": "Scegli quali messaggi vuoi ricevere.",
    "label.data_alerts": "Avvisi sui dati",
    "title.delete_account": "Elimina account",
    "caption.delete_account": "Questa azione cancella il tuo account.",
    "button.delete_account": "Elimina account",
    "title.delete_account_dialog": "Eliminare l'account?",
    "body.delete_account_dialog": "Perderai l'accesso e i tuoi report. Non si può recuperare.",
    "confirm.account_deleted": "Account eliminato (prova)",
}


def t(key: str) -> str:
    """Restituisce il testo della chiave; solleva KeyError se manca."""
    return TEXTS[key]
