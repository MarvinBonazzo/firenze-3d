# Cosa ho imparato da Zürich Live

Riferimento: https://heynish.github.io/zurich-live/ (repo `heynish/zurich-live`). L'ho provato, clonato in una cartella separata fuori dal progetto e studiato. Non ha licenza: qui dentro **non c'è** codice, modello, texture, suono o testo suo. Ho ripreso solo idee generali, riscritte da zero.

| Tema | Come fa Zürich Live | Come l'ho adattato a Firenze |
|---|---|---|
| Tasselli | Città in quadrati da 200 m, più tasselli medi da 2 km e mappe per il lontano | Quadrati da 256 m per il centro, da 1 km per il resto della città, un terreno unico a tre livelli (1 m, 16 m, 96 m) fino all'orizzonte |
| Cosa carica e quando | Prima il vicino, il resto secondo la posizione; il lontano è un'immagine semplificata | Prima il vicino, poi tutto il resto in ordine di distanza. **Niente viene mai scaricato via**: dal Piazzale nessun edificio può sparire |
| Formato | File compressi gzip, aperti nei Web Worker | Formato mio (`.fz`): gzip con numeri interi e differenze tra valori vicini, aperto nei Web Worker |
| Livelli di dettaglio | Edifici completi vicino, sagome e impostori lontano | Muri e tetti veri sempre presenti; cornici, gronde e comignoli si aggiungono solo da vicino, dove non si nota il passaggio |
| Facciate | Immagini giorno/notte in atlanti, interni finti dietro i vetri | Facciate disegnate da regole nello shader: intonaco, bugnato, persiane, portoni e botteghe variano casa per casa |
| Luci notturne | Mappa delle luci dei lampioni calcolata prima, invece di migliaia di luci vere | Stessa idea: mappa di luce precalcolata per tutto il centro, aloni per ogni lampione, finestre emissive, nessuna luce dinamica costosa |
| Persone | Istanze animate nello shader, più dense dove c'è folla | Persone istanziate con camminata nello shader, zone affollate fiorentine, si scansano al campanello |
| Telefono | Levetta, trascinamento, qualità più bassa | Levetta a sinistra, trascinamento a destra, due dita per volare, qualità bassa come partenza |
| Qualità grafica | Tre livelli che cambiano soprattutto la risoluzione | Tre livelli più una risoluzione che si adatta da sola se il dispositivo fatica |
| Apertura | Giro guidato che si può interrompere | Corsa in bici dal Duomo al Piazzale, con lo sguardo che cerca i monumenti e un arrivo sul panorama |

## Cosa ho fatto diversamente
- **Niente meteo in tempo reale**: solo Soleggiato e Notte, con una transizione di circa 4 secondi.
- **Sole e luna nella stessa direzione**: così un'unica ombra precalcolata vale per tutta la città in entrambe le atmosfere.
- **Il panorama viene prima di tutto**: i tasselli lontani hanno tetti, colori, finestre accese e lampioni.
- **Monumenti modellati via codice** sulle misure del LiDAR.
- **Suoni calcolati nel browser**: nessun file audio.
