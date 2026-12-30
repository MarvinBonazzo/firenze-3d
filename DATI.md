# Dati usati: cosa ho trovato davvero

Tutto è stato scaricato in fase di preparazione. Il sito finito non interroga servizi esterni.

## Fonti

| Dato | Fonte | Licenza | Esito |
|---|---|---|---|
| Terreno (DTM LiDAR 2023, 0,5 m) | Comune di Firenze, `datigis.comune.fi.it/grid/MDT_LIDAR_2023_ASCII.zip` | CC BY 4.0 | Usato |
| Superfici (DSM LiDAR 2023, 0,5 m) | Comune di Firenze, `datigis.comune.fi.it/grid/MDS_LIDAR_2023_ASCII.zip` | CC BY 4.0 | Usato per altezze, forma dei tetti, comignoli, alberi |
| Alberi pubblici, ponti, spallette, muri, arredi, fontane, pali, aree pedonali | Comune di Firenze, `data.comune.fi.it` | CC BY 4.0 | Usati |
| **Modello 3D (DOM Mesh) UNESCO** | Scheda `b956f2a5-…` | **Non verificabile** | **Non usato** |
| Edifici, strade, nomi, negozi, tram, Arno | OpenStreetMap | ODbL 1.0 | Usato |
| Colline e orizzonte | Copernicus DEM GLO-30 (ESA/UE) | Licenza Copernicus, uso libero con attribuzione | Usato fuori dal LiDAR |
| Superfici (pietra, intonaco, marmo, coppi, lastricato, legno, corteccia, prato…) | Poly Haven | CC0 | 16 materiali fotografici con rilievo |
| **Facciate delle case** | 20 foto di via dei Servi, di Sailko, su Wikimedia Commons | CC BY 3.0 | 15 case vere raddrizzate e ripulite, ripetute con varianti in tutta la città |
| **Botteghe di Ponte Vecchio** | 14 foto di Sailko, su Wikimedia Commons | CC BY 3.0 | Una foto per bottega, stesa ai lati della via |
| **Fronti dei monumenti** | 9 foto di Zairon, Jebulon e Álvaro de la Paz Franco, su Wikimedia Commons | CC BY 4.0 e CC0 | Duomo, Campanile, Battistero, Palazzo Vecchio, Santa Croce, Santa Maria Novella, San Miniato |
| Foto aeree 2023 | Regione Toscana, servizio pubblico OFC_RT | CC BY 4.0 | Colori veri di tetti, prati, rive e colline |
| Nuvole | Poly Haven, `kloofendal_48d_partly_cloudy_puresky` | CC0 | Usate solo le nuvole: colori e sole li calcola il sito |
| Foglie | ambientCG, `LeafSet019` `LeafSet022` `LeafSet024` | CC0 | Ricomposte in quattro rami: latifoglia, cipresso, pino, olivo |
| Suoni | Nessuna: calcolati nel browser | – | – |

**Licenze.** Le schede di `opendata.comune.fi.it` indicate nella richiesta rispondevano con errore 500 (anche al controllo finale). Ho verificato la licenza dei LiDAR e degli altri livelli sul catalogo nazionale `dati.gov.it`, che li riporta come CC BY 4.0.

**Modello 3D UNESCO.** La scheda non si apre e nel catalogo nazionale non c'è. Senza licenza leggibile né file scaricabile non l'ho usato. Al suo posto, tetti e monumenti si basano sul DSM LiDAR 2023.

## Coordinate
- I LiDAR 2023 sono in EPSG:25832; OpenStreetMap è in gradi; alcuni livelli comunali hanno un sistema diverso e vengono convertiti leggendo il file `.prj`.
- Tutto finisce in un unico sistema metrico, EPSG:25832, con origine locale est 681567, nord 4849151 (vicino al Duomo).
- Allineamento tra OpenStreetMap e LiDAR controllato su Duomo, Ponte Vecchio e Piazzale: scarto di circa mezzo metro.

## Cosa è misurato e cosa è verosimile
| Misurato | Ricostruito in modo credibile |
|---|---|
| Terreno e dislivelli | Quale facciata sta su quale casa: le foto sono di case vere, ma di via dei Servi |
| Pianta e altezza degli edifici, falde dei tetti | Piani e botteghe dove OSM non dice nulla |
| Posizione dei monumenti e loro altezze principali | Lati e retro dei monumenti (modellati a mano, semplificati) |
| Facciate di sette monumenti e botteghe di Ponte Vecchio, da foto | Ordine delle botteghe lungo il ponte |
| 12.011 alberi pubblici del censimento comunale | 24.222 alberi riconosciuti dal LiDAR nel centro, 26.000 sulle colline |
| 518 lampioni presenti in OpenStreetMap | Circa 9.000 lampioni aggiunti lungo le strade |
| Nomi di strade e negozi | Dehors, bici, motorini e auto in sosta |
| Tracciati e fermate del tram (T1 e T2) | Orari del tram |

**Ponti.** Asse, larghezza e quota vengono dai dati comunali e dal LiDAR; le arcate sono modellate a mano. Per Ponte San Niccolò ho seguito le misure di [Structurae](https://structurae.net/en/structures/san-niccolo-bridge): arcata unica di 87,5 m, lunghezza 132 m.

**Cosa non ho trovato.** Nel catalogo non risulta un livello separato dei gradini né uno dei lampioni comunali: per le scale ho usato OpenStreetMap, per i lampioni la distribuzione descritta sopra.

## Il percorso in bici
Controllato su OpenStreetMap: 4,6 km, tutti collegati. Due avvertenze reali:
- alcuni tratti sono "bici a mano": circa 20 m di Via dei Calzaiuoli, parte di Piazza della Signoria, il centro di Ponte Vecchio e i raccordi sul Piazzale;
- circa 165 m di lungarno, tra gli Uffizi e Ponte Vecchio, sono in senso contrario a quello delle auto.

## Schede delle campane
Testi scritti per questo progetto. Date e fatti sono stati controllati su più pagine (Visit Tuscany, Italia.it, Gallerie degli Uffizi, Musei del Bargello, Museo Galileo, Ministero della Cultura, Santa Maria Novella, Wikipedia). Dove le fonti non concordano ho evitato la data precisa: è il caso dell'arrivo degli orafi sul Ponte Vecchio (1593, 1594 o 1595) e della copia del David al Piazzale (1873 o 1875).

## Rilanciare la preparazione
Serve Python con `numpy scipy rasterio shapely pyshp pyproj pillow requests opencv-python`. Dalla cartella `scripts/`, in quest'ordine:
`00` `01` `02` (scaricano) → `03` terreno → `16` foto aeree → `17` facciate → `18` foto dei monumenti → `04` tetti → `05` edifici → `06` suolo → `11` monumenti → `13` muri → `07` oggetti → `08` luce → `09` texture → `10` finestre → `15` cielo e foglie → `14` mappa → `12` esporta → `19` crediti delle foto.

Le foto di Wikimedia Commons vanno messe a mano in `dati/foto/`: titolo, autore, licenza e pagina di ognuna sono in `src/foto.ts` e nei Crediti del sito. Gli strumenti in `scripts/facciate/` vengono da un altro progetto dello stesso autore, `permesso-gioco`; le foto sono state riscaricate dagli originali.
