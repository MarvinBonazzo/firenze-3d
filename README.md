# Firenze 3D

Il centro di Firenze in 3D nel browser, anche dal telefono: in bici o in volo sopra i tetti, di notte con le luci accese o con il sole. In scala reale, con i dislivelli veri, fino al panorama di Piazzale Michelangelo.

![La partenza, tra Battistero e Duomo](immagini/partenza.jpg)
![Ponte Vecchio dal fiume](immagini/ponte-vecchio.jpg)
![Lo stesso punto di notte](immagini/ponte-vecchio-notte.jpg)
![In volo sopra i tetti](immagini/volo.jpg)
![Il panorama dal Piazzale](immagini/panorama-soleggiato.jpg)
![Il panorama di notte](immagini/panorama-notte.jpg)
![Piazza della Repubblica](immagini/repubblica.jpg)
![Santa Maria Novella](immagini/santa-maria-novella.jpg)

**Apri il sito:** https://marvinbonazzo.github.io/firenze-3d/

## Comandi
| Tasto | Cosa fa |
|---|---|
| W A S D | Muovi |
| Mouse | Guarda intorno |
| 1 | Vola sopra i tetti |
| 2 | Torna in bici |
| Rotella, E, Q | In volo: sali e scendi |
| Shift | In volo: più veloce |
| L | Mostra o nasconde il menu dei luoghi |
| N | Soleggiato o Notte |
| V | Prima o terza persona |
| M | Mappa |
| P | Foto e link da condividere |
| Esc | Menu |

Si parte di notte, in bici, davanti a Duomo e Battistero, con una corsa guidata vista da fuori: appena prendi i comandi si passa in prima persona.

La qualità grafica è automatica: al primo avvio il sito cronometra il dispositivo e sceglie da solo. Si può cambiare dal menu.

Su telefono: levetta a sinistra per muoversi, trascina a destra per guardare, frecce per salire e scendere in volo. Italiano e inglese si cambiano con i tasti IT ed EN in alto.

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
- Facciate, botteghe, chiese e monumenti: 52 foto di Wikimedia Commons (Sailko, CC BY 3.0; Zairon, CC BY 4.0; Jebulon e Álvaro de la Paz Franco, CC0), raddrizzate, ritagliate e ripulite. Elenco completo con i link in [src/foto.ts](src/foto.ts) e nei Crediti del sito
- Foto aeree 2023: Regione Toscana, CC BY 4.0, rielaborate
- Statue: scansioni 3D di calchi storici dello Statens Museum for Kunst (Copenaghen), pubblico dominio, da Wikimedia Commons; alleggerite, combinate e rimesse in posa
- Musica: “Morning”, “Canon in D for Two Renaissance Harps”, “Suonatore di Liuto”, “Midnight Tale” di Kevin MacLeod ([incompetech.com](https://incompetech.com)), CC BY 4.0; ricodificate, volume uniformato
- Superfici e nuvole: Poly Haven, CC0
- Foglie degli alberi: ambientCG, CC0
- Motore 3D: Three.js, MIT
