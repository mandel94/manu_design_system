# Manu Design System

## Scopo

Kit UI personale specializzato per l'analisi dati, costruito a strati. Serve a produrre dashboard, esplorazioni e report con un aspetto e un comportamento coerenti, senza ripartire da zero ogni volta.

## I tre strati

Ogni strato usa solo quelli sotto di lui.

1. **Core (neutro)**: token, primitive e componenti composti. Non sa nulla di dati.
2. **Kit dati (datakit)**: grafici, tabelle, KPI, filtri, selettore di periodo, formattatori italiani, stati dei dati.
3. **Template**: dashboard, esplorazione, report.

## Stack

Strada A, Python-first con Streamlit.

- I token vivono in un solo file JSON neutro, in formato W3C Design Tokens.
- Da quel file si generano il tema Streamlit e le variabili CSS.
- Style Dictionary entrera' in gioco solo se servira' la strada B.

## Struttura delle cartelle

```
tokens/      file JSON dei token (unica fonte di verita')
core/        primitive e componenti composti
datakit/     grafici, tabelle, KPI, filtri, selettore di periodo, formattatori
templates/   dashboard, esplorazione, report
gallery/     galleria dei componenti e delle regole d'uso
  app.py         ingresso della galleria
  app_pages/     le pagine (token, core, impostazioni, dati, filtri, tabelle e grafici)
  texts.py       i testi visibili, letti con t(chiave)
docs/        guida di riferimento
```

## Avvio della galleria

Dalla radice del repo:

```
.\.venv\Scripts\python.exe -m streamlit run gallery/app.py
```

## Limiti noti

- La pagina Impostazioni della galleria è dimostrativa: non salva nulla.
- Streamlit non espone `aria-invalid` sui campi: il messaggio di errore c'è, con icona e testo, ma non è collegato al campo per chi usa uno screen reader. Non ho provato il sistema con uno screen reader reale.
- Alcune etichette interne di Streamlit (per esempio "Help for ..." sui tooltip e il segnaposto del multiselect) sono in inglese: si possono cambiare solo dove il pezzo passa il testo.
- I controlli di microcopy sui testi della galleria sono euristici: segnalano i casi evidenti, non sostituiscono una rilettura.
- `st.context.theme` può essere sbagliato durante un cambio tema: i colori che dipendono dal tema usano `light-dark()` e non il tema letto da Python.

## Roadmap

1. Tre usi concreti: partire da usi veri, non da un'idea astratta.
2. Token: colori, spaziature, tipografia, densita'.
3. Core: primitive e componenti composti.
4. Sei pezzi dati: KPI, linee, barre orizzontali, tabella, barra filtri, selettore di periodo.
5. Galleria e regole.
6. Cresci per bisogno: aggiungi un pezzo solo quando serve davvero.

## Riferimenti

Le regole operative sono in [RULES.md](RULES.md) e le modifiche in [CHANGELOG.md](CHANGELOG.md).

Guida di base: [Guida di base ai design system e ai kit UI (con focus sull'analisi dati)](docs/Guida%20di%20base%20ai%20design%20system%20e%20ai%20kit%20UI%20(con%20focus%20sull'analisi%20dati).md)
