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
