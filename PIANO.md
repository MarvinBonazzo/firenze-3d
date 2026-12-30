# Piano

Su richiesta non mi sono fermato ai due punti di controllo: ho proseguito fino alla pubblicazione, controllando ogni fase con screenshot.

- [x] **1. Studio e dati.** Riferimento in `ISPIRAZIONE.md`, fonti e licenze in `DATI.md`.
- [x] **2. Prototipo.** Terreno, Arno, volumi di tutta l'area, vista dal Piazzale, prime versioni di Soleggiato e Notte.
- [x] **3. Zona campione** Signoria–Ponte Vecchio: facciate, tetti, selciato, luci.
- [x] **4. Tutta l'area.** Facciate e tetti ovunque, 25 monumenti modellati, lampioni, alberi, arredi, persone, veicoli, tram, audio, campane, mappa, menu, telefono.
- [x] **5. Rifinitura.** Screenshot critici, confronto con foto reali, misura degli fps e dei pesi, pubblicazione.
- [x] **6. Grafica più realistica** (seconda richiesta). Materiali, luce, ombre, finestre, alberi, acqua e cielo rifatti; stickman al posto del personaggio; qualità automatica.
- [x] **7. Realismo del posto e prima persona** (terza richiesta). Foto vere su case, botteghe e monumenti; visuale in prima persona ovunque; tolto il finto caricamento a sinistra; rifatte le strade intorno a Ponte Vecchio.

## Misure (sito compilato, Mac con chip M4, limite dei 60 fps tolto)
| Prova | Posti a terra | Piazzale |
|---|---|---|
| Qualità alta, 1920×1080 | 117–149 fps | 85 di giorno, 90 di notte |
| Qualità media, 1920×1080 | 132–154 fps | 93 di giorno, 97 di notte |
| Qualità bassa, 1920×1080 | 150–175 fps | 106 di giorno, 107 di notte |
| Qualità bassa, schermo da telefono, processore rallentato 4 volte | 286–390 fps | 198 di giorno, 186 di notte |

In qualità media la versione precedente faceva 152–172 fps a terra e 109–113 dal Piazzale: le foto costano circa un decimo della velocità.

Il "telefono" è una simulazione: rallenta il processore, non la scheda grafica. Non ho provato su telefoni veri né su un PC medio.

| Peso | Misurato | Obiettivo |
|---|---|---|
| Per partire | 26,8–27,8 MB (5–8 s a 50 Mbit/s) | sotto 30 MB |
| Città completa | 58,0 MB (11–13 s); il sito intero, con le foto nitide, è di 94 MB | sotto 500 MB |
| File più grande | 3,2 MB | sotto 50 MB |

## Difetti trovati nell'ultimo giro e corretti
- A sinistra c'erano barre che sembravano un caricamento: tolte.
- Vicino a Ponte Vecchio alcuni blocchi inventati ostruivano la strada accanto al Corridoio Vasariano.
- In Firefox le foto finivano sui palazzi sbagliati.
- Il terreno bucava i muraglioni dell'Arno e faceva denti ai piedi dei muri a retta.
- Sotto il portico degli Uffizi un muro nascondeva le porte.
- I passanti si fermavano davanti agli occhi, anche al Piazzale.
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
5. **Qualità automatica.** Al primo avvio il sito cronometra qualche fotogramma vero e sceglie bassa, media o alta; se poi il dispositivo fatica cala prima la nitidezza e poi il grado. Il risultato vale tre giorni. Dal menu si può fissare a mano.
6. **Tre versioni delle facciate**: da vicino con il rilievo delle finestre, da lontano senza dettagli invisibili, leggera per i dispositivi deboli. È ciò che ha dimezzato il lavoro della scheda grafica.
7. **Si vede in prima persona**, anche nella corsa guidata e al Piazzale. Il tasto V mostra ancora il personaggio da fuori.
8. **Le case usano foto di case vere**, ma non della stessa casa: fotografie libere e raddrizzabili di ogni edificio del centro non esistono.
9. **Lo stickman si affaccia alla balaustra** quando si arriva al Piazzale, sul bordo dell'inquadratura, senza coprire i monumenti.
10. **Il punto panoramico** è l'angolo ovest della terrazza: misurando sul LiDAR è quello da cui gli alberi non coprono la città.
