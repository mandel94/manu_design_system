# Guida di base ai design system e ai kit UI (con focus sull'analisi dati)

Nov 16, 2026 · @Manuel

## In breve: parti specializzato, ma costruito a strati

Ti consiglio di costruire un kit specializzato per l'analisi dati, con un'architettura a strati che lascia aperta la porta a usarlo anche per applicazioni generiche. Non devi scegliere tra le due strade: la scelta vera è l'ordine in cui le costruisci.

Il ragionamento, in tre punti:

- **Un kit trasversale puro è un progetto da team, non da singola persona.** Material Design, Polaris di Shopify e Carbon di IBM hanno dietro gruppi interi di designer e sviluppatori. Se provi a coprire "tutte le applicazioni" non finisci mai, e non hai un criterio per dire di no.
- **Un kit solo per i dati, con tutto cablato dentro, muore al primo progetto diverso.** Se il pulsante "sa" di stare in una dashboard, non lo riusi in un form.
- **La via di mezzo funziona.** Uno strato di base piccolo e neutro (colori, tipografia, spaziature, una decina di componenti) e sopra uno strato specializzato nei dati (grafici, tabelle, filtri, KPI). Il primo lo riusi ovunque, il secondo è il tuo vero valore.

Come leggere questa guida: la storia e il perché dei design system vengono per primi, perché senza quelli il resto sembra burocrazia. Poi l'anatomia di un kit, la raccomandazione in dettaglio e, dal catalogo dei componenti in poi, la parte pratica.

## Un po' di storia: perché a un certo punto serviva un sistema

Le interfacce sono diventate "sistemi" perché a un certo punto il caos costava troppo. Capirlo ti evita di ripetere gli stessi errori in piccolo.

### Prima delle finestre: ogni programma è un mondo

Negli anni Ottanta, sui PC con DOS, ogni programma parlava la sua lingua. In WordPerfect i comandi stavano sui tasti funzione, e si vendevano mascherine di plastica da appoggiare sulla tastiera per ricordarsi quale tasto faceva cosa. Un altro programma usava combinazioni diverse per le stesse azioni, quindi imparare un'applicazione non ti aiutava con la successiva.

### Xerox, Apple e le prime linee guida

Nel 1973 il centro di ricerca Xerox PARC costruisce l'Alto, con finestre, icone e mouse. Il Macintosh del 1984 porta quelle idee al grande pubblico. Il passo che ci interessa arriva nel 1987, quando Apple pubblica le Human Interface Guidelines: regole scritte su come devono comportarsi un menu, un pulsante, una finestra.

È uno dei primi design system della storia. Il motivo era pratico: se tutti i programmi salvano con la stessa combinazione di tasti, l'utente impara una volta sola.

### Gli anni dei toolkit

Subito dopo, i sistemi operativi iniziano a offrire librerie di componenti già pronti: Windows con le sue API, i sistemi Unix con Motif, NeXTSTEP con quello che diventerà Cocoa. Non disegni più un pulsante da zero: lo chiedi al sistema e arriva con l'aspetto e il comportamento standard.

Il compromesso è che l'aspetto lo decide qualcun altro.

### Il web: libertà totale, caos totale

Con il web degli anni Novanta sparisce il toolkit comune. Ogni sito si disegna da sé, con tabelle HTML e minuscole immagini trasparenti inserite solo per forzare le spaziature. Per anni i team hanno copiato lo stesso pulsante in decine di pagine, ogni volta con piccole differenze.

Il CSS migliora le cose, ma non risolve il problema: ti dà i mezzi per decorare, non una regola su come farlo in modo coerente.

### 2011: Bootstrap e l'idea del kit condiviso

Dentro Twitter, due sviluppatori (Mark Otto e Jacob Thornton) notano che ogni team costruisce interfacce a modo suo. Creano uno strumento interno per uniformarle e nell'agosto 2011 lo rilasciano al pubblico come Bootstrap. In pochi anni diventa il kit più usato del web.

Per la prima volta chiunque può avere un'interfaccia ordinata senza un designer. Il rovescio è che migliaia di siti finiscono per assomigliarsi. Un kit generico ti dà velocità, ma anche anonimato.

### Dal 2013: componenti, atomi e token

