"""Palazzi noti con la LORO facciata: una foto ciascuno, raddrizzata con quattro punti, ripulita e misurata.
Misure in metri del riquadro raddrizzato: u orizzontale, v dal terreno. campate = bordi, piani = marcapiani, forme = (tipo, u0, v0, u1, v1, rilievo)."""
import os, sys, cv2, numpy as np
from PIL import Image
RAD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); FOTO = f"{RAD}/dati/foto"
W, H = 1024, 1536
lin = lambda x: np.where(x / 255. <= .04045, x / 255. / 12.92, ((x / 255. + .055) / 1.055) ** 2.4)
srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.clip(l, 1e-6, 1) ** (1 / 2.4) - .055) * 255
RQ = lambda W, H, x=0., y=0.: [(x, y), (x + W, y), (x + W, y + H), (x, y + H)]
def serie(centri, L):         # la stessa finestra ripetuta: (tipo, meta' larghezza sx, dx, v0, v1, rilievo)
    return [(t, c - a, v0, c + b, v1, e) for c in centri for t, a, b, v0, v1, e in L]
F_ = "Piazza_della_repubblica"
V = {
 "rinascente": dict(foto=F_ + "_palazzo_della_rinascente", px=[(905, 2290), (2822, 2262), (2812, 800), (922, 742)], m=RQ(33.6, 22.6), campate=[1.55, 6.1, 10.65, 15.2], piani=[0, 5.3, 10.0, 15.0, 19.9, 22.75],
   copia=[((10.42, -.2, 15.3, 5.35), (5.87, -.2), 1), ], piede=(1.55, 1.5),
   forme=[("r", 0, 19.55, 40, 20.05, .16), ("r", 0, 14.65, 40, 15.15, .16), ("r", 0, 8.8, 40, 10.05, .22), ("r", 0, 21.95, 40, 22.8, .28)] + [("r", c - .42, 0, c + .42, 19.6, .12) for c in (1.5, 6.2, 10.72, 15.25)]
     + serie((3.8, 8.4, 12.95), [("r", 1.45, 1.5, 18.15, 18.75, .20), ("r", 1.45, 1.5, 13.15, 13.9, .20), ("a", 1.1, 1.05, 15.15, 18.35, .06), ("a", 1.1, 1.05, 10.1, 13.3, .06), ("r", .62, .72, 20.2, 21.65, -.20), ("a", .66, .68, 15.2, 18.0, -.20), ("a", .68, .66, 10.1, 12.9, -.20)])
     + serie((2.88, 4.62, 7.5, 9.18, 12.02, 13.7), [("a", .78, .78, 5.3, 8.05, .05), ("a", .62, .60, 5.4, 7.82, -.20)]) + serie((3.72, 8.3, 12.8), [("a", 1.85, 1.75, 0, 4.75, .08), ("a", 1.48, 1.45, 0, 4.35, -.28)])),
 "savoy": dict(foto=F_ + "_7_palazzo_savoia_01", px=[(1010, 2215), (3190, 2215), (3190, 660), (1010, 945)], m=[(4, 0), (52, 0), (52, 23), (4, 23)], campate=[25.7, 31.5, 37.0, 42.7], piani=[0, 5.6, 9.2, 14.95, 22.35, 25.05],
   copia=[((36.9, -.3, 43.2, 5.75), (31.1, -.3), 1), ((25.5, 9.75, 31.2, 11.05), (36.9, 9.7), 1), ((38.2, 6, 38.2, 6), (30, 6), 1)], piede=(2.95, 2.9),
   forme=[("r", 0, 22.0, 60, 23.0, .28), ("r", 0, 8.6, 60, 9.7, .16), ("r", 0, 9.7, 60, 10.9, .24)] + [("r", c - .5, 0, c + .5, 22, .10) for c in (25.7, 31.5, 37.0, 42.7)]
     + serie((28.75, 34.5, 40.25), [("r", 1.65, 1.6, 18.8, 20.2, .28), ("r", .75, .7, 23.0, 24.5, -.18), ("r", .72, .72, 20.2, 21.45, -.20), ("r", .72, .72, 15.2, 17.2, -.20), ("a", 1.3, 1.3, 10.9, 14.2, .08), ("r", 1.8, 1.75, 14.0, 14.7, .18), ("a", .78, .78, 10.9, 13.5, -.20), ("r", .72, .70, 6.0, 8.0, -.20), ("r", 1.55, 1.5, 0, 5.1, -.28)])),
 "giubbe_grigio": dict(foto=F_ + "_2_3_4", px=[(478, 2110), (3375, 2110), (3362, 900), (478, 895)], m=RQ(58.2, 22.4), campate=[31.15, 35.62, 40.1], piani=[0, 5.9, 8.8, 12.95, 16.9, 22.45],
   copia=[((31.0, -.4, 35.62, 6.6), (35.55, -.4), 1), ((35.5, -.4, 36.9, 4.4), (40.0, -.4), -1), ((31.0, -.4, 32.3, 4.4), (40.0, -.4), -1)], piede=(1.6, 1.5),
   forme=[("r", 0, 21.35, 70, 22.5, .26), ("r", 0, 16.75, 70, 17.3, .14), ("r", 0, 8.6, 70, 9.8, .14)] + [("r", c - .5, 9.8, c + .5, 21, .08) for c in (31.15, 35.62, 40.1)]
     + serie((33.45, 37.92), [("r", 1.0, 1.0, 20.35, 20.85, .12), ("r", .95, .95, 12.35, 12.95, .16), ("r", 1.1, 1.1, 17.4, 18.05, .16), ("r", .66, .66, 18.15, 20.15, -.20), ("r", .66, .66, 13.95, 15.95, -.20), ("r", .66, .66, 9.9, 12.15, -.20), ("r", .6, .62, 6.75, 8.0, -.20), ("a", 1.25, 1.2, 0, 5.15, -.24)])),
 "giubbe_giallo": dict(foto=F_ + "_2_3_4", px=[(478, 2110), (3375, 2110), (3362, 900), (478, 895)], m=RQ(58.2, 22.4), margine=8., campate=[42.1, 46.9, 51.4, 56.4], piani=[0, 5.9, 8.8, 12.95, 16.9, 22.45],
   copia=[((c, -.4, c + 4.55, 6.3), (35.55, -.4), 1, (1.02, .97, .86)) for c in (42.0, 46.55, 51.1)] + [((55.3, -.4, 57.4, 6.3), (37.15, -.4), -1, (1.02, .97, .86))] + [((c, -.4, c + 1.4, 4.4), (40.0, -.4), -1, (1.02, .97, .86)) for c in (42.0, 46.45, 51.0)], piede=(1.6, 1.5),
   forme=[("r", 0, 21.35, 70, 22.5, .26), ("r", 0, 16.75, 70, 17.3, .10), ("r", 0, 8.7, 70, 9.2, .10)] + serie((44.72, 49.2, 53.75), [("r", 1.2, 1.2, 20.6, 21.0, .12), ("r", 1.2, 1.2, 16.0, 16.45, .12), ("r", 1.2, 1.2, 12.4, 13.0, .16), ("r", .66, .66, 18.2, 20.25, -.20), ("r", .66, .66, 13.95, 16.0, -.20), ("r", .66, .66, 9.9, 12.2, -.20), ("r", .62, .62, 6.8, 8.05, -.20)])
     + serie((44.35, 48.9, 53.45), [("a", 1.25, 1.2, 0, 5.15, -.24)])),
 "gilli": dict(foto="Firenze_colonna_dell_abbondanza_o_della_dovizia_00", px=[(0, 4330), (850, 4330), (850, 900), (0, 990)], m=RQ(8, 25), campate=[.02, 4.15, 8.25], piani=[0, 9.0, 14.3, 18.65, 24.85],
   copia=[((6.35, 18.9, 8.3, 25.2), (6.35, 18.9), -1), ((4.35, -.3, 8.3, 7.9), (.2, -.3), 1), ((0, 9.3, 4.1, 10.1), (4.2, 9.3), 1)], piede=(4.35, 4.3),
   forme=[("r", -1, 23.3, 20, 24.9, .28), ("r", -1, 18.5, 20, 18.9, .10), ("r", -1, 14.2, 20, 14.6, .10), ("r", -1, 9.2, 20, 10.2, .26), ("r", -1, 7.7, 20, 8.6, .10), ("r", -.5, 0, .1, 7.7, .16), ("r", 3.75, 0, 4.5, 7.7, .16), ("r", 7.95, 0, 9, 7.7, .16)]
     + serie((2.02, 6.35), [("r", 1.2, 1.2, 21.1, 21.6, .14), ("r", 1.25, 1.25, 17.3, 18.1, .16), ("r", 1.45, 1.45, 12.5, 13.6, .18), ("r", .58, .60, 18.9, 20.95, -.20), ("r", .60, .62, 14.7, 17.0, -.20), ("r", .62, .62, 10.2, 12.15, -.20)]) + serie((2.18, 6.33), [("a", 1.55, 1.5, 0, 7.4, .06), ("a", 1.2, 1.2, 0, 7.05, -.24)])),
}
# arcone di Piazza della Repubblica: meta' sinistra e destra (u = metri dal bordo, asse a 12,75) e due campate delle ali; la foto e' frontale, quindi basta una scala
_A = "Piazza_della_Repubblica_Palazzo_dell_Arcone_di_Piazza_data_1895_dopo_restauri_2022_01"; _p = lambda s, z: (2650 + 99. * s, 3990 - 109.3 * z)
_arco = lambda lato: dict(foto=_A, px=[_p(a, b) for a, b in ((-12.75 + lato, 0), (lato, 0), (lato, 34), (-12.75 + lato, 34))], m=RQ(12.75, 34), campate=[0., 12.75], piani=[0, 10.9, 12.2, 21.0, 25.9, 34.2], margine=.0, copia=[], piede=(2.5, 2.42), pari=.0, chiaro=.36,
   statue=[(-13, 26.6, 13, 32.)], u0=-12.75 + lato, forme=[])
