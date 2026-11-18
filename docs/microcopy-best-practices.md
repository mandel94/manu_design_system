# Documento di best practices per microcopy

> **Quando caricarlo.** Solo se il task riguarda l'interfaccia (UI) e richiede di scrivere o modificare testi che l'utente legge dentro l'app: etichette, pulsanti, messaggi di errore, stati vuoti, caricamenti, conferme, suggerimenti.
>
> **Quando non caricarlo.** Codice, commenti, log, documentazione, report di analisi, testi di marketing fuori dall'app.

## Il principio

Un modello che scrive testo senza vincoli tende a riempire: frasi lunghe, parole astratte, tono da brochure. Il microcopy funziona al contrario. L'utente lo legge di passaggio, con una cosa da fare in testa, e ogni parola in più costa attenzione.

Per questo le regole qui sotto sono **verificabili**. "Scrivi in modo chiaro" non lo è. "Massimo 20 parole per frase" lo è.

## Prima di scrivere: tre domande

1. **Chi legge, e in che momento?** Per esempio: una persona che apre la dashboard dal telefono, in metro, e cerca un solo numero.
2. **Cosa deve capire o fare dopo aver letto?** Un testo che non porta a un'azione o a una comprensione precisa va tagliato.
3. **Quali fatti ho?** Data, luogo, causa, conseguenza. Se un fatto manca, non inventarlo: scrivi `[DA CONFERMARE]` e chiedilo.

## Regole di scrittura

1. **Una sola idea per frase**, massimo circa 20 parole.
2. **Parole di tutti i giorni.** Niente gergo. Se serve un termine tecnico, usalo sempre uguale: una cosa, un nome, in tutta l'app.
3. **Prima ciò che serve all'utente**, poi il resto. Il verbo viene presto, la forma è attiva.
4. **Nomina la cosa concreta.** "Il report non è stato salvato", non "Si è verificato un problema".
5. **Niente punti esclamativi, niente battute sugli errori, niente "Oops"**. Chi ha appena perso del lavoro non ride.
6. **Maiuscola solo a inizio frase** e per i nomi propri (sentence case), anche nei titoli e nelle etichette.
7. **Un solo registro.** Dai del tu, oppure usa forme impersonali. Non mescolare il tu e il lei. (Convenzione di partenza del progetto: modificabile, ma una volta scelta vale ovunque.)
8. **Il colore non basta mai.** Uno stato di errore ha anche un testo, un'icona o una forma.
9. **Formato italiano** come in `RULES.md`: 1.234,56, date come 16/11/2026, euro dopo il numero. Le variazioni hanno segno e riferimento ("+3,2% sulla settimana precedente").

## Lunghezze indicative

Sono limiti di partenza: tarali sui testi reali del progetto. Un testo che non ha spazio per divagare divaga meno.

| Elemento | Limite |
| --- | --- |
| Pulsante | 1-3 parole, circa 20 caratteri |
| Etichetta di un campo | circa 30 caratteri |
| Testo d'aiuto sotto un campo | circa 90 caratteri |
| Titolo | circa 50 caratteri |
| Messaggio di errore | circa 120 caratteri, massimo due frasi |
| Corpo di una finestra o di una card | circa 120 caratteri |

## Come si scrive ogni elemento

| Elemento | Formula | Esempio |
| --- | --- | --- |
| Pulsante | Verbo + oggetto, mai "OK", "Sì", "No" | "Salva modifiche" |
| Etichetta di un campo | Il nome del dato, non una domanda | "Indirizzo email" |
| Testo d'aiuto | Il formato o il vincolo, prima dell'errore | "Almeno 8 caratteri" |
| Placeholder | Un esempio, mai al posto dell'etichetta | "es. nome.cognome@azienda.it" |
| Errore | Cosa è successo + cosa fare ora | "Il report non è stato salvato. Controlla la connessione e riprova." |
| Stato vuoto | Cosa manca + il prossimo passo | "Nessun dato per questo periodo. Cambia le date o togli un filtro." |
| Caricamento | Cosa si sta caricando | "Caricamento dei dati di ottobre" |
| Dati parziali | Cosa manca, esattamente | "Dati incompleti: mancano gli ultimi 2 giorni" |
| Freschezza | Ora dell'ultimo aggiornamento | "Aggiornato alle 07:30" |
| Conferma | Cosa è andato a buon fine, breve | "Report salvato" |
| Finestra di eliminazione | Titolo con azione e oggetto, corpo con la conseguenza, pulsanti col verbo | Titolo "Eliminare il report «Vendite Q3»?", corpo "Sparirà per tutti e non si può recuperare.", pulsanti "Elimina report" e "Annulla" |