In quegli anni arrivano tre idee che cambiano il modo di costruire:

- **Componenti.** React (2013) fa passare l'idea che un'interfaccia sia un albero di pezzi riutilizzabili, ognuno dei quali riceve dati e disegna sé stesso.
- **Atomic Design.** Brad Frost propone di pensare per livelli: atomi (un pulsante), molecole (un campo con etichetta), organismi (un'intera barra di ricerca), poi template e pagine. È il ragionamento del Lego.
- **Design token.** Il termine nasce in Salesforce intorno al 2014. Le decisioni di stile (un colore, una spaziatura) diventano valori con un nome, come "colore-primario", invece di numeri sparsi nel codice.

Nel 2014 Google presenta Material Design. Negli anni seguenti arrivano Carbon di IBM, Polaris di Shopify, Fluent di Microsoft e molti altri: il design system diventa un prodotto interno, con documentazione, regole e codice.

### Oggi: kit che copi e possiedi

Dal 2020 circa si è affermata un'altra idea. Invece di installare una libreria chiusa, copi nel tuo progetto componenti ben fatti e li modifichi a piacere. L'esempio più noto è shadcn/ui, che sotto usa Radix per gestire tastiera e accessibilità.

Per chi vuole un kit personalizzato è la strada più interessante: parti da basi solide e il risultato è tuo.

### La storia parallela: l'analisi dei dati

I dati hanno avuto una storia a sé, con due fili che si intrecciano: la scienza di come si legge un grafico e gli strumenti che hanno reso facile costruirli.

| Anno | Cosa è successo | Perché ti interessa |
| --- | --- | --- |
| 2019 | Streamlit | Dashboard in puro Python, senza scrivere front-end |
| 2017 | Dash (Plotly) | Applicazioni analitiche web scritte in Python |
| 2015 | Metabase | Business intelligence open source, self-hosted |
| 2014 | Jupyter e Grafana | Il notebook come interfaccia di analisi; i pannelli di monitoraggio |
| 2012 | Shiny (R) | Applicazioni interattive costruite direttamente dal codice di analisi |
| 2011 | D3.js (Mike Bostock) | Grafici su misura legando i dati agli elementi della pagina |
| 2003 | Tableau | Trascini i campi sugli assi e il grafico appare: l'analisi diventa visiva |
| 1996 | Ben Shneiderman | La regola: prima la panoramica, poi zoom e filtri, poi i dettagli su richiesta |
| 1985 | Excel (Macintosh) | Il foglio di calcolo diventa lo strumento di analisi di massa |
| 1984 | Cleveland e McGill | Esperimenti su quali grafici l'occhio legge meglio |
| 1983 | Edward Tufte | Il libro che mette al centro l'onestà e la sobrietà dei grafici |
| 1967 | Jacques Bertin | Il primo sistema teorico sulle variabili visive: posizione, colore, dimensione |

La riga che pesa di più per il tuo kit non è un software, è la scienza: Bertin, Tufte e Cleveland ti dicono cosa disegnare, gli strumenti ti dicono solo come.

## Il problema concreto: cosa succede senza un sistema

Senza un sistema, ogni schermata nuova ripete le stesse decisioni, e prima o poi le decisioni si contraddicono. Immagina di costruire tre piccole app di analisi nell'arco di sei mesi.

- **Colori.** Il pulsante principale è un blu in una app, un blu leggermente diverso nella seconda, e nella terza uno copiato da un esempio trovato online. Nessuno è sbagliato, ma insieme sembrano tre prodotti diversi.
- **Numeri.** Una mostra 1.234,56, un'altra 1,234.56, la terza 1234.5.
- **Date.** 16/11/2026 in un posto, 2026-11-16 in un altro, "16 nov" nel terzo.
- **Stati.** Durante il caricamento una app mostra uno spinner, l'altra non mostra niente e la pagina sembra bloccata.

Questo è il debito che i design system pagano in anticipo. Airbnb ha raccontato di aver costruito il suo Design Language System dopo che il prodotto era diventato incoerente tra web e app mobile, e il caso è tipico: non si parte da un sistema, ci si arriva quando il disordine fa male.

### Cosa ti dai in cambio

1. **Coerenza.** L'utente impara una cosa una volta sola e la ritrova ovunque.
2. **Velocità.** Non ridiscuti ogni volta il colore di un'etichetta: scegli dal catalogo.
3. **Modificabilità.** Cambi un token e cambia tutto. Il tema scuro, o un cambio di palette, diventano una modifica di un'ora e non di una settimana.
4. **Qualità incorporata.** Contrasto dei colori, navigazione da tastiera e stati di errore li risolvi una volta nel componente, non in ogni pagina.
5. **Un vocabolario condiviso.** Un kit documentato è anche il miglior prompt per un assistente di coding: se gli dai componenti e regole, ti restituisce interfacce coerenti invece di inventarsele ogni volta.

### Il lato oscuro: quanto costa

Un design system non è gratis. Richiede manutenzione, introduce rigidità e attira un vizio tipico di chi programma: costruire l'infrastruttura prima di avere il prodotto.

La difesa più semplice è la **regola del tre**: non trasformare un pezzo di interfaccia in componente di kit finché non l'hai riusato in tre posti diversi. Prima è una copia, alla terza è un componente.

### Quattro parole che si confondono

Quando si parla di "framework", "libreria" e "design system" si mescolano cose diverse. Questa tabella le separa.

| Termine | Cosa contiene | Esempio |
| --- | --- | --- |
| Libreria di componenti | Solo codice: pezzi di interfaccia pronti da importare | Radix, Material UI |
| Framework UI | Codice, più un modo di strutturare tutta l'app | Bootstrap, Streamlit |
| Design system | Regole, token, componenti e documentazione, con il perché di ogni scelta | Polaris, Carbon, GOV.UK |
| Kit UI | Una raccolta pratica di componenti e stili da riusare, spesso senza la parte di governance | Il tuo obiettivo |

Il tuo "design kit" sta a metà tra una libreria di componenti e un design system. Va benissimo, è la dimensione giusta per chi lavora da solo.

## Anatomia di un kit: cinque strati, dal basso verso l'alto

Un kit ben fatto è una pila di strati, e ogni strato usa soltanto quelli sotto di sé. È il ragionamento del Lego di Brad Frost con una regola in più: i pezzi in basso non sanno nulla di quelli in alto.

| Strato | Cosa decide | Esempi |
| --- | --- | --- |
| 1. Token | I valori di base dello stile | Colori, scala dei caratteri, spaziature, raggi degli angoli, ombre, durata delle animazioni |
| 2. Primitive | Come si comporta un singolo controllo | Pulsante, campo di testo, menu a tendina, casella di spunta, tooltip, finestra di dialogo |
| 3. Componenti composti | Pezzi più grandi fatti di primitive | Card, tabella, schede (tab), selettore di date, barra di navigazione |
| 4. Pattern | Come si risolve un problema ricorrente | Barra dei filtri, stato vuoto, caricamento, errore, conferma di eliminazione |
| 5. Template | Lo scheletro di una pagina intera | Dashboard, pagina di esplorazione, report stampabile |

### I token, il cuore silenzioso

I token sono lo strato più importante e il meno appariscente. Funzionano meglio su tre livelli, dal più grezzo al più specifico.

```json
{
  "blu-500": "#2563EB",
  "colore-azione": "{blu-500}",
  "pulsante-sfondo": "{colore-azione}"
}
```

Il primo livello dice cosa esiste (un blu). Il secondo dice cosa significa ("questo colore è quello delle azioni"). Il terzo dice dove si usa. Il livello di mezzo è quello che ti salva: per il tema scuro cambi solo a cosa punta "colore-azione", e tutti i componenti si adeguano senza toccarli.

### Tre regole che valgono per ogni componente

- **Il componente non sa da dove arrivano i dati.** Riceve valori e restituisce eventi. Un grafico a barre che interroga direttamente il database non lo riusi altrove; uno che riceve una lista di numeri sì.
- **Ogni componente ha tutti i suoi stati.** Normale, sotto il cursore, selezionato con la tastiera, disattivato, in caricamento, in errore, vuoto. Quelli dimenticati sono i difetti che gli utenti notano per primi.
- **L'accessibilità sta nel componente, non nella pagina.** Contrasto, ordine di tabulazione e testi per lo screen reader li risolvi una volta nel pezzo, e ogni schermata li eredita.

### Due scale da fissare subito

Per evitare numeri arbitrari ti servono due griglie. La prima è la **scala delle spaziature**, di solito multipli di 4 o 8 pixel (4, 8, 16, 24, 32), per cui non scegli mai "13 pixel" a occhio.

La seconda è la **scala tipografica**: una manciata di dimensioni del testo con proporzioni costanti, per esempio sei misure da piccolo a titolo. Sembrano vincoli, in pratica sono ciò che rende le pagine ordinate senza che tu debba pensarci.

## Specializzato o trasversale: la scelta e come strutturarla

Parti dall'analisi dati, ma separa subito ciò che è generale da ciò che è specifico dei dati. Le tre strade possibili, messe a confronto:

| Strada | Tempo al primo risultato utile | Riuso fuori dai dati | Rischio principale | Manutenzione |
| --- | --- | --- | --- | --- |
| Solo dati, tutto insieme | Settimane | Quasi nullo | Rifare tutto al secondo progetto | Bassa all'inizio, alta dopo |
| Trasversale puro | Mesi | Alto | Non finire mai, senza un criterio per dire di no | Molto alta |
| A strati (consigliata) | Settimane | Alto sul core, nullo sul kit dati (va bene così) | Confini sfocati tra gli strati | Media |

### Il consiglio: tre strati

Il nucleo neutro lo costruisci piccolo e lo lasci stare. Il kit dati lo fai crescere con i progetti reali. I template sono solo assemblaggi dei due.

&#91;embedded content: architettura a tre strati: core, kit dati, template\]

Il core sta in basso e non sa nulla dei dati. Il kit dati lo usa e aggiunge ciò che serve all'analisi, e i template mettono insieme i due.

### Dove passa il confine

Un test rapido per decidere dove va un componente: lo useresti in una pagina di impostazioni? Se sì, è core. Se serve solo a leggere dei dati, è kit dati.

- **Core.** Token, pulsanti, campi, menu, finestre, card, schede, layout a griglia e tema chiaro e scuro. Circa dieci o quindici pezzi in tutto.
- **Kit dati.** Grafici, tabelle di dati, indicatori con variazione, filtri, selettori di periodo e formattatori per numeri e date.
- **Template.** Dashboard, pagina di esplorazione, report. Qui non nasce nulla di nuovo: sono combinazioni di pezzi dei due strati sotto.

### Perché il kit dati ha bisogno di regole sue

I dati chiedono cose che un kit generico non prevede. Le palette dei grafici sono tre famiglie diverse (categoriche, sequenziali, divergenti) e non coincidono con i colori del marchio. I numeri nelle tabelle vanno allineati a destra con cifre di larghezza uguale.

Poi ci sono gli stati dei dati, che sono più di quelli di un pulsante: in caricamento, vuoto, parziale, obsoleto, in errore. Un kit generico non li conosce, ed è qui che il tuo diventa davvero tuo.

## Il catalogo dei componenti, per tipo di dato

Il componente giusto dipende dalla domanda che l'utente si pone sul dato, e per ogni tipo di dato esiste una risposta consolidata. Questa tabella è la mappa del tuo kit dati.

| Tipo di dato | Domanda tipica | Componenti | Da evitare |
| --- | --- | --- | --- |
| Numero singolo | Quanto? Come sta andando? | Indicatore KPI con variazione sul periodo precedente, sparkline | Un grafico grande per un solo numero |
| Numerico continuo | Come sono distribuiti i valori? | Istogramma, box plot, grafico a violino, densità | La sola media, che nasconde la forma |
| Categorico | Quale categoria pesa di più? | Barre orizzontali ordinate, tabella ordinabile, barre raggruppate | Torte con più di quattro o cinque fette |
| Temporale | Come cambia nel tempo? | Grafico a linee, barre per periodo, calendario di calore, selettore di intervallo | Barre con asse che non parte da zero |
| Relazione tra numeri | Una cosa dipende dall'altra? | Grafico a dispersione, bolle, matrice di correlazione | Titoli che scambiano correlazione per causa |
| Geografico | Dove? | Mappa a colorazione di aree, mappa a punti | Valori assoluti invece di valori per abitante |
| Gerarchico | Di cosa è fatto? | Treemap, sunburst, tabella ad albero espandibile | Troppi livelli annidati |
| Flussi e reti | Da dove a dove? | Diagramma di Sankey, grafo di rete, matrice di adiacenza | Grafi illeggibili con centinaia di nodi |
| Testuale | Di cosa si parla? | Tabella con frammenti evidenziati, ricerca, frequenza dei termini a barre | La nuvola di parole come unico strumento |
| Tabellare grezzo | Fammi vedere i dati | Tabella con ordinamento, filtri, colonne fissate, scorrimento virtuale, colori condizionali | Paginare senza dare modo di cercare |

### I componenti che servono a tutti i tipi

Accanto ai componenti per tipo di dato ce n'è un secondo gruppo, trasversale, che rende il kit davvero un'interfaccia di analisi:

- **Barra dei filtri** con filtri a catena, chip dei filtri attivi e un tasto per azzerarli.
- **Selettore di periodo** con confronto automatico (settimana su settimana, anno su anno).
- **Tooltip e legenda interattiva**, per leggere i valori senza contarli a occhio.
- **Annotazioni**, per segnare sul grafico un evento (un lancio, un'interruzione).
- **Stati dei dati**: caricamento, vuoto, parziale, in errore.
- **Indicatore di freschezza**, tipo "aggiornato alle 07:30", e un segnale di qualità quando i dati sono incompleti.
- **Esportazione** in CSV o in immagine, perché prima o poi qualcuno vorrà portare il grafico in una slide.

Se devi partire con pochi pezzi, comincia da sei: indicatore KPI, grafico a linee, barre orizzontali, tabella dati, barra dei filtri e selettore di periodo. Coprono la grande maggioranza di ciò che si fa nei primi mesi.

## Principi di design per le interfacce di analisi

Un'interfaccia di analisi ha uno scopo diverso da un sito: aiutare a capire, non a convincere. I principi che seguono vengono tutti dalla storia vista sopra e vanno scritti nel kit come regole, non come buone intenzioni.

### Il grafico giusto per la domanda giusta

Nel 1984 Cleveland e McGill hanno misurato quanto bene l'occhio legge le diverse codifiche visive. Il risultato: si giudica con precisione la posizione su una scala comune, poi la lunghezza, poi l'angolo e l'area, e per ultime le sfumature di colore. È il motivo per cui le barre battono le torte quando devi confrontare.

### Meno inchiostro inutile

Tufte ha dato un nome a un'intuizione: ogni elemento che non porta informazione (bordi pesanti, sfondi decorativi, griglie fitte, ombre, effetti tridimensionali) toglie attenzione ai dati. Va applicato con buon senso, perché una griglia tenue aiuta a leggere i valori.

### Prima la panoramica, poi il dettaglio

La regola di Shneiderman del 1996 dice: panoramica prima, poi zoom e filtri, poi i dettagli su richiesta. Tradotto in pagina: in alto gli indicatori e i trend, sotto i filtri che restringono il campo, e con un clic o un passaggio del cursore arriva la riga o il valore preciso.

### Il colore comunica, non decora

- **Tre famiglie di palette.** Categorica per categorie distinte (non oltre sei o otto colori), sequenziale per "poco verso tanto" con una sola tinta in gradazioni, divergente per scostamenti da un punto centrale come la media.
- **Mai solo rosso e verde.** Circa un uomo su dodici ha una forma di daltonismo, quindi accompagna il colore con una forma, un'icona o un'etichetta.
- **Significato coerente.** Se il verde vuol dire "bene" in una pagina, non può indicare "Nord Italia" in un'altra. Attenzione ai costi: un aumento di spesa è un segnale negativo anche se la freccia sale.
- **Contrasto sufficiente.** Le linee guida WCAG chiedono almeno 4,5 a 1 per il testo normale e 3 a 1 per gli elementi grafici.

### I numeri sono interfaccia

- Usa il formato italiano ovunque: 1.234,56, date come 16/11/2026, euro dopo il numero.
- Allinea i numeri a destra, con lo stesso numero di decimali per colonna e cifre di larghezza uguale, così le colonne si leggono in verticale.
- Abbrevia in modo coerente (1,2 M, 3,4 mila) e mostra il valore esteso nel tooltip.
- Per le variazioni indica sempre rispetto a cosa ("sulla settimana precedente") e il segno, positivo o negativo, in modo esplicito.

### Onestà per costruzione

Le barre partono da zero. Un grafico a linee può non farlo, ma allora lo dichiari. Con campioni piccoli mostri quanti sono, e dove ha senso aggiungi l'incertezza.

Il punto forte di un kit è che può imporre tutto questo di default: un componente a barre che rifiuta un asse troncato ti protegge dagli errori della fretta. Un buon kit rende facile fare la cosa giusta e scomodo fare quella sbagliata.

### Densità: chi analizza non è un turista

Chi lavora ogni giorno sui dati tollera, e spesso vuole, più densità di un visitatore occasionale: righe compatte, tabelle fitte, più informazioni per schermo. Prevedi due modalità, comoda e compatta, e fai in modo che a cambiare siano solo i token delle spaziature.

## Strumenti e stack: cosa usare oggi

La scelta dello stack dipende da una sola domanda: il tuo kit vive in Python o nel browser? Se lavori già con Python, Streamlit e PostgreSQL, hai due strade realistiche, e la buona notizia è che i token possono servirle entrambe.

| Strada | Cosa usi | Pro | Contro |
| --- | --- | --- | --- |
| A. Python-first | Streamlit con tema personalizzato, CSS iniettato e funzioni Python che producono i tuoi componenti | Nessun front-end da imparare, tutto in un solo linguaggio | Controllo limitato su layout e interazioni; i componenti sono funzioni, non pezzi riusabili in senso stretto |
| B. Web con componenti | React con Tailwind e componenti copiati da shadcn/ui (sopra Radix), grafici con ECharts o Observable Plot, tabelle con TanStack Table | Controllo totale, il kit è davvero riusabile e documentabile | Curva di apprendimento di JavaScript e del suo ecosistema |
| C. Ibrida | Dati e logica in Python, interfaccia web che li consuma tramite API | Separa bene analisi e presentazione | Due codebase da tenere allineate |

### Cosa ti consiglio

Parti dalla strada A per validare il kit sui tuoi dati reali, perché ti fa arrivare a un risultato in giorni. Quando senti che il vincolo di Streamlit ti frena davvero, passa alla B senza buttare nulla di quanto hai deciso, perché token, palette, regole di formato e catalogo sono indipendenti dal linguaggio.

Il trucco è tenere i token in **un solo file neutro**, per esempio un JSON, e generare da lì sia il tema di Streamlit sia le variabili CSS del front-end. Lo standard della comunità W3C per i token ha raggiunto una prima versione stabile nel 2025, e lo strumento Style Dictionary sa produrre da un unico file formati diversi.

### Strumenti per i grafici, in una riga

- **Vega-Lite e Altair.** Descrivi il grafico in modo dichiarativo, in base alla grammatica dei grafici di Leland Wilkinson. Altair è l'interfaccia Python, e il formato è pensato per essere uguale ovunque.
- **Plotly.** Il più semplice per grafici interattivi in Python, con una resa di default piuttosto generica da personalizzare.
- **ECharts.** Ricchissimo, ottimo per dati voluminosi e mappe, con molte opzioni di tema.
- **D3.** Il livello più basso: massima libertà, massima fatica. Si usa per i grafici che nessun'altra libreria offre.

### Per documentare e provare il kit

- **Storybook** per la strada web: una vetrina dove ogni componente si vede in tutti i suoi stati.
- **Una pagina galleria** per la strada Python: un'app Streamlit che mostra tutti i componenti con dati finti, che fa da test visivo e da documentazione.
- **Figma**, se vuoi disegnare prima di codificare. Non è obbligatorio per un progetto individuale, perché il codice stesso può essere la fonte di verità.

## Roadmap pratica: sei passi per partire senza perdersi

L'ordine conta più della velocità: dai dati reali ai token, dai token ai pezzi, dai pezzi alle pagine. Le durate sono stime indicative per chi ci lavora a tempo parziale.

1. **Scegli tre casi reali.** Prendi tre dataset che usi davvero (per esempio dati di box office, metriche di campagne paid, analytics di un sito editoriale) e scrivi per ognuno le tre domande a cui l'interfaccia deve rispondere. *Hai finito quando* hai tre schizzi di schermata su carta.
2. **Fissa i token (1 o 2 giorni).** Neutri, un colore di accento, le tre palette dati, i colori di stato (successo, avviso, errore), scala dei caratteri, spaziature, angoli. Prevedi subito tema chiaro e scuro e controlla i contrasti. *Hai finito quando* tutto vive in un unico file e una pagina mostra tutte le palette.
3. **Costruisci il core (3 a 5 giorni).** Pulsante, campo di testo, menu a tendina, casella di spunta, finestra di dialogo, card, schede, layout a griglia. *Hai finito quando* riesci a comporre una pagina di impostazioni usando solo questi pezzi.
4. **Aggiungi i sei pezzi dati (1 o 2 settimane).** Indicatore KPI, grafico a linee, barre orizzontali, tabella dati, barra dei filtri, selettore di periodo, più formattatori italiani e stati dei dati. *Hai finito quando* costruisci una dashboard su un dataset reale senza ritoccare stili a mano.
5. **Fai la galleria e scrivi le regole (2 o 3 giorni).** Una pagina vetrina con ogni componente in ogni stato e un breve file di regole in markdown, leggibile anche da un assistente di coding. *Hai finito quando* una schermata nuova si costruisce guardando soltanto la galleria.
6. **Cresci per bisogno.** Aggiungi un componente solo quando serve la terza volta, tieni un piccolo registro delle modifiche e numera le versioni del kit.

### Errori comuni da evitare

- **Costruire quaranta componenti prima della prima schermata.** Il kit senza un prodotto che lo usa invecchia nel cassetto.
- **Copiare uno stile senza i token.** Funziona il primo giorno e ti costa caro al primo cambio di tema.
- **Dimenticare gli stati vuoti e di errore.** È lì che le interfacce di analisi mostrano il loro vero livello.
- **Un componente nuovo per ogni sfizio.** Meglio pochi componenti molto configurabili che molti quasi uguali.
- **Aprire Figma per primo per sentirsi al lavoro.** Per un progetto individuale il codice può essere la fonte di verità fin dall'inizio.

## Mini glossario

I termini che incontrerai di più, in una riga ciascuno.

| Termine | Significato |
| --- | --- |
| Token di design | Un valore di stile con un nome (colore, spaziatura, angolo), usato al posto di numeri sparsi nel codice |
| Primitiva | Il pezzo elementare e interattivo: pulsante, campo, menu |
| Componente | Un pezzo riutilizzabile di interfaccia, semplice o composto |
| Variante | Una versione di un componente (primario, secondario, pericoloso) |
| Stato | La condizione in cui si trova un componente: normale, sotto il cursore, disattivato, in errore |
| Props | I valori che un componente riceve dall'esterno per sapere cosa mostrare |
| Pattern | Una soluzione riusabile a un problema ricorrente, fatta di più componenti |
| Template | Lo scheletro di una pagina intera, senza contenuto specifico |
| Tema | Un insieme di valori dei token (per esempio chiaro e scuro) che cambia l'aspetto senza cambiare i componenti |
| Design system | Il kit più le regole, la documentazione e il perché di ogni scelta |
| Atomic Design | Il metodo di Brad Frost: atomi, molecole, organismi, template, pagine |
| Accessibilità (a11y) | Usabilità per tutti, inclusi tastiera, screen reader e daltonismo |
| WCAG | Le linee guida internazionali di accessibilità del web, con soglie di contrasto precise |
| Grammatica dei grafici | L'idea che ogni grafico sia una combinazione di dati, segni e scale, alla base di Vega-Lite |
| Data-ink ratio | Il rapporto di Tufte tra inchiostro che porta informazione e inchiostro totale |
| Sparkline | Un minuscolo grafico a linee, senza assi, inserito nel testo o accanto a un numero |
| Small multiples | Tanti piccoli grafici identici affiancati per confrontare gruppi diversi |
| Drill-down | Scendere dal dato aggregato al dettaglio con un clic |
| Brush | Selezionare un intervallo trascinando sul grafico, per filtrare gli altri |
| Storybook | Uno strumento che mostra ogni componente isolato in tutti i suoi stati |
