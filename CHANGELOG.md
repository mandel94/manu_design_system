# Changelog

Tutte le modifiche rilevanti a questo progetto sono documentate qui.
Il formato segue [Keep a Changelog](https://keepachangelog.com/it-IT/1.1.0/).

## [Non rilasciato]

## [0.1.0] - 2026-11-19

Primo rilascio: i tre strati (core, kit dati, template) ci sono tutti, con la galleria e le regole. Il sistema è provato su dati di esempio, non ancora su un dataset reale; i limiti noti stanno nel README.

### Aggiunto
- Kit dati (`datakit/`):
  - formattatori italiani e inglesi (`number`, `compact`, `percent`, `delta`, `delta_points`, `delta_number`, `currency`, `duration`, `date`, `period`);
  - stati dei dati (`data_state`: caricamento, vuoto, errore, parziale);
  - indicatore KPI con variazione e direzione del bene (`kpi`);
  - riga di fonte, aggiornamento e avvertenze (`source_line`);
  - segnali basati su regole (`Rule`, `evaluate`, `signal`);
  - selettore di periodo con confronto (`period_selector`, `periods`);
  - barra dei filtri (`filter_bar`, `Filter`);
  - tabella dati con formati, segnali e download CSV (`data_table`, `Column`);
  - grafici a barre e a linee con testo alternativo obbligatorio (`bar_chart`, `line_chart`).
- Galleria: pagine Dati, Filtri e periodo, Tabelle e grafici.
- Token `semantic.color.border.focus` e regola di focus da tastiera visibile (anello pieno, contrasto almeno 3:1).
- Test di distinguibilità della palette per protanopia, deuteranopia e tritanopia.
- Regole 23-32 in `RULES.md` per il kit dati; sezione "Limiti noti" nel README.
- Pagina Impostazioni della galleria (dimostrativa).
- Primo template, `dashboard` (`templates/`): titolo, descrizione, controlli, stato della pagina, KPI (fino a 4), sezioni a tutta o mezza larghezza e riga di fonte obbligatoria. `state` può essere una funzione del valore dei controlli.
- Pagina Dashboard della galleria, con periodo, filtri, KPI, grafici e tabella su dati di esempio.
- Regole 33-35 in `RULES.md` per i template.

### Cambiato
- Palette categorica chiara: il colore 3 passa da `#007F73` a `#2C7A57` e il 6 da `#9A7200` a `#984400`, perché in protanopia e deuteranopia erano quasi indistinguibili da altri della serie.
- I colori che dipendono dal tema usano `light-dark()` (blocco `html:root`): l'app segue il cambio di tema anche a pagina aperta, dove `st.context.theme` può essere in ritardo.
- `tools/build_tokens.py`: nuova funzione pubblica `css_variables(mode)`; `core/styles.py` non usa più funzioni private.
- `kpi`: il parametro `reference` (es. "sulla settimana precedente") non è più unito al testo del delta, dove nelle card strette veniva troncato: ora è una didascalia sotto la variazione e può andare a capo. Il delta contiene solo `change_text`. Aggiornati due test che descrivevano il vecchio comportamento.
- `tests/test_settings_page.py`: il controllo sulle pagine registrate guarda solo le prime tre (ne sono arrivate altre dopo).
- `tests/test_datakit_charts.py`: la costante `NBSP` era uno spazio normale per errore di trascrizione, ora è ` `.

### Corretto
- Nei grafici le etichette dirette, le annotazioni e la linea delle annotazioni erano nere e sparivano in tema scuro: ora il colore si sceglie in base al contrasto con lo sfondo del tema.
- La suite di test impiegava oltre due minuti: ora si esegue in parallelo con `pytest-xdist` (circa 35 secondi, comando in `.linking-pipeline.json`).
- Il pulsante primario in tema scuro dopo un cambio di tema a runtime aveva testo bianco su azzurro (contrasto 2,5:1).
- L'anello di focus dei pulsanti era semitrasparente (circa 2,2:1 sul bianco).

## [0.0.0]

Punto di partenza.
