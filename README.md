# Firenze 3D

Il centro di Firenze in 3D nel browser: a piedi, in bici o in auto, con il sole o di notte con le luci accese. In scala reale, con i dislivelli veri, fino al panorama di Piazzale Michelangelo.

![Il panorama dal Piazzale](immagini/panorama-soleggiato.jpg)
![Lo stesso panorama di notte](immagini/panorama-notte.jpg)
![Piazza del Duomo](immagini/duomo.jpg)
![Le botteghe di Ponte Vecchio](immagini/ponte-vecchio.jpg)

**Apri il sito:** https://marvinbonazzo.github.io/firenze-3d/

## Comandi
| Tasto | Cosa fa |
|---|---|
| W A S D | Muovi |
| Shift | Più veloce |
| Mouse | Guarda intorno |
| Rotella | Vola sopra i tetti e torna giù |
| 1 2 3 | A piedi, bici, auto |
| N | Soleggiato o Notte |
| B | Campanello |
| V | Prima o terza persona |
| M | Mappa |
| P | Foto e link da condividere |
| Esc | Menu |

La qualità grafica è automatica: al primo avvio il sito cronometra il dispositivo e sceglie da solo. Si può cambiare dal menu.

Su telefono: levetta a sinistra per muoversi, trascina a destra per guardare, due dita per volare.

## Aprirlo sul proprio computer
Serve [Node.js](https://nodejs.org) 22 o successivo.

```bash
npm install
npm run dev
```

## Documenti
- [PIANO.md](PIANO.md): fasi, decisioni e misure
- [DATI.md](DATI.md): fonti, licenze, cosa è misurato e cosa è verosimile
- [ISPIRAZIONE.md](ISPIRAZIONE.md): cosa ho imparato da Zürich Live

## Fonti e licenze dei dati
- Comune di Firenze, Open Data (LiDAR 2023, alberi, ponti, muri, arredi): CC BY 4.0, dati rielaborati
- © OpenStreetMap contributors: [ODbL 1.0](https://www.openstreetmap.org/copyright). I dati della città ricavati da OpenStreetMap, in `public/d`, restano sotto ODbL
- Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved
- Facciate, botteghe e monumenti: 43 foto di Wikimedia Commons (Sailko, CC BY 3.0; Zairon, CC BY 4.0; Jebulon e Álvaro de la Paz Franco, CC0), raddrizzate, ritagliate e ripulite. Elenco completo con i link in [src/foto.ts](src/foto.ts) e nei Crediti del sito
- Foto aeree 2023: Regione Toscana, CC BY 4.0, rielaborate
- Superfici e nuvole: Poly Haven, CC0
- Foglie degli alberi: ambientCG, CC0
- Motore 3D: Three.js, MIT