V["arco_sx"] = _arco(0.); V["arco_dx"] = _arco(12.75)
V["arco_sx"]["forme"] = [("r", 1.1, .1, 3.4, 4.9, -.2)] + [("r", 2.55, z0, 4.0, z1, -.20) for z0, z1 in ((12.6, 14.9), (17.2, 19.0))]; V["arco_dx"]["forme"] = [("r", 8.9, z0, 10.2, z1, -.20) for z0, z1 in ((12.6, 14.9), (17.2, 19.0))]
V["ala"] = dict(foto=_A, px=[(156, 3985), (1438, 3985), (1438, 1113), (156, 1113)], m=RQ(12.4, 26.5), campate=[0., 6.2, 12.4], piani=[0, 10.6, 15.6, 19.4, 24.0, 26.5], margine=.0, copia=[((11.9, 0, 12.4, 19.5), (.52, 0), -1), ((11.9, 19.5, 12.4, 26.5), (5.75, 19.5), 1), ((5.6, 0, 6.9, 5.2), (5.6, 5.2), 0)], piede=(2.7, 2.62), pari=.0, chiaro=.36,
   forme=serie((3.35, 9.5), [("r", .62, .62, 10.95, 13.35, -.20), ("r", .62, .62, 15.95, 17.5, -.20), ("r", .62, .62, 19.95, 22.1, -.20)]))