## Parole e formule da evitare

Lista di partenza, da aggiornare.

- **Astratte e da brochure:** soluzione, esperienza, innovativo, potente, intuitivo, ottimizzare, potenziare.
- **Promesse vuote:** scopri, in un click, basta un click, semplicemente.
- **Che non dicono nulla:** "Si è verificato un errore", "Qualcosa è andato storto", "Operazione non riuscita" senza il perché.
- **Che colpevolizzano:** "Hai sbagliato", "Input non valido", "Errore dell'utente".
- **Pulsanti generici:** OK, Sì, No, Invia, Procedi, quando esiste un verbo preciso.

## Così sì, così no

| Così no | Perché | Così sì |
| --- | --- | --- |
| "Errore 500. Operazione non riuscita." | Numero tecnico, nessuna azione | "Il report non è stato salvato. Riprova tra un minuto." |
| "Scopri la nostra soluzione per i tuoi dati!" | Astratto, promessa, esclamativo | "Carica un file per vedere i dati." |
| "Sei sicuro?" con i pulsanti "Sì" e "No" | Non dice cosa succede | "Eliminare il report?" con "Elimina report" e "Annulla" |
| "Nessun risultato" | Vicolo cieco | "Nessun risultato per «cinema». Prova un altro termine." |
| "Password non valida" | Non dice come correggere | "La password deve avere almeno 8 caratteri." |
| "Vendite: +3,2%" | Manca il riferimento | "Vendite: +3,2% sulla settimana precedente" |

## Se a scrivere è un modello

1. **Dai esempi, non solo regole.** Due o tre esempi buoni di questo documento battono qualsiasi elenco astratto, e un esempio negativo ("così no, perché...") rende ancora di più. Il modello imita molto meglio di quanto obbedisca.
2. **Dai pubblico e contesto concreti**, come nelle tre domande sopra, e le regole numeriche di questo documento.
3. **Chiedi un output strutturato** con un limite per campo, per esempio un elenco `chiave -> testo` con i caratteri contati accanto.
4. **Separa i fatti dalla frase** quando il testo è critico: i dati (data, importo, causa) arrivano dal codice e un modello di frase li inserisce. Il testo resta deterministico.
5. **Fai due passaggi.** Prima scrivi, poi rivedi con un solo compito: tagliare ogni parola non necessaria mantenendo i fatti. Separare scrivere e rivedere dà risultati netti.

## Controlli automatici

Se il testo non li supera, rigeneralo.

- **Lunghezza** per elemento, dalla tabella sopra.
- **Lunghezza media delle frasi:** circa 20 parole al massimo.
- **Parole vietate:** nessuna dell'elenco sopra.
- **Indice Gulpease**, la versione italiana dell'indice di Flesch: `89 + (300 × frasi − 10 × lettere) / parole`. Sopra 80 il testo è molto facile, sopra 60 lo legge chi ha la licenza media, sotto 40 è difficile anche per chi ha il diploma.

Il Gulpease misura testi lunghi: su un pulsante o su una frase sola dice poco. Usalo per i paragrafi (testi d'aiuto lunghi, descrizioni, messaggi di più frasi) e fidati dei limiti di lunghezza per il resto.

## Come verificare con persone vere

- **Test dei cinque secondi.** Mostra il testo per cinque secondi e chiedi cosa ricordano.
- **Cloze test.** Togli una parola ogni cinque e controlla se riescono a ricostruirla.

Conserva i testi che hanno funzionato: diventano gli esempi buoni da dare al modello e un set su cui rifare i controlli a ogni cambio di istruzioni.

## Checklist prima di consegnare

- [ ] So chi legge e che cosa deve fare dopo.
- [ ] Ogni frase ha una sola idea e circa 20 parole al massimo.
- [ ] Nessuna parola dell'elenco da evitare.
- [ ] Gli errori dicono cosa è successo e cosa fare.
- [ ] I pulsanti hanno un verbo preciso, non "OK" o "Sì".
- [ ] Una cosa ha lo stesso nome in tutta l'app.
- [ ] Numeri, date ed euro sono in formato italiano.
- [ ] Nessuno stato è segnalato solo dal colore.
- [ ] I fatti mancanti sono segnati `[DA CONFERMARE]`, non inventati.

## Riferimenti da cui prendere altri principi

Le linee guida sulla scrittura chiara della pubblica amministrazione italiana (Designers Italia), le guide di content design di GOV.UK e gli articoli sul microcopy di Nielsen Norman Group. Se servono nel prompt, se ne incollano i principi pertinenti.
