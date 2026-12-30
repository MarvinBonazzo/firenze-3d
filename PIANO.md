# Piano

Su richiesta non mi sono fermato ai due punti di controllo: ho proseguito fino alla pubblicazione, controllando ogni fase con screenshot.

- [x] **1. Studio e dati.** Riferimento in `ISPIRAZIONE.md`, fonti e licenze in `DATI.md`.
- [x] **2. Prototipo.** Terreno, Arno, volumi di tutta l'area, vista dal Piazzale, prime versioni di Soleggiato e Notte.
- [x] **3. Zona campione** Signoria–Ponte Vecchio: facciate, tetti, selciato, luci.
- [x] **4. Tutta l'area.** Facciate e tetti ovunque, 25 monumenti modellati, lampioni, alberi, arredi, persone, veicoli, tram, audio, campane, mappa, menu, telefono.
- [x] **5. Rifinitura.** Screenshot critici, confronto con foto reali, misura degli fps e dei pesi, pubblicazione.
- [x] **6. Grafica più realistica** (seconda richiesta). Materiali, luce, ombre, finestre, alberi, acqua e cielo rifatti; stickman al posto del personaggio; qualità automatica.
- [x] **7. Realismo del posto e prima persona** (terza richiesta). Foto vere su case, botteghe e monumenti; visuale in prima persona ovunque; tolto il finto caricamento a sinistra; rifatte le strade intorno a Ponte Vecchio.
- [x] **8. Fedeltà alla vera Firenze** (quarta richiesta). Piazza della Repubblica con l'Arcone e i portici percorribili, facciate vere per altre cinque chiese e per Pitti, fronte degli Uffizi sull'Arno, Loggia del Mercato Nuovo, Bargello, statue da scansioni 3D. Partenza dal Lungarno, bici e velocità visibili, menu dei luoghi, passanti in coppia, musica nuova, niente auto.

## Misure (sito compilato, Mac con chip M4, limite dei 60 fps tolto)
| Prova | Posti a terra | Piazzale |
|---|---|---|
| Qualità alta, 1920×1080 | 84–120 fps | 69 di giorno, 72 di notte |
| Qualità media, 1920×1080 | 81–125 fps | 72 di giorno, 68 di notte |
| Qualità bassa, 1920×1080 | 69–134 fps | 75 di giorno, 60 di notte |
| Qualità bassa, schermo da telefono, processore rallentato 4 volte | 176–240 fps | 120 di giorno, 111 di notte |

Il Mac aveva altri programmi pesanti aperti: i numeri sono più bassi di quelli della fase 7 (93–97 dal Piazzale in media). Misurando le due versioni alternate, nello stesso momento e con tutte le foto nitide caricate, vanno alla pari.

Il "telefono" è una simulazione: rallenta il processore, non la scheda grafica. Non ho provato su telefoni veri né su un PC medio.

| Peso | Misurato | Obiettivo |
|---|---|---|
| Per partire | **67,8 MB** in qualità media (12,8 s a 50 Mbit/s), 59,0 MB in bassa (11,4 s) | sotto 30 MB: **superato apposta** |
| Sito intero | 132 MB | sotto 500 MB |
| File più grande | 6 MB circa | sotto 50 MB |

Nella fase 7 si partiva con 28 MB e il resto arrivava camminando: era il "caricamento" visibile. Ora la città arriva tutta prima di aprire, e dopo l'apertura non compare più nessun pezzo (0 su 523, in Chrome e in Firefox).

## Difetti corretti nella fase 8
- **Errore mio nella versione precedente:** quattro monumenti mostravano la foto di un altro, e un muro risultava a strisce: sembrava un caricamento ai lati dello schermo. Ora ogni monumento chiede la sua foto per nome.
- La città appariva a pezzi mentre si partiva: ora si apre solo quando è completa.
- Il Bargello era una casa gialla con una torre: ora è il palazzo in pietra con bifore e merli, alto come nel rilievo.
- Dieci punti di arrivo del menu inquadravano un muro o il lato sbagliato: rifatti e fotografati uno per uno, di giorno e di notte.
- Sul telefono il nome della via, il menu e la corsa guidata si sovrapponevano.
- Santa Maria Novella aveva la facciata sbagliata.
- Alla partenza, accanto al parapetto, c'era una buca con la pietra stirata.
- Le persiane viste da lontano erano a puntini.
- L'acqua delle fontane non si disegnava bene.
- Un angolo degli Uffizi usciva sulla strada, e la corsa guidata ci passava dentro.

## Difetti corretti nella fase 7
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
- Sostituire le statue composte a mano, se usciranno scansioni con licenza libera.

## Decisioni che cambiano il risultato
1. **Gli edifici non vengono mai scaricati via.** Si caricano dal più vicino al più lontano e restano: il panorama non perde pezzi.
2. **Sole e luna stanno nella stessa direzione**, così le ombre precalcolate valgono per entrambe le atmosfere.
3. **Risoluzione che si adatta.** Se il dispositivo fatica, cala la nitidezza, non gli edifici.
4. **Rumori e campane calcolati nel browser**; la musica invece è vera, di Kevin MacLeod (CC BY 4.0), e si scarica solo se si accende l'audio.
5. **Qualità automatica.** Al primo avvio il sito cronometra qualche fotogramma vero e sceglie bassa, media o alta; se poi il dispositivo fatica cala prima la nitidezza e poi il grado. Il risultato vale tre giorni. Dal menu si può fissare a mano.
6. **Tre versioni delle facciate**: da vicino con il rilievo delle finestre, da lontano senza dettagli invisibili, leggera per i dispositivi deboli. È ciò che ha dimezzato il lavoro della scheda grafica.
7. **Si vede in prima persona**, anche nella corsa guidata e al Piazzale. Il tasto V mostra ancora il personaggio da fuori.
8. **Le case usano foto di case vere**, ma non della stessa casa: fotografie libere e raddrizzabili di ogni edificio del centro non esistono.
9. **Lo stickman si affaccia alla balaustra** quando si arriva al Piazzale, sul bordo dell'inquadratura, senza coprire i monumenti.
10. **Niente auto**, né da guidare né in strada: si va a piedi o in bici. I vecchi link salvati in auto si aprono a piedi.
11. **Blender non serve al sito:** le scansioni si alleggeriscono e si mettono in posa durante la preparazione, con strumenti Python; il browser riceve il modello già pronto.
12. **Il punto panoramico** è l'angolo ovest della terrazza: misurando sul LiDAR è quello da cui gli alberi non coprono la città.