# ---------------------------------------------------------------- facciate delle chiese, Pitti e il Grand Hotel Minerva
# s in metri da sinistra guardando la chiesa, v dal sagrato; larghezze dalla mappa, altezze dal rilievo laser. "sagoma" = profilo del muro
_Z = "Firenze_"; _sl = lambda c, lato: dict(foto=_Z + "Basilica_di_San_Lorenzo_Esterno_Facciata_2", px=[(480, 2420), (3467, 2420), (3307, 455), (640, 455)], m=RQ(31.6, 23.9), campate=c, piani=[0, 5.3, 10.6, 16, 21.3, 26.7], margine=22., piede=(1.25, .8), pari=.15, chiaro=.3,
   copia=[((28.5, .2, 29.9, 2.8), (27.0, .2), 1), ((4.3, -.3, 7.9, 6.4), (26.4, -.3), -1)], forme=[("R", 14.1, .2, 16.8, 5.6, -.28), ("R", 23.2, .2, 25.9, 5.2, -.28), ("R", 4.6, .2, 7.4, 5.2, -.28), ("A", 12.7, 16.4, 17.9, 21.4, -.10)])
V["slorenzo_sx"] = _sl([0., 15.8], 0); V["slorenzo_dx"] = _sl([15.8, 31.6], 1)
V["smarco"] = dict(foto=_Z + "san_marco_facciata_02", px=[(512, 4290), (2914, 4290), (2910, 1600), (520, 1600)], m=RQ(20.9, 23.), campate=[-1.1, 22.], piani=[0, 6.4, 12.9, 18, 24, 32.0], piede=(1.0, .92), pari=.0, chiaro=.5,
   copia=[((4.9, 2.2, 6.5, 5.55), (4.9, 5.55), 1), ((5.0, .9, 5.7, 2.4), (5.75, .9), 1), ((-1.1, -.3, 4.45, 12.75), (22., -.3), -1), ((14.3, -.3, 16.75, 13.9), (6.6, -.3), -1)] + [((9.4, .75 * k, 11.45, .75 * k + .76), (9.4, 2.27), 1) for k in range(3)],
   forme=[("r", -1.2, 22.3, 22.1, 23.3, .32), ("r", -1.2, 12.9, 22.1, 13.7, .28), ("r", 3.0, 27.9, 17.9, 28.9, .3)] + [("r", c - .72, 0, c + .72, 22.2, .1) for c in (.85, 4.95, 6.6, 14.4, 16.0, 20.0)] + [("r", 9.35, 14.0, 11.5, 18.1, -.24), ("R", 8.75, 0, 12.1, 6.1, -.26)] + [("A", c - .95, 4.6, c + .95, 7.7, -.12) for c in (3.05, 17.8)])
