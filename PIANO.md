# Piano

Su richiesta non mi sono fermato ai due punti di controllo: ho proseguito fino alla pubblicazione, controllando ogni fase con screenshot.

- [x] **1. Studio e dati.** Riferimento in `ISPIRAZIONE.md`, fonti e licenze in `DATI.md`.
- [x] **2. Prototipo.** Terreno, Arno, volumi di tutta l'area, vista dal Piazzale, prime versioni di Soleggiato e Notte.
- [x] **3. Zona campione** Signoria–Ponte Vecchio: facciate, tetti, selciato, luci.
- [x] **4. Tutta l'area.** Facciate e tetti ovunque, 25 monumenti modellati, lampioni, alberi, arredi, persone, veicoli, tram, audio, campane, mappa, menu, telefono.
- [x] **5. Rifinitura.** Screenshot critici, confronto con foto reali, misura degli fps e dei pesi, pubblicazione.

## Misure (sito compilato, Mac con chip M4, limite dei 60 fps tolto)
| Prova | Posti a terra | Piazzale |
|---|---|---|
| Qualità media, 1920×1080 | 156–215 fps | 118 di giorno, 126 di notte |
| Qualità alta, 1920×1080 | 143–190 fps | 105 di giorno, 116 di notte |
| Qualità bassa, schermo da telefono, processore rallentato 4 volte | 421–622 fps | 327 di giorno, 336 di notte |

Il "telefono" è una simulazione: rallenta il processore, non la scheda grafica. Non ho provato su telefoni veri né su un PC medio.

| Peso | Misurato | Obiettivo |
|---|---|---|
| Per partire | 18,9 MB (circa 4 s a 50 Mbit/s) | sotto 30 MB |
| Città completa | 50,3 MB (circa 10 s) | sotto 500 MB |
| File più grande | 3,2 MB | sotto 50 MB |

## Difetti trovati nell'ultimo giro e corretti
- Aprendo un link salvato di notte la città non si disegnava.
- Ponte San Niccolò era lungo la metà.
- Le auto non potevano passare su alcuni ponti, e i lampioni stavano in mezzo alla carreggiata.
- Di notte le finestre dei monumenti erano rettangoli beige: ora sono accese o spente una per una.
- Alcuni luoghi della lista inquadravano un muro.

## Cosa si potrebbe migliorare
- Provare su telefoni e computer diversi.
- Rifinire i monumenti minori e aggiungere i marciapiedi sui ponti.

## Decisioni che cambiano il risultato
1. **Gli edifici non vengono mai scaricati via.** Si caricano dal più vicino al più lontano e restano: il panorama non perde pezzi.
2. **Sole e luna stanno nella stessa direzione**, così le ombre precalcolate valgono per entrambe le atmosfere.
3. **Risoluzione che si adatta.** Se il dispositivo fatica, cala la nitidezza, non gli edifici.
4. **Suoni calcolati nel browser** invece di registrazioni: niente licenze e avvio più leggero.
5. **Il punto panoramico** è l'angolo ovest della terrazza: misurando sul LiDAR è quello da cui gli alberi non coprono la città.
