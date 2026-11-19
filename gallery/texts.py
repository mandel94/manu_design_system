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
    # --- pagina dei dati
    "title.nav_data": "Dati",
    "title.data_page": "Pezzi del datakit",
    "body.data_intro": (
        "Formattatori, stati, KPI e segnali per mostrare i dati. "
        "Ogni pezzo è provato con esempi."
    ),
    "title.data_formats": "Formattatori",
    "title.data_states": "Stati dei dati",
    "title.data_kpi": "Indicatori chiave",
    "title.data_source": "Riga di fonte",
    "title.data_signal": "Segnali con regole",
    "label.format_function": "Formattatore",
    "label.state_partial": "Parziale",
    "button.retry": "Riprova",
    "label.kpi_up_good": "Sale ed è un bene",
    "label.kpi_up_bad": "Sale ed è un male",
    "label.kpi_down_bad": "Scende ed è un male",
    "label.kpi_stable": "Stabile",
    "label.kpi_trend": "Con andamento",
    "label.kpi_no_change": "Senza variazione",
    "caption.kpi_reference": "sulla settimana precedente",
    "label.source_with_warnings": "Con avvertenze",
    "caption.source_warning": "18 articoli tolti per traffico anomalo",
    "label.signal_up": "In forte crescita",
    "label.signal_down": "In forte calo",
    "label.signal_steady": "Nella norma",
    "label.signal_missing": "Dato mancante",
    "label.signal_sample": "Campione piccolo",
    "label.signal_revenue": "Ricavi sopra 10k",
    # --- pagina dei filtri e del periodo
    "title.nav_data_filters": "Filtri e periodo",
    "title.data_filters_page": "Filtri e periodo dei dati",
    "body.data_filters_intro": (
        "Scegli un periodo e qualche filtro: i valori scelti compaiono in fondo alla pagina."
    ),
    "title.data_period": "Periodo e confronto",
    "title.data_filter_bar": "Barra dei filtri",
    "title.data_filter_result": "Valori scelti",
    "label.data_period_shown": "Periodo scelto",
    "label.data_compare_shown": "Confrontato con",
    "label.filter_search": "Cerca",
    "placeholder.filter_search": "es. nome o codice",
    "label.filter_category": "Categoria",
    "label.filter_tags": "Etichette",
    "label.filter_available": "Solo disponibili",
    # --- pagina delle tabelle e dei grafici
    "title.nav_data_views": "Tabelle e grafici",
    "title.data_views_page": "Tabelle e grafici dei dati",
    "body.data_views_intro": (
        "Una tabella, due grafici e gli stati di caricamento e di vuoto: "
        "i valori sono sempre formattati."
    ),
    "title.data_table": "Tabella dei dati",
    "title.data_chart_line": "Grafico a linee",
    "title.data_chart_bar": "Grafico a barre",
    "label.table_title": "Titolo",
    "label.table_category": "Categoria",
    "label.table_users": "Utenti attivi",
    "label.table_engagement": "Engagement",
    "label.table_duration": "Durata",
    "label.table_change": "Variazione",
    "label.table_signal": "Segnale",
    "label.table_push": "Da spingere",
    "button.download_csv": "Scarica i dati",
    "empty.table_articles": "Nessun articolo per questi filtri",
    "label.chart_week": "Settimana",
    "label.chart_rank": "Posizione",
    "label.chart_launch": "Nuova guida",
    "caption.chart_line_series": (
        "Le guide restano in testa. Le notizie crescono ogni settimana da fine settembre."
    ),
    "caption.chart_line_total": (
        "Utenti attivi da 15.400 a 22.800, sopra la fascia obiettivo dal 26 ottobre. "
        "La nuova guida esce il 12 ottobre."
    ),
    "caption.chart_line_rank": "La classifica sale dall'ottavo al secondo posto in otto settimane.",
    "caption.chart_bar_category": (
        "Le guide sono in testa con 11.900 utenti attivi, le interviste ultime con 2.400."
    ),
    "caption.chart_bar_change": (
        "Le notizie crescono di più, +17,3%. Le interviste calano di più, -11,5%."
    ),
    "caption.chart_bar_duration": (
        "La durata più alta è dei video, 4:35 min. La più bassa è delle notizie, 1:02 min."
    ),
    # --- pagina del template dashboard
    "title.nav_template_dashboard": "Dashboard",
    "title.template_dashboard_page": "Dashboard dei contenuti",
    "body.template_dashboard_intro": (
        "Periodo, filtri, indicatori chiave, grafici e tabella. I dati sono di esempio."
    ),
    "title.template_section_line": "Andamento degli utenti attivi",
    "title.template_section_bar": "Utenti attivi per categoria",
    "title.template_section_table": "Articoli più letti",
    "caption.template_section_line": "Il totale di ogni giorno, con i filtri applicati.",
    "caption.template_section_bar": "Il totale del periodo scelto.",
    "caption.template_section_table": "Dal più letto al meno letto.",
    "caption.template_summary_line": (
        "Utenti attivi per giorno nel periodo scelto, con i giorni più forti e quelli più deboli."
    ),
    "caption.template_summary_bar": (
        "Utenti attivi del periodo per categoria, dalla più letta alla meno letta."
    ),
    "caption.template_source": "Dati di esempio generati nel codice",
    "caption.template_ref_previous": "sul periodo precedente",
    "caption.template_ref_last_year": "sullo stesso periodo di un anno fa",
    "label.template_day": "Giorno",
    "label.template_kpi_users": "Utenti attivi al giorno",
    "label.template_kpi_duration": "Durata media",
    "label.template_kpi_articles": "Articoli letti",
    "placeholder.template_search": "es. borsa o scarpe",
}


def t(key: str) -> str:
    """Restituisce il testo della chiave; solleva KeyError se manca."""
    return TEXTS[key]