V["ognissanti"] = dict(foto=_Z + "Chiesa_dei_San_Salvatori", px=[(1500, 2633), (2498, 2633), (2490, 1630), (1515, 1630)], m=RQ(16.4, 16.5), campate=[-.6, 17.], piani=[0, 5, 7.9, 12, 17.2, 23.0], piede=(2.2, 2.12), pari=.0, chiaro=.45,
   copia=[((8.95, 1.5, 9.95, 4.9), (7.45, 1.5), -1), ((10.4, 1.5, 17.0, 8.1), (6.0, 1.5), -1)],
   forme=[("r", -.6, 7.6, 17., 8.2, .28), ("r", -.6, 16.5, 17., 17.1, .28), ("a", 5.0, 7.7, 11.4, 10.2, .2), ("R", 6.7, 0, 9.7, 3.9, -.28), ("r", 2.0, 10.6, 3.7, 13.5, -.24), ("r", 12.9, 10.6, 14.6, 13.5, -.24), ("A", 7.2, 11.2, 9.0, 14.8, -.1), ("A", 1.9, 2.0, 3.8, 5.6, -.1), ("A", 12.8, 2.0, 14.7, 5.6, -.1)])
V["carmine"] = dict(foto=_Z + "Basilica_di_Santa_Maria_del_Carmine", px=[(1588, 2300), (2882, 2300), (2845, 610), (1605, 520)], m=[(0, .5), (21.9, .5), (21.6, 27.2), (.3, 27.)], campate=[0., 21.9], piani=[0, 6, 12, 18, 24, 30.4], piede=(1.1, .98), pari=.1, chiaro=.3,
   copia=[((15.0, .6, 16.1, 7.), (7.8, .6), -1), ((16.1, .6, 17.0, 6.2), (17.3, .6), 1), ((.2, .6, 5.0, 6.2), (21.7, .6), -1), ((5.0, .6, 6.5, 6.2), (17.3, .6), 1)],
   forme=[("r", 6.7, .4, 16.1, 9.4, .14), ("R", 9.2, .4, 13.2, 8.2, -.26), ("a", 9.9, 14.9, 12.7, 20.7, -.24)])
