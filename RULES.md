# Regole del design system

Regole brevi e numerate. Valgono per chi scrive il codice, assistenti di coding inclusi.

## Strati

1. Gli strati sono tre: core, datakit, templates.
2. Uno strato usa solo quelli sotto di lui. Il core non importa dal datakit, il datakit non importa dai template.
3. Test del confine: lo useresti in una pagina di impostazioni? Si' = core. No = datakit.

## Componenti

4. Un componente non sa da dove arrivano i dati: li riceve dall'esterno.
5. Ogni componente ha tutti gli stati: normale, hover, focus da tastiera, disattivato, caricamento, errore, vuoto.
6. L'accessibilita' sta dentro il componente, non e' lasciata a chi lo usa.

## Token

7. I token hanno tre livelli: grezzo -> semantico -> componente.
8. Nessun valore di stile hardcoded (colori, misure, font) fuori dai token.
9. Scala delle spaziature: multipli di 4 o di 8.
10. Scala tipografica: sei misure.
11. Densita' comoda e compatta: cambiano solo i token, mai i componenti.

## Grafici e colore

12. Le barre partono sempre da zero.
13. Tre famiglie di palette: categorica (massimo 6-8 colori), sequenziale, divergente.
14. Mai solo rosso/verde per distinguere due stati: aggiungi forma, icona o testo.
15. Contrasto WCAG: almeno 4,5:1 per il testo e 3:1 per gli elementi grafici.
16. Il significato dei colori e' coerente in tutto il sistema.

## Formato italiano

17. Numeri: 1.234,56. Date: 16/11/2026. Euro dopo il numero (1.234,56 EUR o 1.234,56 €).
18. Numeri allineati a destra, con cifre tabellari.
19. Le variazioni hanno il segno e un riferimento ("+3,2% sulla settimana precedente").

## Crescita e versioni

20. Regola del tre: un pezzo diventa componente solo al terzo riuso.
21. Le versioni sono numerate e il CHANGELOG si aggiorna a ogni modifica.

## Testi dell'interfaccia

22. Il testo dell'interfaccia dà del tu: il registro è uno solo in tutta l'app.

## Template

33. Un template compone solo pezzi del core e del datakit: non definisce stili, colori o misure e non ha stato proprio. Se serve un pezzo nuovo, nasce nello strato sotto.
34. Ogni pagina di dati ha un solo titolo di pagina, dichiara la fonte (`source` è obbligatoria, regola 25) e dà un titolo a ogni sezione.
35. Lo stato della pagina (caricamento, vuoto, errore, parziale) si decide dopo i controlli: `state` può essere una funzione del valore dei controlli. Con caricamento, vuoto o errore i controlli e la riga di fonte restano, così si può cambiare periodo o filtro.

## Kit dati

23. Numeri, date e periodi si scrivono solo con i formattatori del datakit (`datakit.formats`), mai con f-string nelle pagine. Il formato è italiano di default; l'inglese (`locale="en"`) solo dove un report lo richiede.
24. Una variazione dice di quanto, rispetto a cosa e se è un bene: segno, riferimento e direzione del bene (`good="up"` o `"down"`). Freccia e colore vanno sempre insieme.
25. Ogni schermata di dati dichiara fonte, aggiornamento e avvertenze con `source_line`.
26. I segnali nascono da regole esplicite con soglia (`Rule`): testo e icona, mai il solo colore.
27. Gli stati dei dati sono quattro: caricamento, vuoto, errore, parziale. Ogni pezzo dati li gestisce con `data_state`.
28. Ogni grafico ha un testo alternativo (`summary`), obbligatorio. Oltre le 4 serie servono etichette dirette o marcatori: la palette da sola non basta per chi ha una carenza della visione dei colori.
29. Le palette categoriche restano distinguibili anche con protanopia, deuteranopia e tritanopia (testato in `tests/test_tokens_daltonismo.py`).
30. Il focus da tastiera è sempre visibile: token `color.border.focus`, contrasto almeno 3:1 su ogni sfondo, anello pieno.
31. Il vocabolario delle metriche è una regola di prodotto: un termine, un significato, lo stesso in tutta l'app (per esempio "sessioni" e "visite" non sono sinonimi).
32. I colori che cambiano con il tema usano `light-dark()` nel CSS dei pezzi, perché `st.context.theme` può essere sbagliato durante un cambio tema.
