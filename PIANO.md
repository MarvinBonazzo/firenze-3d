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
- [x] **9. Immagine ferma, Ponte Vecchio e cadute** (quinta richiesta). Tolto lo sdoppiamento delle facciate in movimento; Ponte Vecchio rifatto con le misure del LiDAR e due foto vere; muri, rive e imbocchi dei ponti corretti; partenza da Duomo e Battistero in terza persona, prima persona quando si guida; passanti più semplici.

## Misure (sito compilato, Mac con chip M4, limite dei 60 fps tolto)
| Prova | Posti a terra | Piazzale |
|---|---|---|
| Qualità alta, 1920×1080 | 63–103 fps | 54–56 di giorno, 54–55 di notte |
| Qualità media, 1920×1080 | 86–125 fps | 75 di giorno, 70 di notte |
| Qualità bassa, 1920×1080 | 85–132 fps | 74 di giorno, 70 di notte |
| Qualità bassa, schermo da telefono, processore rallentato 4 volte | 176–240 fps | 120 di giorno, 111 di notte |

Il Mac aveva altri programmi pesanti aperti. In qualità alta il Piazzale resta sotto l'obiettivo dei 60: nello stesso momento la versione della fase 8 faceva 52 e 55, quindi non è un peggioramento di questa. La riga del telefono è della fase 8 e non è stata rimisurata.

Il "telefono" è una simulazione: rallenta il processore, non la scheda grafica. Non ho provato su telefoni veri né su un PC medio.

| Peso | Misurato | Obiettivo |
|---|---|---|
| Per partire | **68,2 MB** in qualità media (12,6 s a 50 Mbit/s) | sotto 30 MB: **superato apposta** |
| Sito intero | 133 MB | sotto 500 MB |
| File più grande | 6 MB circa | sotto 50 MB |

Nella fase 7 si partiva con 28 MB e il resto arrivava camminando: era il "caricamento" visibile. Ora la città arriva tutta prima di aprire, e dopo l'apertura non compare più nessun pezzo (0 su 523, in Chrome e in Firefox).

## Difetti corretti nella fase 9
- **"Sembra che carichi due volte" ai lati:** non era un caricamento. Le facciate avevano un rilievo finto che si ricalcolava a ogni passo, e ai lati dello schermo i muri si sdoppiavano. Tolto. Inoltre la qualità automatica cambiava mentre si guidava: ora si decide prima di aprire. Misura (`strumenti/stabile.mjs`): la superficie che cambia colore a ogni passo è 0,02% di giorno e 0,01% di notte.
- **Muri, fiume, ponti:** la mappa di dove si può passare ora si ricava da ciò che è disegnato (`scripts/percorribile.py`): non si entra nei muri e non si scende sulle rive basse. Il terreno arriva a filo degli imbocchi dei ponti. Prova (`strumenti/cadute.mjs`): 899 spostamenti a caso a piedi e in bici, 0 cadute e 0 muri attraversati. In 3 casi la bici, incastrata, viene rimessa in strada qualche metro più in là.
- **Corsa guidata:** passava a filo di colonne e spigoli; ora sta ad almeno 60 cm da ogni ostacolo e non trova gradini.
- **Passanti:** circa 790 triangoli a testa invece di 2.170.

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
7. **La corsa guidata si vede da fuori, la guida in prima persona.** Il passaggio avviene appena si prendono i comandi. Il tasto V cambia vista quando si vuole.
8. **Le case usano foto di case vere**, ma non della stessa casa: fotografie libere e raddrizzabili di ogni edificio del centro non esistono.
9. **Lo stickman si affaccia alla balaustra** quando si arriva al Piazzale, sul bordo dell'inquadratura, senza coprire i monumenti.
10. **Niente auto**, né da guidare né in strada: si va a piedi o in bici. I vecchi link salvati in auto si aprono a piedi.
11. **Blender non serve al sito:** le scansioni si alleggeriscono e si mettono in posa durante la preparazione, con strumenti Python; il browser riceve il modello già pronto.
12. **Il punto panoramico** è l'angolo ovest della terrazza: misurando sul LiDAR è quello da cui gli alberi non coprono la città.