V["sfrediano"] = dict(foto=_Z + "Chiesa_di_San_Frediano", px=[(1683, 2140), (2790, 2140), (2790, 1075), (1683, 1075)], m=RQ(25.4, 25.2), campate=[0., 25.4], piani=[0, 5.6, 11.2, 16.8, 22.4, 28.0], piede=(1.55, 1.4), pari=.1, chiaro=.25,
   copia=[((2.2, 1.2, 3.6, 5.8), (3.65, 1.2), 1), ((-.1, -.3, 1.8, 16.), (6.2, -.3), 1), ((12.72, -.3, 23.6, 13.3), (12.68, -.3), -1), ((23.55, -.3, 25.5, 13.3), (6.2, -.3), 1), ((12.2, 4.75, 13.3, 9.6), (8.3, 4.75), 1)], forme=[("R", 11.2, 0, 14.0, 4.6, -.24), ("r", 11.7, 18.2, 13.9, 22.0, -.24)])
_q = 173.085 / 23
V["pitti"] = dict(foto=_Z + "Palazzo_Pitti_Esterno_2", px=[(2835, 2170), (3636, 2172), (3337, 545), (2727, 547)], m=RQ(2 * _q, 39.3), campate=[0., _q, 2 * _q], piani=[0, 13.4, 14.6, 25.9, 27.1, 39.3], margine=3., piede=(.35, .3), pari=.0, chiaro=.36, foschia=.16, tono=(1.04, .98, .80), satura=.9,
   copia=[((-.2 + k * 3.3, -.4, 3.2 + k * 3.3, 3.0), (2 * _q - 3.4, -.4), 1) for k in range(3)], forme=[("r", c * _q - .7, v0, c * _q + .7, v1, -.18) for c in (.5, 1.5) for v0, v1 in ((15.0, 18.7), (28.0, 31.0))] + [("r", .5 * _q - .8, 7.5, .5 * _q + .8, 10.8, -.18), ("r", 1.5 * _q - 1., 2.9, 1.5 * _q + 1., 6.8, -.18), ("r", -9, 13.3, 40, 14.6, .22), ("r", -9, 25.6, 40, 26.9, .22), ("r", -9, 37.9, 40, 39.4, .22)])
