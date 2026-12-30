# foto, punti in pixel (basso-sx, basso-dx, alto-dx, alto-sx) e le stesse posizioni in metri sul fronte
Z0 = 48.2
R4 = lambda W, y0, y1, x0=0.: [(x0, y0), (W - x0, y0), (W - x0, y1), (x0, y1)]
B_ = "Firenze_Battistero_di_San_Giovanni_Esterno_"
FRONTI = {
 "batt_est": dict(foto=B_ + "07", W=14.0, H=23.6, px=[(449, 1493), (1469, 1487), (1365, 65), (563, 93)], m=R4(14, 1.65, 23.5), specchio=2.12, chiaro=.50),
 "batt_porta": dict(foto=B_ + "08", W=14.0, H=23.6, px=[(455, 1490), (1463, 1490), (1357, 104), (564, 110)], m=R4(14, 1.65, 23.5), specchio=1.95, chiaro=.50, tappa=[((2.55, 1.9, 3.6, 2.75), (2.55, 2.9, 1))]),
 "batt_liscio": dict(foto=B_ + "09", W=14.0, H=23.6, px=[(785, 1400), (1705, 1410), (1530, 130), (805, 100)], m=R4(14, 1.75, 23.5), specchio=2.1, chiaro=.50),
 "camp_b": dict(foto="Cathedralis", W=15.9, H=28.0, px=[(405, 2600), (970, 2600), (899, 400), (546, 400)], m=R4(15.9, 2.5, 78.3), specchio=1.35, chiaro=.42, satura=1.15, tappa=[((8.55, 0, 11.7, 6.6), (4.05, 0, 1)), ((11.6, 0, 15.9, 2.35), (0, 0, -1)), ((13.15, 8.2, 13.7, 10.6), (2.2, 8.2, 1)), ((13.1, 20.6, 13.7, 22.1), (13.1, 22.2, 1))], cielo=[(.15, 0), (15.9, 0), (15.8, 28), (.15, 28)]),
 "camp_a": dict(foto="Cathedralis", W=15.9, H=57.0, y0=28.0, px=[(405, 2600), (970, 2600), (899, 400), (546, 400)], m=R4(15.9, 2.5, 78.3), chiaro=.42, satura=1.15, cielo=[(.45, 0), (15.6, 0), (15.6, 52), (15.8, 57), (0.1, 57), (.45, 52)]),
 "duomo_b": dict(foto="Fa_ade", W=45.0, H=26.0, px=[(80, 2290), (1880, 2300), (1255, 135), (520, 440)], m=[(1.7, .6), (45, .6), (34.0, 49.2), (12.5, 49.2)], specchio=1.05, chiaro=.38, satura=1.1, tappa=[((0, 0, 1.8, 26.0), (43.2, 0, -1)), ((1.75, 0, 3.0, 2.05), (3.2, 0, 1)), ((4.5, 0, 5.8, 2.05), (3.1, 0, 1)), ((14.4, 0, 16.0, 2.4), (30.6, 0, -1)), ((36.6, 0, 38.0, 1.8), (36.6, 1.9, 1)), ((38.2, .5, 39.6, 1.6), (38.2, 1.8, 1)), ((20.8, .5, 22.0, 1.5), (20.8, 1.6, 1))]),
 "duomo_a": dict(foto="Fa_ade", W=45.0, H=26.0, y0=26.0, tappa=[((0, 0, 1.8, 4.0), (43.2, 0, -1))], cielo=[(0, 0), (45, 0), (45, 5.0), (41.9, 5.0), (41.8, 4.3), (34.4, 4.3), (33.4, 6), (33.4, 16), (34, 18), (34, 23.0), (29.5, 23.0), (29.3, 22.0), (21.7, 25.2), (13.8, 21.6), (12.6, 22.8), (8.2, 22.7), (8.4, 20.8), (9.8, 18), (10.1, 5), (9, 4.7), (8.8, 3.7), (0, 4.0)], px=[(80, 2290), (1880, 2300), (1255, 135), (520, 440)], m=[(1.7, .6), (45, .6), (34.0, 49.2), (12.5, 49.2)], chiaro=.38, satura=1.1),
 "smn": dict(foto="Firenze_Basilica_di_Santa_Maria_Novella", W=34.0, H=33.6, px=[(366, 1392), (1758, 1392), (1722, 700), (380, 700)], m=R4(34, 0, 17.3), chiaro=.42,
   tappa=[((4.8, 1.0, 11.7, 2.6), (22.3, 1.0, -1)), ((0, .6, 2.35, 2.95), (0, 3.0, 1)), ((2.35, 1.0, 4.9, 2.95), (29.1, 1.0, -1)), ((31.9, .8, 34, 1.8), (31.9, 2.3, 1)), ((30.3, 1.0, 31.7, 1.7), (26.6, 1.0, 1))],
   cielo=[(0, 0), (34, 0), (34, 17.3), (32.2, 17.6), (32.1, 18.9), (30.6, 20.0), (27.5, 21.6), (25.9, 23.4), (25.8, 24.6), (24.8, 24.9), (24.8, 27.5), (25.6, 28.0), (25.6, 28.6), (17.1, 33.0), (8.4, 28.5), (8.5, 27.9), (9.1, 27.5), (9.1, 24.6), (8.2, 24.5), (8.0, 23.3), (6.4, 21.5), (3.6, 20.1), (1.8, 18.8), (1.8, 17.5), (0, 17.3)]),
 "scroce": dict(foto="Firenze_Basilica_di_Santa_Croce", W=41.7, H=44.5, px=[(389, 1295), (1551, 1295), (1536, 700), (402, 700)], m=R4(41.7, 1.2, 22.6), chiaro=.42, satura=.75, tinta=(1.06, 1, .90), tappa=[((3.9, .8, 9.0, 2.9), (32.7, .8, -1))],
   cielo=[(0, 0), (41.7, 0), (41.7, 22.4), (39.4, 22.6), (35.4, 26.8), (31.9, 23.0), (31.8, 34.0), (31.9, 35.8), (29.2, 36.0), (20.7, 43.6), (12.4, 36.0), (9.6, 35.8), (9.6, 23.0), (5.9, 26.7), (2.3, 22.6), (0, 22.4)]),
 "smin": dict(foto="Firenze_Basilica_di_San_Miniato", W=21.5, H=17.2, px=[(245, 1180), (1690, 1180), (1408, 390), (515, 390)], m=[(4.3, 5.6), (17.2, 5.6), (15.15, 13.9), (6.35, 13.9)], stira=(3.7, 3.2), chiaro=.42, satura=.72, tinta=(1.05, 1, .93),
   tappa=[((0, 0, 2.15, 9.6), (4.25, 0, 1)), ((19.3, 0, 21.5, 9.6), (15.05, 0, 1)), ((0, 8.9, 2.3, 10.4), (2.3, 9.7, 1)), ((19.2, 8.9, 21.5, 10.4), (16.9, 9.7, 1))],
   cielo=[(0, 0), (21.5, 0), (21.5, 9.8), (16.0, 12.1), (15.3, 14.4), (15.3, 15.4), (10.8, 16.8), (6.3, 15.4), (6.2, 14.4), (5.9, 12.0), (0, 9.8)]),
 "pv": dict(foto="Firenze_Palazzo_Vecchio_Esterno_Lato_Ovest_5", W=45.1, H=37.0, px=[(200, 1400), (1742, 1400), (1632, 500), (290, 500)], m=R4(45.1, 2.4, 33.0), specchio=2.9, chiaro=.25, satura=.78, pari=.3,
   tappa=[((13.0, 14.7, 16.8, 20.9), (7.45, 14.7, 1)), ((16.4, 14.3, 22.0, 21.2), (28.4, 14.3, 1)), ((16.8, 12.6, 22.3, 14.6), (22.4, 12.6, 1)), ((29.3, 0, 32.1, 10.4), (21.8, 0, 1)), ((31.9, 0, 34.0, 8.2), (21.8, 0, 1)), ((34.0, 0, 37.1, 3.75), (34.0, 3.8, 1)), ((37.0, 0, 37.75, 3.75), (37.0, 3.8, 1)), ((33.6, 0, 34.05, 5.0), (24.2, 0, 1)), ((37.7, 0, 38.2, 5.0), (23.5, 0, 1)), ((37.6, 0, 41.3, 8.2), (24.6, 0, 1)), ((41.1, 0, 45.1, 8.9), (24.6, 0, 1)), ((41.8, 8.6, 45.1, 10.4), (21.2, 8.6, 1)), ((7.3, 0, 9.4, 7.9), (10.2, 0, 1)), ((0, 0, 2.3, 6.7), (10.2, 0, 1)), ((44.2, 0, 45.1, 33.), (43.0, 0, 1))]),
 "pv_b": dict(foto="Firenze_Palazzo_Vecchio_Esterno_Lato_Ovest_5", W=49.2, H=6.6, px=[(250, 400), (1660, 400), (1628, 190), (276, 190)], m=R4(49.2, .1, 5.6), chiaro=.25, satura=.78, pari=.3),
}
import math
_q = lambda x, n, L: [(x + L / 2, n - L / 2), (x + L / 2, n + L / 2), (x - L / 2, n + L / 2), (x - L / 2, n - L / 2)]
_o = [(-80.55 + 16.9 / math.cos(math.pi / 8) * math.cos(math.radians(22.5 + 45 * i)), -2.2 + 16.9 / math.cos(math.pi / 8) * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
# foto, monumento, inizio e fine del piano (visti da fuori, da sinistra a destra), quota bassa e alta della foto, altre regole
PIANI = [("duomo_b", "duomo", (-36.0, 21.85), (-36.0, -23.15), Z0, Z0 + 26, dict(cos=.9, dentro=1.0, fuori=1.3)), ("duomo_a", "duomo", (-36.0, 21.85), (-36.0, -23.15), Z0 + 26, Z0 + 52, dict(cos=.9, dentro=1.0, fuori=1.3, da=Z0 + 26))]
C_, K_ = _q(-27.9, -33.9, 15.9), _q(-27.9, -33.9, 18.8)
for i in range(4):
    a, b = C_[i], C_[(i + 1) % 4]; PIANI += [("camp_b", "campanile", a, b, 48.1, 76.1, dict(cos=.55, dentro=2.6, fuori=.8)), ("camp_a", "campanile", a, b, 76.1, 133.1, dict(cos=.55, dentro=2.6, fuori=.8, da=76.1, fino=128.4)), ("camp_a", "campanile", K_[i], K_[(i + 1) % 4], 76.1, 133.1, dict(cos=.55, dentro=1.6, fuori=.6, da=128.4))]
for i in range(8):
    am = (45 + i * 45) % 360
    PIANI.append((("batt_est" if am == 0 else "batt_porta" if am in (90, 270) else "batt_liscio"), "battistero", _o[i], _o[(i + 1) % 8], 47.95, 71.55, dict(cos=.93, dentro=.8, fuori=1.0)))
# la scarsella, l'abside quadrata sul retro: tre lati con gli stessi marmi
for _a, _b in (((-101.3, 4.05), (-101.25, -9.2)), ((-101.25, -9.2), (-87.25, -9.16)), ((-96.8, 4.1), (-110.8, 4.06))): PIANI.append(("batt_liscio", "battistero", _a, _b, 47.95, 71.55, dict(cos=.93, dentro=.4, fuori=.35, s0=-.2, s1=13.4 if _b[0] == -101.25 else 4.7, fino=59.6)))
PIANI += [("smn", "santamarianovella", (-560.0, 104.4), (-526.0, 103.5), 45.95, 45.95 + 33.6 * 1.055, dict(cos=.55, dentro=1.0, fuori=1.6, da=45.95 + 1.1)),
          ("scroce", "santacroce", (520.4, -468.1), (500.9, -505.0), 48.4, 48.4 + 44.5 * .93, dict(cos=.8, dentro=1.0, fuori=1.9)),
          ("smin", "sanminiato", (757.5, -1476.8), (743.9, -1493.4), 134.5, 134.5 + 17.2 * 1.25, dict(cos=.55, dentro=.8, fuori=1.3)),
          ("pv", "palazzovecchio", (8.4, -400.3), (.5, -444.7), 50.0, 87.0, dict(cos=.8, dentro=1.2, fuori=1.9, fino=84.9)),
          ("pv_b", "palazzovecchio", (6.75, -397.92), (-1.88, -446.36), 84.9, 91.5, dict(cos=.9, dentro=.9, fuori=.5, da=84.9, fino=90.55, zmax=90.7))]
for n0, sg in ((21.55, 1), (-22.85, -1)):           # finestroni dei fianchi del Duomo: le bifore del Campanile, stessa bottega e stessi marmi
    L = 81.5; a = (47.0, n0) if sg > 0 else (-34.5, n0); k = 1.35
    for j in range(4): c = L * (j + .5) / 4; x0 = a[0] - sg * (c - 5.9 * k); PIANI.append(("camp_a", "duomo", (x0, n0), (x0 - sg * 15.9 * k, n0), Z0 + 9 - 1.4 * k, Z0 + 9 + 55.6 * k, dict(cos=.9, dentro=-.1, fuori=.6, s0=3.9 * k, s1=7.9 * k, da=Z0 + 8.9, fino=Z0 + 24.2)))
MURO_ = ("pv", (28.5, 14.5, 33.9, 21.0))          # un pezzo di muro pulito di Palazzo Vecchio, per gli altri suoi lati e la torre
POLI_ = ("camp_b", [(2.25, 20.15, 4.25, 24.6), (5.62, 20.15, 7.18, 24.6), (8.64, 20.15, 10.26, 24.6), (11.65, 20.15, 13.55, 24.6)])          # specchiature di marmo da ripetere sugli altri muri della stessa scuola
# Ponte Vecchio: i due lati interi, ognuno in un livello solo (due meta' una sopra l'altra). Asse, metri da nord a sud, come in 11_monumenti.py; scala dalle aperture del rilievo laser
_k = 3840 / 1960; _Pa, _Pb = (-194.4, -528.0), (-245.2, -632.0); _Pl = math.hypot(_Pb[0] - _Pa[0], _Pb[1] - _Pa[1]); _Pt = ((_Pb[0] - _Pa[0]) / _Pl, (_Pb[1] - _Pa[1]) / _Pl); _PW = lambda s, d: (_Pa[0] + _Pt[0] * s + _Pt[1] * d, _Pa[1] + _Pt[1] * s - _Pt[0] * d)
_xe, _ye = lambda s: (815 - (s - 61.8) * 18.4) * _k, lambda z: 962 + (30 + (62 - z) * 18.4) * _k
_xo, _yo = lambda s: (860 + (s - 44.3) * 14.15) * _k, lambda z: 886 + (61 + (62 - z) * 14.15) * _k
FRONTI["pvecchio_o"] = dict(foto="Firenze_Ponte_Vecchio_Lato_Est_20", W=96.0, H=21.0, doppio=1, m=R4(96, 0, 21), px=[(_xo(2.3), _yo(41.5)), (_xo(98.3), _yo(41.5)), (_xo(98.3), _yo(62.5)), (_xo(2.3), _yo(62.5))], chiaro=.36, pari=.3, satura=.80, tinta=(1., 1., 1.02))
FRONTI["pvecchio_e"] = dict(foto="Firenze_Ponte_Vecchio_Lato_Est_07", W=96.0, H=21.0, doppio=1, m=R4(96, 0, 21), px=[(_xe(98.3), _ye(41.5)), (_xe(2.3), _ye(41.5)), (_xe(2.3), _ye(62.5)), (_xe(98.3), _ye(62.5))], chiaro=.40, pari=.15, satura=.95, tappa=[((84.0, 7.3, 96.0, 20.9), (2.2, 7.6, 1)), ((86.5, 0, 91.5, 7.4), (26.0, .2, 1)), ((91.2, 0, 96.0, 7.4), (26.0, .2, 1))])
for _i, (_s0, _s1) in enumerate(((2.3, 50.3), (50.3, 98.3))): PIANI.append(("pvecchio_o", "pontevecchio", _PW(_s0, 11.0), _PW(_s1, 11.0), 41.5, 62.5, dict(mano=1, parte=_i)))
for _i, (_s0, _s1) in enumerate(((98.3, 50.3), (50.3, 2.3))): PIANI.append(("pvecchio_e", "pontevecchio", _PW(_s0, -11.0), _PW(_s1, -11.0), 41.5, 62.5, dict(mano=1, parte=_i)))