V["minerva"] = dict(foto=_Z + "Piazza_di_Santa_Maria_Novella_13", px=[(1418, 2105), (3738, 2105), (3715, 500), (1412, 500)], m=RQ(33.3, 22.7), campate=[0., 33.3], piani=[0, 4.2, 8.8, 13.5, 18.2, 22.7], margine=1., piede=(.7, .62), pari=.0, copia=[], forme=[("r", -1, 22.1, 40, 22.8, .28), ("r", -1, 4.0, 40, 4.25, .1)] + [("r", (x - 1418) / 69.7 - .52, (2105 - y1) / 70.7, (x - 1418) / 69.7 + .52, (2105 - y0) / 70.7, -.18) for X_, Y_ in (((1560, 1745, 1923, 2108), ((585, 695), (805, 900), (1010, 1135), (1280, 1430), (1565, 1725))), ((2470, 2745, 3005, 3255, 3530), ((590, 700), (930, 1040), (1175, 1315), (1560, 1725)))) for x in X_ for y0, y1 in Y_])
def foto(n): return cv2.cvtColor(cv2.imread(f"{FOTO}/" + [x for x in sorted(os.listdir(FOTO)) if x.startswith(n)][0]), cv2.COLOR_BGR2RGB)
def fai(k, ss=2, prova=False):
    """colore + vetri, rilievo, colore medio dell'intonaco"""
    q = V[k]; im = foto(q["foto"]); M = cv2.getPerspectiveTransform(np.float32(q["m"]), np.float32(q["px"])); u0, u1 = q["campate"][0], q["campate"][-1]; v0, v1 = q["piani"][0], q["piani"][-1]; mu = q.get("margine", 6.)
    # si raddrizza un riquadro piu' largo, per poter copiare pezzi puliti dalle campate vicine
    a0, a1, b0, b1 = u0 - mu, u1 + mu, v0 - .5, v1 + .5; ku, kv = W * ss / (u1 - u0), H * ss / (v1 - v0); k_ = min(ku, 260.), min(kv, 200.); w, h = int((a1 - a0) * k_[0]), int((b1 - b0) * k_[1])
    U, Q = np.meshgrid(a0 + (np.arange(w) + .5) / k_[0], b1 - (np.arange(h) + .5) / k_[1]); P = np.stack([U, Q, np.ones_like(U)], -1) @ M.T
    r = cv2.remap(im, (P[..., 0] / P[..., 2]).astype(np.float32), (P[..., 1] / P[..., 2]).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    X = lambda u: int(round((u - a0) * k_[0])); Y = lambda v: int(round((b1 - v) * k_[1]))
    for c in q["copia"]:
        (x0, y0, x1, y1), (s0, t0), sg = c[:3]; i0, i1, j0, j1 = X(x0), X(x1), Y(y1), Y(y0); n, m = i1 - i0, j1 - j0
        if n < 2 or m < 2 or not sg: continue
        si, sj = (X(s0) if sg > 0 else X(s0) - n), Y(t0 + y1 - y0); src = r[sj:sj + m, si:si + n].copy(); src = src if sg > 0 else src[:, ::-1]
        if src.shape != (m, n, 3): print(k, "copia fuori", c); continue
        if len(c) > 3: src = srgb(lin(np.clip(src, 0, 255)) * np.array(c[3]))
        f = max(4, min(m, n) // 25); g = np.minimum(np.minimum(np.arange(n) + 1, np.arange(n)[::-1] + 1)[None], (np.arange(m) + 1)[:, None]) / f; g = np.clip(g, 0, 1)[..., None]; r[j0:j1, i0:i1] = r[j0:j1, i0:i1] * (1 - g) + src * g
    for x0, y0, x1, y1 in q.get("statue", []):          # le statue bianche sono rifatte in tre dimensioni: qui si tolgono dalla foto
        i0, i1, j0, j1 = max(X(x0), 0), min(X(x1), w), Y(y1), Y(y0); a = r[j0:j1, i0:i1]; c = np.clip(a, 0, 255).astype(np.uint8); mm = ((c.min(-1) > 118) & (c.max(-1).astype(int) - c.min(-1) < 62)).astype(np.uint8); mm = cv2.morphologyEx(mm, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); k_i, lb, st, _ = cv2.connectedComponentsWithStats(mm)
        for t_ in range(1, k_i):
            if st[t_, 2] > 3.4 * k_[0] or st[t_, 4] < .02 * k_[0] * k_[1]: mm[lb == t_] = 0          # la lapide e i dettagli minuti restano
        r[j0:j1, i0:i1] = cv2.inpaint(c, cv2.dilate(mm, np.ones((13, 13), np.uint8)), 9, cv2.INPAINT_TELEA)
    r = r[Y(v1):Y(v0), X(u0):X(u1)]; r = cv2.resize(r, (W, H), interpolation=cv2.INTER_AREA); r = np.clip(r, 0, 255)
    if "piede" in q:                       # sotto quella quota nella foto c'e' la gente: si prolunga in basso il muro e la bottega subito sopra
        li, lo = q["piede"]; vv = v1 - (np.arange(H) + .5) / H * (v1 - v0); y = np.where(vv < li, H * (v1 - (lo + np.maximum(vv, 0) / li * (li - lo))) / (v1 - v0), np.arange(H) + .0).astype(np.float32); mx, my = np.meshgrid(np.arange(W, dtype=np.float32), y); s = vv < li
        b = cv2.remap(cv2.GaussianBlur(r, (0, 0), 1.), mx, my, cv2.INTER_LINEAR); rum = cv2.resize(np.random.default_rng(5).normal(0, 1, (H // 6, W // 6)).astype(np.float32), (W, H)); b = b * (1 + .05 * rum[..., None]); g = np.clip((li - vv) / .12, 0, 1)[:, None, None]; r = r * (1 - g) + b * g
    # luce pareggiata: le differenze lente (ombre larghe, vignettatura) si attenuano; l'intonaco va al tono giusto
    l = lin(r)
    if "foschia" in q:                      # foto grande e un po' velata: contrasto e tono resi uguali da un capo all'altro, cosi' il modulo si ripete senza fasce
        sg = W * q["foschia"]; m1 = cv2.GaussianBlur(l.astype(np.float32), (0, 0), sg, borderType=cv2.BORDER_REFLECT); v1_ = np.sqrt(np.maximum(cv2.GaussianBlur(((l - m1) ** 2).astype(np.float32), (0, 0), sg, borderType=cv2.BORDER_REFLECT).mean(-1), 1e-6))[..., None]; l = np.clip((l - m1) / v1_ * float(np.median(v1_)) * 1.15 + np.median(m1.reshape(-1, 3), 0) * np.array(q.get("tono", (1, 1, 1))), .004, 1)
    y = l @ np.array([.3, .6, .1]); med = cv2.GaussianBlur(np.minimum(y, .8).astype(np.float32), (0, 0), W / 4); t = float(np.median(med)); l = l * ((t / np.maximum(med, .02)) ** q.get("pari", .35))[..., None]; y = l @ np.array([.3, .6, .1]); alto = float(np.percentile(y[int(H * .05):int(H * .75)], 72)); l = l * q.get("chiaro", .56) / alto; g = (l @ np.array([.3, .6, .1]))[..., None]; l = g + (l - g) * q.get("satura", 1.); l = np.where(l > .7, .7 + (l - .7) * .4, l)
    im = np.clip(srgb(np.clip(l, 0, 1)), 0, 255).astype(np.uint8)
    # rilievo e vetri
    w_, h_ = W, H; z = np.zeros((h_, w_), np.float32); gv = np.zeros((h_, w_), np.float32); X = lambda u: (u - u0) / (u1 - u0) * w_; Y = lambda v: (v1 - v) / (v1 - v0) * h_; px = (u1 - u0) / w_, (v1 - v0) / h_
    for t_, a, b, c, d, e in q["forme"]:
        m = np.zeros((h_, w_), np.uint8)
        cieca = t_.isupper(); t_ = t_.lower()
        if t_ == "a": rr = min((c - a) / 2, d - b); n = np.linspace(0, np.pi, 40); Pq = [(X(a), Y(b)), (X(c), Y(b))] + [(X((a + c) / 2 + np.cos(s) * (c - a) / 2), Y(d - rr + np.sin(s) * rr)) for s in n]
        else: Pq = [(X(a), Y(b)), (X(c), Y(b)), (X(c), Y(d)), (X(a), Y(d))]
        cv2.fillPoly(m, [np.round(Pq).astype(np.int32)], 1); m = m > 0; z[m] = e; gv[m] = 1. if e < 0 and not cieca else 0.
    lum = lin(im.astype(np.float32)).mean(-1).astype(np.float32); sc = cv2.GaussianBlur(lum, (0, 0), 1.2); ch = im.astype(np.float32); fr = np.clip((cv2.GaussianBlur(ch[..., 2] - ch[..., 0], (0, 0), 1.5) + 12) / 16, 0, 1)      # vetro: scuro, oppure chiaro e freddo (tende e riflessi del cielo)
    gv = gv * np.maximum(np.clip((.17 - sc) / .09, 0, 1), fr * .85)
    zf = cv2.GaussianBlur(z, (0, 0), 1.); gy, gx = np.gradient(zf); fo = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255; fo = cv2.GaussianBlur(fo, (0, 0), .8) - cv2.GaussianBlur(fo, (0, 0), 6); fy, fx = np.gradient(fo * .03)
    n = np.stack([-(gx * .7 + fx) / px[0], (gy * .7 + fy) / px[1], np.ones_like(z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); N = np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, z / .64 + .5])
    col = np.median(l[int(H * .1):int(H * .7)][(y[int(H * .1):int(H * .7)] > alto * .75)], 0) * .56 / alto if False else np.array([.6, .58, .5]) if y.max() < .1 else np.median(l.reshape(-1, 3)[(l @ np.array([.3, .6, .1])).ravel() > q.get("chiaro", .56) * .8], 0)
    return k, np.dstack([im, np.clip(gv * 255, 0, 255).astype(np.uint8)]), (np.clip(N, 0, 1) * 255 + .5).astype(np.uint8), [float(c) for c in col]
if __name__ == "__main__":
    ks = sys.argv[1:] or list(V); R = []
    for k in ks: _, a, n, c = fai(k); print(k, a.shape, [round(x, 3) for x in c]); s = V[k]; w = int(700 * (s["campate"][-1] - s["campate"][0]) / (s["piani"][-1] - s["piani"][0])); R += [cv2.resize(x, (w, 700), interpolation=cv2.INTER_AREA) for x in (a[..., :3], a[..., 3:].repeat(3, 2))]
    Image.fromarray(np.concatenate(R, 1)).save(f"{RAD}/foto/palazzi.jpg", quality=88)
