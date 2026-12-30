"""Monumenti modellati a mano, via codice, sulle misure del LiDAR e delle piante OpenStreetMap.
Uso: 11_monumenti.py [nome ...]   Scrive public/d/m_<nome>.fz e in cache monumenti.json, ponti.json, alti.npz, collisioni_extra.pkl"""
import sys, json, pickle, os, time, re, pyproj
from comune import *
from modello import *
from pacco import scrivi
from chiese import *
from shapely.ops import unary_union
from shapely.geometry import LineString, Point, box
ter = T5.Terreno(); IMP = json.load(open(f"{CACHE}/impronte.json"))
g_ = lambda x, n: float(ter(x, n))
_TR = pyproj.Transformer.from_crs(4326, 25832, always_xy=True)
def _metri(lon, lat): x, n = _TR.transform(lon, lat); return x - E0, n - N0
LUMI = []          # lampade dei loggiati: solo per la luce precalcolata
LIBERO, BLOCCO, IMPALCATI = [], [], []           # correzioni alle collisioni e superfici calpestabili sopra il terreno
from shapely.ops import unary_union
FATTI = {}
def monumento(f): FATTI[f.__name__] = f; return f
Mo.statua = lambda s, x, n, z, h, m=STATUA, ang=0., w=0, det=True: figura(s, x, n, z, h, m, ang + 90, w)

def cupola(M, cx, cn, prof, n, rot, m, costole=None, cm=MARMO, cw=1.6, cs=.8):
    """vele piatte in pianta e morbide in alzato; prof = [(apotema, quota)]"""
    k = 1 / math.cos(math.pi / n); P = np.array([(a * k, z) for a, z in prof]); A = R_(np.arange(n + 1) * 360 / n + rot)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; v = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for i in range(n):
        am = (A[i] + A[i + 1]) / 2; q = len(P); w = P[:, 0] * math.sin(math.pi / n)
        V = np.concatenate([np.c_[cx + math.cos(A[j]) * P[:, 0], cn + math.sin(A[j]) * P[:, 0], P[:, 1]] for j in (i, i + 1)]); N = np.tile(np.c_[math.cos(am) * T[:, 1], math.sin(am) * T[:, 1], -T[:, 0]], (2, 1))
        N /= np.linalg.norm(N, axis=1)[:, None]; U = np.concatenate([np.c_[-w, v], np.c_[w, v]]); r = np.arange(q - 1); M.tri(V, U, m, np.c_[r, r + q, r + q + 1, r, r + q + 1, r + 1].ravel(), N)
    if costole:
        for i in range(n):
            c, s = math.cos(A[i]), math.sin(A[i]); t = np.array([-s, c]); o = np.array([cx, cn])
            for (r0, z0), (r1, z1), (tr0, tz0), (tr1, tz1), v0 in zip(P[:-1], P[1:], T[:-1], T[1:], v):
                w0, w1 = cw * (.45 + .55 * r0 / P[0, 0]) / 2, cw * (.45 + .55 * r1 / P[0, 0]) / 2
                B0, B1 = np.array([c * r0, s * r0]) + o, np.array([c * r1, s * r1]) + o; u0, u1 = np.array([c, s]) * tz0 * cs, np.array([c, s]) * tz1 * cs; h0, h1 = -tr0 * cs, -tr1 * cs
                M.quad([*(B0 + u0 - t * w0), z0 + h0], [*(B0 + u0 + t * w0), z0 + h0], [*(B1 + u1 + t * w1), z1 + h1], [*(B1 + u1 - t * w1), z1 + h1], cm)
                for sg in (-1, 1): M.quad([*(B0 + u0 + sg * t * w0), z0 + h0], [*(B0 + sg * t * w0 - u0 * .5), z0], [*(B1 + sg * t * w1 - u1 * .5), z1], [*(B1 + u1 + sg * t * w1), z1 + h1], cm)
def lanterna(M, cx, cn, z, r, h, m=MARMO, palla=True, n=8, tetto=PIOMBO, rot=22.5):
    hb = h * .55; M.tornio(cx, cn, [(r * 1.5, z), (r * 1.5, z + h * .05), (r, z + h * .06)], n, m, rot, False)
    R = poligono(cx, cn, r, n, rot)
    for i in range(n): a, b = R[i], R[(i + 1) % n]; l = lung(a, b); M.muro(a, b, z + h * .05, z + hb, m, [("arco", l / 2, z + h * .09, l * .5, hb * .72, VETRATA, .15)])
    M.cornice(R, z + hb, h * .05, r * .25, m); M.tornio(cx, cn, [(r * 1.05, z + hb + h * .05), (r * .55, z + h * .72), (r * .12, z + h * .86)], n, tetto, rot, False)
    if palla: M.sfera(cx, cn, z + h * .89, r * .28, ORO); M.croce(cx, cn, z + h * .92, h * .10)
def balaustra(M, line, z, h=.95, m=PIETRA, chiuso=False, passo=.36, piedi=4.2):
    """balaustra vera a pilastrini tornita, con corrimano"""
    L = np.asarray(line, float); k = len(L)
    for i in range(k if chiuso else k - 1):
        a, b = L[i], L[(i + 1) % k]; l = lung(a, b); t = (b - a) / l; ang = math.degrees(math.atan2(t[1], t[0])); np_ = max(1, int(round(l / piedi))); z0 = z if np.ndim(z) == 0 else z[i]; q = l / np_
        M.scatola((a + b) / 2, ang, l, .34, z0 - .15, z0 + .14, m, det=False); M.scatola((a + b) / 2, ang, l, .36, z0 + h - .14, z0 + h, m, det=False)
        for j in range(np_ + 1):
            c = a + t * min(j * q, l); M.scatola(c, ang, .46, .46, z0 - .2, z0 + h + .06, m, det=False)
            if j < np_:
                nb = max(1, int((q - .5) / passo))
                for e in range(nb): p = c + t * (.25 + (e + .5) * (q - .5) / nb); M.tornio(p[0], p[1], [(.055, z0 + .14), (.10, z0 + .30), (.05, z0 + h - .3), (.07, z0 + h - .14)], 5, m, det=True)

# =============================================================================================== DUOMO
CX, CN, Z0 = 71.72, -1.3, 48.2
def alza(z, k, F=(), P=()):
    """porta le misure prese sulla foto all'altezza vera data dal rilievo laser: k = altezza vera / altezza sulla foto"""
    return [(f[0], f[1], z + (f[2] - z + (f[3] / 2 if f[0] == "tondo" else 0)) * k - (f[3] / 2 if f[0] == "tondo" else 0), f[3], f[4] * k) + tuple(f[5:]) for f in F], [(q, z + (y - z) * k) for q, y in P]
def lastra(M, a, b, s0, s1, z0, z1, sp, m=MARMO):
    """pezzo di fronte che sporge di sp dal piano a-b: davanti ci va la foto, i fianchi restano di marmo"""
    a, b = np.asarray(a, float), np.asarray(b, float); t = (b - a) / lung(a, b); n = np.array([t[1], -t[0]]); P = lambda s_, d: a + t * s_ + n * d
    M.muro(P(s0, sp), P(s1, sp), z0, z1, m); M.muro(P(s0, 0), P(s0, sp), z0, z1, m); M.muro(P(s1, sp), P(s1, 0), z0, z1, m)
    M.quad([*P(s0, sp), z1], [*P(s1, sp), z1], [*P(s1, 0), z1], [*P(s0, 0), z1], m); M.quad([*P(s0, 0), z0], [*P(s1, 0), z0], [*P(s1, sp), z0], [*P(s0, sp), z0], m)
@monumento
def duomo():
    M = Mo("duomo", 40, 0, Z0, (150, 45)); M.pan = (2.6, 4.6); w, e = -36.0, 47.0; nn, ns, c0 = 21.55, -22.85, -1.25; hn, hs = 10.1, -12.4
    # navate laterali e centrale
    for a, b in (((e, nn), (w + 1.5, nn)), ((w + 1.5, ns), (e, ns))):
        L = lung(a, b); F = [("ogiva", L * (k + .5) / 4, Z0 + 9.5, 3.0, 14.5, VETRATA, .9) for k in range(4)]; M.muro(a, b, Z0 - 1, 78, POLI)
        n = 1 if a[1] > 0 else -1
        for k in range(5): c = lungo(a, b, L * k / 4); M.scatola((c[0], c[1] + n * .45), 0, 2.4, 1.1, Z0 - 1, 78.4, POLI)
        for f in F: lastra(M, a, b, f[1] - 2.55, f[1] + 2.55, Z0 + 9.0, Z0 + 24.0, .22)          # finestroni
        M.mensole([a, b], 77.4, .9, .9, 1.3, MARMO, False); M.fascia([a, b], 78.2, 1.15, .95, MARMO, False); M.fascia([a, b], Z0 - .3, 1.5, .5, MARMO, False)
    M.quad([w + 1, ns, 78.1], [e + 2, ns, 78.1], [e + 2, hs, 80.0], [w + 1, hs, 80.0], COPPI); M.quad([e + 2, nn, 78.1], [w + 1, nn, 78.1], [w + 1, hn, 80.1], [e + 2, hn, 80.1], COPPI)
    for a, b, n in (((e + 2, hn), (w + 1, hn), 1), ((w + 1, hs), (e + 2, hs), -1)):
        L = lung(a, b); M.muro(a, b, 79, 91.4, POLI, [("tondo", L * (k + .5) / 4, 83.0, 4.6, 0, VETRATA, .8) for k in range(4)]); M.mensole([a, b], 90.3, .8, .7, 1.2, MARMO, False); M.fascia([a, b], 91.0, .8, .8, MARMO, False)
        for k in range(5): c = lungo(a, b, L * k / 4); M.scatola((c[0], c[1] + n * .35), 0, 1.8, .8, 79, 91.4, MARMO)
    M.capanna((w + 1, c0), (e + 4, c0), 11.2, 91.8, 95.5, COPPI, .5)
    # tamburo ottagonale
    ap = 26.1; O = poligono(CX, CN, ap, 8, 22.5)
    for i in range(8):
        a, b = O[i], O[(i + 1) % 8]; l = lung(a, b); am = 22.5 + i * 45 + 22.5; sud_est = abs(((am - 315 + 180) % 360) - 180) < 5
        M.pan = (3.6, 5.2); M.muro(a, b, 70, 98.4, POLI, [("tondo", l / 2, 88.6, 6.0, 0, VETRATA, 1.3)]); M.muro(a, b, 98.4, 103.6, PIETRA if not sud_est else MARMO)
        t = (b - a) / l; n = np.array([t[1], -t[0]])
        M.fascia([a, b], 97.6, 1.0, .5, MARMO, False); M.scatola(a + n * .0, am - 22.5, 1.7, 1.9, 70, 103.8, MARMO)
        ring = [("tondo", l / 2, 88.1, 7.0, 0, None, .01)]
        if sud_est:                               # il ballatoio di Baccio d'Agnolo, unico lato finito
            M.muro2(a + n * 1.6, b + n * 1.6, 99.0, 103.4, MARMO, [("arco", l * (k + .5) / 9, 99.6, 1.5, 2.9, None, .6) for k in range(9)], .5); M.mensole([a, b], 97.6, 1.4, 1.6, 1.4, MARMO, False); M.quad([*a, 103.4], [*b, 103.4], [*(b + n * 1.6), 103.4], [*(a + n * 1.6), 103.4], MARMO)
            M.fascia([a + n * 1.6, b + n * 1.6], 103.2, 1.0, .3, MARMO, False)
    M.cornice(O, 103.2, .7, .5, MARMO)
    P = [(25.55, 103.7), (25.2, 107.6), (24.5, 111.6), (23.6, 114.9), (22.5, 117.9), (20.5, 122.4), (18.5, 125.8), (16.5, 128.5), (14.5, 130.95), (12.5, 133.0), (10.5, 134.9), (8.5, 136.5), (6.2, 137.7)]
    M.luce = (175, 90); cupola(M, CX, CN, P, 8, 22.5, COPPI, True, MARMO, 2.2, 1.0)
    for am in range(0, 360, 45):                  # finestrelle nelle vele
        for r, z in ((24.3, 112.5), (20.0, 123.3), (13.6, 132.0)): M.tornio(CX + math.cos(R_(am)) * r, CN + math.sin(R_(am)) * r, [(.55, z - .6), (.55, z + .5), (.05, z + .8)], 6, BUIO, det=True)
    # lanterna
    M.tornio(CX, CN, [(6.7, 137.2), (6.9, 138.6), (6.2, 138.7), (6.2, 139.7), (5.9, 139.7), (5.9, 138.8), (3, 138.8)], 8, MARMO, 22.5, False)
    R = poligono(CX, CN, 2.7, 8, 22.5)
    for i in range(8):
        a, b = R[i], R[(i + 1) % 8]; l = lung(a, b); M.muro(a, b, 138.6, 150.2, MARMO, [("arco", l / 2, 139.6, 1.15, 8.8, VETRATA, .4)]); c = R_(22.5 + 45 * i); u = np.array([math.cos(c), math.sin(c)]); o = np.array([CX, CN])
        M.scatola(o + u * 4.7, 22.5 + 45 * i, 1.0, .75, 138.6, 144.4, MARMO); M.pinnacolo(*(o + u * 4.7), 144.4, 2.4, .5, MARMO)
        for s_ in (-.3, .3): M.quad([*(o + u * 4.6 + np.array([-u[1], u[0]]) * s_), 143.6], [*(o + u * 3.0 + np.array([-u[1], u[0]]) * s_), 141.2], [*(o + u * 3.0 + np.array([-u[1], u[0]]) * s_), 147.6], [*(o + u * 4.2 + np.array([-u[1], u[0]]) * s_), 144.4], MARMO)
    M.cornice(R, 150.2, 1.3, .9, MARMO); M.tornio(CX, CN, [(3.1, 151.5), (2.1, 153.8), (1.1, 156.6), (.45, 158.6)], 16, MARMO); M.sfera(CX, CN, 159.7, 1.2, ORO, 14); M.croce(CX, CN, 160.8, 2.4)
    # tribune: anello delle cappelle, tetto, mezza cupola
    M.luce = (150, 40); T = np.array(IMP["Duomo"][0]); M.pan = (2.8, 4.4)
    for idx, cc in (((13, 14, 15, 16, 17, 18), (71.7, -27.6)), ((21, 22, 23, 24, 25, 26), (98.0, -.8)), ((29, 30, 31, 32, 33, 34), (71.9, 27.0))):
        R = T[list(idx)]; cc = np.array(cc); seg = len(R) - 1; liv = [(1.0, 67.0), (.64, 70.6)]
        for i in range(seg):
            a, b = R[i], R[i + 1]; l = lung(a, b); M.muro(a, b, Z0 - 1, 66.4, POLI, [("ogiva", l / 2, Z0 + 5, 2.0, 10.5, VETRATA, .8)] if l > 8 else []); M.scatola(a, 0, 1.7, 1.7, Z0 - 1, 67, POLI); M.scatola(b, 0, 1.7, 1.7, Z0 - 1, 67, POLI)
        M.mensole(R, 65.6, .8, .7, 1.2, MARMO, False); M.fascia(R, 66.3, 1.1, .75, MARMO, False); M.fascia(R, Z0 - .3, 1.5, .5, MARMO, False)
        q = lambda s: cc + (R - cc) * s; A, B = q(1.0), q(.66)
        for i in range(seg): M.quad([*A[i], 66.9], [*A[i + 1], 66.9], [*B[i + 1], 70.4], [*B[i], 70.4], COPPI); l = lung(B[i], B[i + 1]); M.muro(B[i], B[i + 1], 69.5, 78.2, POLI, [("tondo", l / 2, 72.6, 2.4, 0, VETRATA, .4)] if l > 6 else [])
        M.fascia(B, 77.8, .9, .6, MARMO, False); G = [(.66, 78.4), (.63, 80.6), (.55, 83.0), (.42, 85.3), (.25, 87.2), (.05, 88.4)]
        for (s0, z0), (s1, z1) in zip(G[:-1], G[1:]):
            C, D = q(s0), q(s1); K = np.array([0, 0])
            for i in range(seg): M.quad([*C[i], z0], [*C[i + 1], z0], [*D[i + 1], z1], [*D[i], z1], COPPI)
        for i in range(seg + 1):
            for (s0, z0), (s1, z1) in zip(G[:-1], G[1:]): c = (q(s0)[i] + q(s1)[i]) / 2; d = q(s0)[i] - q(s1)[i]; M.quad([*(q(s0)[i] + [-d[1] * .12, d[0] * .12]), z0 + .3], [*(q(s0)[i] - [-d[1] * .12, d[0] * .12]), z0 + .3], [*(q(s1)[i] - [-d[1] * .12, d[0] * .12]), z1 + .3], [*(q(s1)[i] + [-d[1] * .12, d[0] * .12]), z1 + .3], MARMO)
    # sagrestie e tribune morte sulle diagonali
    for idx in ((9, 10, 11, 12, 13), (18, 19, 20, 21), (26, 27, 28, 29), (34, 35, 36, 37, 38)):
        R = T[list(idx)]; cc = np.array([CX, CN]); 
        for i in range(len(R) - 1): M.muro(R[i], R[i + 1], Z0 - 1, 79.5, POLI, [("ogiva", lung(R[i], R[i + 1]) / 2, Z0 + 6, 1.7, 10, VETRATA, .6)] if lung(R[i], R[i + 1]) > 5 else [])
        M.fascia(R, 79.0, 1.0, .6, MARMO, False); D = cc + (R - cc) * .74
        for i in range(len(R) - 1): M.quad([*R[i], 79.8], [*R[i + 1], 79.8], [*D[i + 1], 88.0], [*D[i], 88.0], COPPI)
    # ---- facciata: la foto vera (vedi 18_monumenti_foto.py) stesa su portali, rosoni, contrafforti e cornici in rilievo
    M.luce = (185, 60); a, b = (w, nn + .3), (w, ns - .3); L = lung(a, b); z = Z0; f_ = MARMO
    F = [("ogiva", 23.2, z + .5, 7.6, 13.2, f_, .8, MARMO), ("ogiva", 8.4, z + .5, 4.7, 9.4, f_, .6, MARMO), ("ogiva", 38.2, z + .5, 4.6, 9.5, f_, .6, MARMO), ("tondo", 22.9, z + 30.1, 7.8, 0, f_, .6, MARMO), ("tondo", 8.0, z + 15.3, 4.6, 0, f_, .4, MARMO), ("tondo", 38.2, z + 15.4, 4.6, 0, f_, .4, MARMO)]
    M.muro(a, b, z - 1, z + 30, MARMO, F, top=[(L, z + 31.2), (41.8, z + 31.2), (41.8, z + 30.5), (33.8, z + 30.5), (33.8, z + 49.2), (29.4, z + 49.2), (29.4, z + 48.2), (21.7, z + 51.5), (13.3, z + 47.9), (12.8, z + 49.0), (9.9, z + 49.0), (9.9, z + 30.6), (9.1, z + 30.0), (0, z + 30.0)])
    for s0, s1, z0, z1, sp in ((0, 2.5, -1, 27.6, .55), (11.2, 14.0, -1, 27.6, .55), (30.5, 33.8, -1, 27.6, .55), (42.3, L, -1, 27.6, .55), (0, 9.4, 27.6, 30.0, .75), (9.4, 14.4, 27.8, 30.8, .95), (29.3, 34.0, 27.8, 31.0, .95), (34.0, 41.8, 27.8, 30.5, .75), (41.8, L, 27.9, 31.2, .95),
                               (10.0, 13.4, 30.8, 45.2, .55), (30.5, 33.8, 31.0, 45.2, .55), (9.9, 13.4, 45.2, 49.0, .9), (29.4, 33.8, 45.2, 49.2, .9), (2.5, 11.2, 21.0, 21.9, .3), (14.0, 30.5, 21.0, 21.9, .3), (33.8, 42.3, 21.0, 21.9, .3), (2.5, 11.2, 13.9, 14.3, .22), (33.8, 42.3, 13.9, 14.3, .22), (13.4, 30.5, 41.0, 42.0, .3)):
        lastra(M, a, b, s0, s1, z + z0, z + z1, sp)
    M.muro((w + 2.2, ns - .3), (w + 2.2, nn + .3), z + 29, z + 30, MARMO); M.muro((w + 2.2, ns + 10.9), (w + 2.2, nn - 9.6), z + 30, z + 47.9, MARMO, top=[(24.1, z + 48.6), (12.1, z + 51.4), (0, z + 47.9)]); q = 21.85
    for s0, z0, z1, sg in ((0, -1, 30.0, 1), (L, -1, 31.2, -1), (9.9, 30.0, 49.0, 1), (33.8, 30.5, 49.2, -1)): p0, p1 = (w + 2.2, q - s0), (w, q - s0); M.muro(*((p0, p1) if sg > 0 else (p1, p0)), z + z0, z + z1, POLI)
    M.quad([w, q, z + 30], [w, q - 9.9, z + 30], [w + 2.2, q - 9.9, z + 30], [w + 2.2, q, z + 30], MARMO); M.quad([w, q - 33.8, z + 30.5], [w, q - L, z + 30.5], [w + 2.2, q - L, z + 30.5], [w + 2.2, q - 33.8, z + 30.5], MARMO)
    for (s0, z0), (s1, z1) in (((9.9, 48.0), (21.7, 51.5)), ((21.7, 51.5), (33.8, 47.9))): M.quad([w, q - s0, z + z0], [w, q - s1, z + z1], [w + 2.2, q - s1, z + z1], [w + 2.2, q - s0, z + z0], MARMO)
    M.prisma([(w - 2.4, ns - 1), (w, ns - 1), (w, nn + 1), (w - 2.4, nn + 1)], Z0 - 1, Z0 + .28, LASTRE, LASTRE); M.prisma([(w - 1.6, ns), (w, ns), (w, nn), (w - 1.6, nn)], Z0 - 1, Z0 + .55, LASTRE, LASTRE)
    return M
@monumento
def campanile():
    x, n, L, z = -27.9, -33.9, 13.0, 48.1; M = Mo("campanile", x, n, z, (190, 60)); h = L / 2; Q = rettangolo((x, n), 0, L, L); d0 = 1.45      # nella foto il filo degli speroni sta 1,45 m fuori dal muro
    for i in range(4):
        a, b = Q[i], Q[(i + 1) % 4]; t = (b - a) / L; nr = np.array([t[1], -t[0]]); X = lambda s_: s_ - d0
        F = [("ogiva", X(c), z + 15.6, .95, 3.2, MARMO, .4, MARMO) for c in (3.25, 6.45, 9.45, 12.55)]                                                           # nicchie dei profeti
        F += [("ogiva", X(c), z + zb, 2.2, hh, MARMO, .7, MARMO) for c, zb, hh in ((5.9, 31.4, 6.3), (9.95, 31.4, 6.3), (5.95, 44.8, 6.5), (10.0, 44.8, 6.5))] + [("ogiva", X(8.1), z + 58.8, 4.7, 11.5, MARMO, .9, MARMO)]
        M.muro(a, b, z - 1, 127.0, MARMO, F)
        for s0, s1, z0, z1, sp in ((3.9, 7.7, 40.6, 41.0, .2), (4.4, 11.6, 58.3, 58.8, .35)): lastra(M, a, b, X(s0), X(s1), z + z0, z + z1, sp)
    for c in Q:
        M.tornio(c[0], c[1], [(1.57, z - 1), (1.57, 127.0)], 8, MARMO, 22.5, False)
        for zz, hh in ((6.3, .5), (12.0, 1.0), (27.0, 1.1), (41.6, .8), (55.9, .8)): M.tornio(c[0], c[1], [(1.57, z + zz), (1.95, z + zz + hh * .5), (1.95, z + zz + hh * .9), (1.57, z + zz + hh)], 8, MARMO, 22.5, False)
    for zz, hh, sp in ((.6, .5, .3), (6.3, .5, .22), (12.0, 1.0, .4), (19.9, .25, .15), (27.0, 1.1, .45), (41.6, .8, .4), (55.9, .8, .4)): M.fascia(Q, z + zz, hh, sp, MARMO)
    O = offset(Q, 1.5); O2 = offset(Q, 2.9); M.mensole(offset(Q, 1.2), 126.4, 3.0, 1.7, 1.45, MARMO, larg=.6); M.prisma(O2, 129.4, 130.6, MARMO, MARMO, MARMO); M.pan = (1.4, 1.6)
    for r in (O2,): M.profilo(r, [(0, 130.6), (0, 132.9)], POLI); M.profilo(r[::-1], [(-.35, 130.6), (-.35, 132.9)][::1], MARMO) if False else None; M.fascia(r, 132.7, .5, .15, MARMO)
    M.piano(O2, 131.0, LASTRE); M.tornio(x, n, [(9.2, 131.3), (.05, 134.8)], 4, COPPI, 45, False); BLOCCO.append(offset(Q, 1.7)); return M
@monumento
def battistero():
    x, n, z, ap = -80.55, -2.2, 47.95, 16.9; M = Mo("battistero", x, n, z, (165, 30)); O = poligono(x, n, ap, 8, 22.5)
    for i in range(8):                              # ogni lato porta la foto del lato vero: est con la Porta del Paradiso, nord e sud con le altre porte, diagonali lisce
        a, b = O[i], O[(i + 1) % 8]; l = lung(a, b); t = (b - a) / l; nr = np.array([t[1], -t[0]]); am = (45 + i * 45) % 360; porta = am in (0, 90, 270); u = l / 14.0
        F = [("rett", 7.15 * u, z + .1, 4.1, 5.85, MARMO, .5, MARMO)] if porta else []
        F += [("arco", c * u, z + 11.3, .95, 2.2, MARMO, .35, MARMO) if am == 0 and c != 7.1 else ("rett", c * u, z + 11.45, 1.0 if c == 7.1 else .85, 1.8, MARMO, .35, MARMO) for c in (2.4, 7.1, 11.75)]
        M.muro(a, b, z - 1, z + 23.5, MARMO, F)
        for s0, s1 in ((-.1, .75), (l - .75, l + .1)): lastra(M, a, b, s0, s1, z - 1, z + 13.5, .25)
        for c in (4.25, 9.72): M.colonna(*(a + t * c * u + nr * .1), z + 8.3, z + 13.5, .19, MARMO)
        if porta:
            for c in (4.4, 9.85): M.colonna(*(a + t * c * u + nr * .3), z + .2, z + 6.2, .34, MARMO)
            lastra(M, a, b, 3.8 * u, 10.4 * u, z + 6.2, z + 7.6, .7)
    M.fascia(O, z - .3, .75, .45, MARMO); M.fascia(O, z + 6.3, 1.25, .4, MARMO); M.fascia(O, z + 17.0, .9, .45, MARMO); M.fascia(O, z + 22.3, 1.2, .5, MARMO)
    M.tornio(x, n, [(ap / math.cos(math.pi / 8) + .9, 71.0), (1.5, 82.0)], 8, MARMO, 22.5, False)
    for i in range(8): c = R_(22.5 + 45 * i); d = np.array([math.cos(c), math.sin(c)]); p = np.array([-d[1], d[0]]) * .28; o = np.array([x, n]); M.quad([*(o + d * 18.9 - p), 71.5], [*(o + d * 18.9 + p), 71.5], [*(o + d * 1.5 + p), 82.3], [*(o + d * 1.5 - p), 82.3], MARMO)
    lanterna(M, x, n, 81.6, 1.15, 6.4, MARMO, tetto=MARMO)
    S = np.array([(-101.3, 4.05), (-101.25, -9.2), (-96.8, -9.15), (-96.8, 4.1)]); M.pan = (2.2, 3.6); M.prisma(S, z - 1, 60, POLI, MARMO); M.cornice(S, 59.4, .9, .6, MARMO); BLOCCO.append(O); BLOCCO.append(S); return M

# =============================================================================================== SIGNORIA
PVA, PVB, PVC, PVD = (8.4, -400.3), (.5, -444.7), (28.1, -455.4), (36.8, -405.8)
def scala_piani(M, ring, z, passi, dp, m=LASTRE):
    for k in range(passi): M.prisma(offset(ring, dp * (passi - 1 - k)), z - .6, z + .16 * (k + 1), m, m)
@monumento
def palazzovecchio():
    z = 50.0; M = Mo("palazzovecchio", 20, -430, z, (170, 55)); R = np.array([PVA, PVB, PVC, PVD]); M.bug = 1; zs = 85.0
    for i in range(4):
        a, b = R[i], R[(i + 1) % 4]; L = lung(a, b); nb = {0: 6, 1: 4, 2: 6, 3: 4}[i]; F = []
        for j in range(nb):
            s = L * (j + .5) / nb
            for zz in (63.6, 75.0): F.append(("arco", s, zz, 2.5, 4.5, VETRATA, .55, SERENA))
            F.append(("rett", s, 57.2 if i else 58.2, 1.15, 1.5, VETRATA, .5))
            if i and i != 2: F.append(("rett", s, 52.0, 1.1, 1.4, VETRATA, .5))
        if i == 0: F = [("arco", x_, z + 26.7, 2.4, 4.0, CONCI, .3, SERENA) for x_ in (4.1, 9.5, 15.0, 26.8, 35.7, 40.75)] + [("arco", 20.05, z + 26.7, 1.7, 3.8, CONCI, .3, SERENA)] + [("arco", x_, z + 14.75, 2.6, 4.2, CONCI, .3, SERENA) for x_ in (3.75, 9.25, 14.75, 26.85, 35.95, 41.05)] + [("arco", x_, z + 20.8, 1.9, 2.75, CONCI, .3, SERENA) for x_ in (35.75, 40.9)] + [("rett", x_, z + 22.5, .9, 1.2, CONCI, .35) for x_ in (3.95, 9.3, 14.7)] + [("arco", x_, z + 7.7, 1.2, 3.3, CONCI, .35) for x_ in (5.0, 13.4)] + [("rett", 19.5, z + .3, 1.6, 4.6, CONCI, .4), ("arco", 35.65, z + .3, 3.0, 7.4, CONCI, .9)]; L0 = L
        M.muro(a, b, z - 1, zs, CONCI, F); t = (b - a) / L; nr = np.array([t[1], -t[0]])
        for f in F if i else ():
            if f[0] == "arco":
                c = a + t * f[1]; M.colonna(*(c - nr * .2), f[2], f[2] + 2.9, .11, MARMO, 6, det=True); M.muro(c - t * 1.25 - nr * .22, c + t * 1.25 - nr * .22, f[2] + 2.9, f[2] + 3.3, SERENA, top=[(2.5, f[2] + 2.95), (2.2, f[2] + 3.9), (1.25, f[2] + 4.45), (.3, f[2] + 3.9), (0, f[2] + 2.95)], fori=[("tondo", 1.25, f[2] + 3.35, .6, 0, VETRATA, .1)], det=True)
                n_ = 9; T = np.linspace(0, math.pi, n_ + 1); zc = f[2] + 4.5 - 1.25
                for e in range(n_): pt = lambda r, th: [*(a + t * (f[1] + math.cos(th) * r) + nr * .07), zc + math.sin(th) * r]; M.quad(pt(1.28, T[e]), pt(1.95, T[e]), pt(1.95, T[e + 1]), pt(1.28, T[e + 1]), SERENA, det=True)
        for zz in (62.4, 73.8) if i else (64.35, 76.35): M.fascia([a, b], zz, .45, .28, SERENA if i else CONCI, False)
    lastra(M, PVA, PVB, 32.1, 39.6, z + 9.5, z + 12.6, .25, CONCI)          # edicola sopra il portone
    # ballatoio su beccatelli
    B = offset(R, 2.05); M.mensole([PVA, PVB], 82.9, 3.0, 2.05, 2.25, CONCI, False, det=False, larg=.55); M.mensole([PVB, PVC, PVD, PVA], 82.9, 3.0, 2.05, 1.95, CONCI, False, det=False, larg=.55)
    for i in range(4):                               # archetti e stemmi fra i beccatelli
        a, b = B[i], B[(i + 1) % 4]; L = lung(a, b); k = int(round(lung(R[i], R[(i + 1) % 4]) / (1.95 if i else 2.25))); M.muro(a, b, 85.0, 90.4, CONCI, [("arco", L * (j + .5) / k, 85.02, L / k * .72, 1.0, INTON, .7) for j in range(k)] + [("arco", L * (j + .5) / (k // 3), 87.3, .8, 1.5, VETRATA, .4) for j in range(k // 3 if i else 0)])
        t = (b - a) / L; nr = np.array([t[1], -t[0]])
        for j in range(k) if i else ():
            M.w = [0, 13, 12, 5, 13, 9, 14, 3, 13][j % 9]; c = R[i] + (R[(i + 1) % 4] - R[i]) * ((j + .0) / k + .0) + nr * .04; M.muro(c - t * .45 if j else c, c + t * .45, 81.4, 82.6, INTON, top=[(.9, 82.8), (0, 82.8)], det=True); M.w = 0
    M.piano(B, 85.0, CONCI, True); M.fascia(B, 90.2, .45, .22, SERENA); M.merli(B, 90.6, 2.1, 1.45, .5, 1.15, CONCI)
    ang = -10.1; cort = rettangolo((17.6, -434.0), ang, 10.5, 12.8); M.piano(B, 90.45, LASTRE, buchi=[cort]); M.w = 4
    for i in range(4): a, b = cort[(i + 1) % 4], cort[i]; l = lung(a, b); M.muro(a, b, 50, 90.5, INTON, [("arco", l * (j + .5) / 3, zz, 1.4 if zz > 60 else 2.7, 2.6 if zz > 60 else 6, VETRATA if zz > 60 else BUIO, .4) for j in range(3) for zz in (50.4, 63, 74)])
    M.w = 0; A2 = offset(R, .6); q = offset(cort, 1.0)
    for i in range(4): M.quad([*A2[i], 90.6], [*A2[(i + 1) % 4], 90.6], [*(A2[(i + 1) % 4] * .45 + q[(i * 1 + [3, 0, 1, 2][i] - i + 1) % 4] * .55), 92.2], [*(A2[i] * .45 + q[[3, 0, 1, 2][i]] * .55), 92.2], COPPI)
    # ---- torre di Arnolfo
    tx = lungo(PVA, PVB, lung(PVA, PVB) * .60); u = np.array([math.cos(R_(ang)), math.sin(R_(ang))]); c = np.array(tx) + u * 2.0; S = rettangolo(c, ang, 7.6, 7.2); M.luce = (190, 95)
    for i in range(4): M.muro(S[i], S[(i + 1) % 4], 84.0, 119.6, CONCI, [("rett", 3.6, zz, .5, 1.5, BUIO, .4) for zz in (98, 114)] + ([("tondo", 3.7, 105.6, 3.0, 0, OROLOGIO, .15, SERENA)] if False else []))
    for i in (3, 0, 2):                              # orologio
        a, b = S[i], S[(i + 1) % 4]; t = (b - a) / lung(a, b); nr = np.array([t[1], -t[0]]); m = (a + b) / 2 + nr * .08; k = 24; T = np.linspace(0, 2 * math.pi, k, endpoint=False); V = np.array([[*(m + t * 1.5 * math.cos(h)), 107.5 + 1.5 * math.sin(h)] for h in T]); M.tri(V, np.c_[np.cos(T), np.sin(T)], OROLOGIO, earcut.triangulate_float64(np.c_[np.cos(T), np.sin(T)], np.array([k], np.uint32)), np.array([nr[0], nr[1], 0]))
        for h, l, w_ in ((R_(60), 1.0, .07), (R_(-90 + 0), 1.3, .05)): d = np.array([math.cos(h), math.sin(h)]); e = np.array([-d[1], d[0]]) * w_; M.quad(*[[*(m + nr * .04 + t * p[0]), 107.5 + p[1]] for p in (e * -1, d * l - e, d * l + e, e)], BUIO, det=True)
    B2 = offset(S, 1.6); M.mensole(S, 118.0, 2.6, 1.6, 1.5, CONCI, det=False, larg=.5); M.piano(B2, 120.4, CONCI, True)
    for i in range(4): L = lung(B2[i], B2[(i + 1) % 4]); M.muro(B2[i], B2[(i + 1) % 4], 120.4, 124.8, CONCI, [("arco", L * (j + .5) / 7, 120.42, 1.1, .9, INTON, .5) for j in range(7)] + [("rett", L * (j + .5) / 3, 122.4, .7, 1.1, BUIO, .4) for j in range(3)])
    M.piano(B2, 124.8, LASTRE); M.merli(B2, 124.8, 2.0, 1.25, .45, .95, CONCI, coda=True)
    K = rettangolo(c, ang, 4.6, 4.4)
    for p in K: M.colonna(*p, 124.8, 131.6, .72, CONCI, 12)
    K2 = offset(K, .75); 
    for i in range(4): M.muro2(K2[i], K2[(i + 1) % 4], 130.2, 133.6, CONCI, [("arco", lung(K2[i], K2[(i + 1) % 4]) / 2, 130.21, 3.0, 1.7, None, 1.1)], 1.1)
    M.piano(K2, 130.6, CONCI, True); K3 = offset(K2, .55); M.prisma(K3, 133.4, 134.4, CONCI, LASTRE, CONCI); M.merli(K3, 134.4, 1.25, .9, .35, .7, CONCI, coda=True)
    M.tornio(*c, [(3.0, 134.4), (2.6, 135.6), (.25, 141.6), (.12, 142.6)], 4, RAME_ if False else PIOMBO, 45 + ang, False); M.sfera(*c, 142.7, .35, ORO); M.scatola(c, ang, .08, .08, 142.6, 145, ORO); M.scatola(c + u * .3, ang, 1.2, .1, 143.6, 144.5, ORO)
    M.scatola(c + u * 1.0, ang, 1.4, 1.4, 126, 128.2, STATUA, w=1); BLOCCO.append(R)
    # arengario con statue
    M.luce = (150, 12); P = np.array([(5.6, -404.5), (-1.7, -445.2), (1.0, -445.5), (7.8, -405.0)]); P = np.array([lungo(PVA, PVB, 4) + [-4.2, .8], lungo(PVA, PVB, 45) + [-4.2, .8], lungo(PVA, PVB, 45), lungo(PVA, PVB, 4)]); scala_piani(M, P, g_(0, -425), 3, .36)
    zp = g_(0, -425) + .48; IMPALCATI.append((P, zp))
    for s, h, zb, w_ in ((30.9, 5.17, 1.9, 0), (42.4, 5.05, 2.0, 0)):
        p = lungo(PVA, PVB, s) + [-2.6, .5]; M.scatola(p, ang, 1.9, 1.9, zp, zp + zb, MARMO); M.scatola(p, ang, 2.2, 2.2, zp, zp + .3, MARMO); M.scan("david" if s < 35 else "ercole", *p, zp + zb, h, 169); BLOCCO.append(rettangolo(p, ang, 2.2, 2.2))
    p = np.array([2.7, -411.2]) + [-1.6, 0]; M.scatola(p, ang, 1.3, 1.3, zp, zp + .4, MARMO); M.tornio(*p, [(.55, zp + .4), (.45, zp + .7), (.42, zp + 2.0), (.62, zp + 2.3), (.62, zp + 2.45)], 12, SERENA); M.scan("giuditta", *p, zp + 2.45, 2.36, 169, 1); p = np.array([1.0, -408.0]); M.scatola(p, ang, 1.2, 1.2, zp, zp + 1.7, SERENA); M.scan("marzocco", *p, zp + 1.7, 1.35, 169, 2)
    return M
def david(M, p, z, h, ang, w=0):
    """figura in contrapposto: gambe, busto, braccio alzato con la fionda, testa girata"""
    s = h / 5.17; c, q = math.cos(R_(ang)), math.sin(R_(ang)); f = np.array([c, q]); d = np.array([-q, c]); o = np.asarray(p, float); m = STATUA
    def arto(a, b, r0, r1, k=7):
        a, b = np.array(a, float) * s, np.array(b, float) * s; v = b - a; l = np.linalg.norm(v); e = v / l; h1 = np.cross(e, [0, 0, 1.0]); h1 = h1 / np.linalg.norm(h1) if np.linalg.norm(h1) > .05 else np.array([1., 0, 0]); h2 = np.cross(e, h1); T = np.linspace(0, 2 * math.pi, k + 1)
        W = lambda x: [*(o + d * x[0] + f * x[1]), z + x[2]]
        V, N = [], []
        for u, r in ((0, r0), (.35, r0 * 1.12), (.8, r1 * 1.05), (1, r1)):
            for t in T: n = h1 * math.cos(t) + h2 * math.sin(t); V.append(W(a + v * u + n * r * s)); nn = d * n[0] + f * n[1]; N.append([nn[0], nn[1], n[2]])
        I = []
        for j in range(3):
            for i in range(k): g = j * (k + 1) + i; I += [g, g + k + 1, g + k + 2, g, g + k + 2, g + 1]
        M.tri(V, np.zeros((len(V), 2)), m, I, np.array(N), w)
    arto((-.38, 0, .1), (-.33, .05, 1.35), .17, .22); arto((-.33, .05, 1.35), (-.24, 0, 2.65), .22, .34); arto((.52, .18, .1), (.42, .25, 1.4), .16, .2); arto((.42, .25, 1.4), (.24, 0, 2.6), .2, .33)
    arto((-.38, .0, .09), (-.4, .42, .07), .13, .1); arto((.52, .18, .09), (.6, .6, .07), .13, .1); arto((0, 0, 2.4), (.03, .02, 3.2), .5, .47, 9); arto((.03, .02, 3.2), (-.02, .03, 4.05), .5, .62, 9); arto((-.02, .03, 4.05), (0, .05, 4.35), .6, .2, 9)
    arto((-.68, .02, 4.0), (-.82, .05, 3.05), .19, .15); arto((-.82, .05, 3.05), (-.72, .15, 2.15), .15, .13); arto((.62, .02, 4.02), (.95, .15, 3.2), .19, .15); arto((.95, .15, 3.2), (.72, .3, 4.1), .15, .12); arto((.02, .05, 4.3), (.05, .08, 4.55), .17, .16)
    arto((.05, .1, 4.52), (.08, .12, 4.95), .235, .25, 10); arto((.08, .12, 4.93), (.08, .11, 5.14), .25, .08, 10); arto((.05, .1, 4.53), (.05, .13, 4.42), .22, .06, 10); arto((-.5, -.25, .0), (-.42, -.2, 1.2), .28, .2)
def figura(M, x, n, z, h, m=STATUA, ang=0., w=0, seme=0):
    """statua drappeggiata: panneggio a pieghe fino ai piedi, busto, braccia piegate, testa"""
    c, q = math.cos(R_(ang)), math.sin(R_(ang)); f = np.array([c, q]); d = np.array([-q, c]); o = np.array([x, n], float); rg = np.random.default_rng(seme + int(abs(x * 7 + n * 13))); fa = rg.uniform(0, 6.28); lt = 1 if rg.random() < .5 else -1; K = 16
    prof = [(.150, 0, 0, 1), (.146, .06, .01, 1), (.128, .25, .015, .9), (.120, .42, .01, .7), (.118, .52, 0, .45), (.108, .60, -.005, .25), (.128, .70, 0, .15), (.138, .765, 0, .1), (.110, .815, 0, 0), (.045, .845, .01, 0), (.040, .87, .015, 0)]; V, N, I = [], [], []
    for r, zz, sc, pg in prof:
        for j in range(K + 1):
            t = j / K * 2 * math.pi; rr = r * (1 + .11 * pg * math.sin(t * 7 + fa + zz * 5)); e = d * math.cos(t) * rr * 1.12 + f * (math.sin(t) * rr * .80 + sc + .02 * lt * pg); V.append([*(o + e * h), z + zz * h]); nn = d * math.cos(t) / 1.12 + f * math.sin(t) / .8; k = -.55 * pg * math.cos(t * 7 + fa + zz * 5); nn = nn + (f * math.cos(t) - d * math.sin(t)) * k; N.append([nn[0], nn[1], .12])
    for i in range(len(prof) - 1):
        for j in range(K): g = i * (K + 1) + j; I += [g, g + 1, g + K + 2, g, g + K + 2, g + K + 1]
    N = np.array(N); N /= np.linalg.norm(N, axis=1, keepdims=True); M.tri(V, np.zeros((len(V), 2)), m, I, N, w)
    def tubo(P0, P1, r0, r1):
        a, b = np.array(P0, float) * h, np.array(P1, float) * h; v = b - a; e = v / np.linalg.norm(v); h1 = np.cross(e, [.3, .2, 1.0]); h1 /= np.linalg.norm(h1); h2 = np.cross(e, h1); W = lambda y: [*(o + d * y[0] + f * y[1]), z + y[2]]; V, N, I = [], [], []; R = [(-.25, .02), (0, r0), (.5, (r0 + r1) / 2 * 1.06), (1, r1), (1.18, .01)]
        for u, r in R:
            for j in range(9): t = j / 8 * 2 * math.pi; nn = h1 * math.cos(t) + h2 * math.sin(t); V.append(W(a + (v * u if 0 <= u <= 1 else v * min(max(u, 0), 1) + e * (u if u < 0 else u - 1) * r0 * h * 3) + nn * r * h)); N.append([*(d * nn[0] + f * nn[1]), nn[2]])
        for i in range(len(R) - 1):
            for j in range(8): g = i * 9 + j; I += [g, g + 10, g + 1, g, g + 9, g + 10]
        M.tri(V, np.zeros((len(V), 2)), m, I, np.array(N), w)
    tubo((lt * .135, 0, .775), (lt * .175, .02, .62), .040, .034); tubo((lt * .175, .02, .62), (lt * .06, .125, .60), .034, .024); tubo((-lt * .135, 0, .775), (-lt * .165, -.01, .61), .040, .034); tubo((-lt * .165, -.01, .61), (-lt * .15, .06, .47), .033, .024)
    tubo((0, .012, .895), (lt * .006, .022, .945), .047, .049); tubo((0, .035, .87), (0, .06, .845), .028, .016)
def ercole_vecchio(M, p, z, h, ang):
    david(M, p, z, h, ang); o = np.asarray(p, float); M.statua(o[0] - .4, o[1] - .7, z, h * .55, STATUA); 
@monumento
def signoria():
    z = 50.0; M = Mo("signoria", 0, -400, z, (150, 14))
    # fontana del Nettuno: vasca ottagona di marmo mischio, carro con i cavalli marini, bronzi sul bordo
    p = np.array([5.1, -396.3]); g = 50.15; M.tornio(*p, [(6.3, g - .5), (6.3, g + .12), (5.9, g + .12), (5.9, g + .26), (5.45, g + .26), (5.25, g + 1.15), (5.55, g + 1.32), (5.3, g + 1.36), (4.9, g + .75), (.1, g + .75)], 8, MARMO, 22.5, False); M.tornio(*p, [(.1, g + 1.08), (4.95, g + 1.08)], 8, STATUA, 22.5, False, w=3)
    for k in range(8): a_ = R_(k * 45); c = p + np.array([math.cos(a_), math.sin(a_)]) * 5.02; M.scatola(c, k * 45, .10, 2.6, g + .42, g + 1.0, INTON, w=107); c = p + np.array([math.cos(a_ + .39), math.sin(a_ + .39)]) * 5.35; M.scatola(c, k * 45 + 22.5, .9, 1.1, g + .2, g + 1.5, MARMO)
    M.tornio(*p, [(1.95, g + .6), (2.1, g + 1.25), (1.5, g + 1.5), (1.15, g + 1.9), (1.2, g + 2.0)], 14, MARMO); M.scatola(p, 200, 1.7, 1.7, g + 1.2, g + 2.05, MARMO); M.scan("nettuno", *p, g + 2.0, 5.6, 200)
    for k, (d_, w_) in enumerate(((165, 1), (185, 0), (215, 0), (235, 1))): a_ = R_(d_); c = p + np.array([math.cos(a_), math.sin(a_)]) * 2.75; M.scan("testacavallo", *c, g + .85, 1.75, d_, 1 if w_ else 0)
    for k in range(4): a_ = R_(45 + 90 * k); c = p + np.array([math.cos(a_), math.sin(a_)]) * 5.45; M.scan("fiume", *c, g + 1.4, 1.45, 45 + 90 * k + (60 if k % 2 else -60), 1, ripiego="lorenzo", sx=-1 if k % 2 else 1)
    for k in range(8): a_ = R_(45 * k + 22.5 + 11); c = p + np.array([math.cos(a_), math.sin(a_)]) * 5.75; M.scan("satiro", *c, g + .26, 1.35, 45 * k + 22.5 + 11, 1)
    BLOCCO.append(poligono(*p, 6.0, 8, 22.5)); cavallo(M, np.array([8.8, -372.0]), 50.15, -120, 3.6, 4.6)
    # Marzocco e lapide di Savonarola
    q = np.array([-13.0, -392.0]); M.tornio(*q, [(1.0, g_(*q) + .03), (.01, g_(*q) + .035)], 20, SERENA); return M
def cavallo(M, p, z, ang, zb, h, ril=True):
    """monumento equestre in bronzo su basamento di marmo con rilievi"""
    p = np.asarray(p, float); M.scatola(p, ang, 6.0, 3.5, z - .3, z + .18, SERENA); M.scatola(p, ang, 5.4, 2.9, z + .18, z + .5, MARMO); M.scatola(p, ang, 4.7, 2.15, z + .5, z + .8, MARMO); M.scatola(p, ang, 4.4, 1.9, z + .8, z + zb - .45, MARMO); M.cornice(rettangolo(p, ang, 4.4, 1.9), z + zb - .45, .3, .28, MARMO); M.scatola(p, ang, 4.7, 2.2, z + zb - .15, z + zb, MARMO); BLOCCO.append(rettangolo(p, ang, 5.6, 3.1))
    f = np.array([math.cos(R_(ang)), math.sin(R_(ang))]); d = np.array([-f[1], f[0]])
    if ril:
        for e in (-1, 1): M.scatola(p + d * e * .95, ang, 3.0, .08, z + 1.15, z + zb - .75, STATUA, w=1); M.scatola(p + d * e * .97, ang, 3.25, .06, z + 1.03, z + zb - .63, MARMO)
        for e in (-1, 1): M.scatola(p + f * e * 2.2, ang, .08, 1.1, z + 1.15, z + zb - .75, STATUA, w=1)
    M.scan("cavallo", *(p + f * .1), z + zb, h, ang, 1)
def crociera(M, q, z0, z1, mat, nerv=None, n=10):
    """volta a crociera sul quadrilatero q (a, b, c, d in senso orario o antiorario), imposta a z0 e colmo a z1, con costoloni"""
    a, b, c, d = [np.array(p, float) for p in q]; g = np.sin(np.linspace(-math.pi / 2, math.pi / 2, n + 1)); H = z1 - z0; h = lambda u, v: z0 + H * max(1 - u * u, 1 - v * v, 0) ** .5; pt = lambda u, v: np.r_[(a * (1 - u) * (1 - v) + b * (1 + u) * (1 - v) + c * (1 + u) * (1 + v) + d * (1 - u) * (1 + v)) / 4, h(u, v)]
    eu, ev = (b - a) / 2, (d - a) / 2; lu, lv = np.linalg.norm(eu), np.linalg.norm(ev)
    def norma(u, v, asse):           # normale verso il basso della vela a cui appartiene il triangolo
        t, e, l = (u, eu, lu) if asse == 0 else (v, ev, lv); r = math.sqrt(max(1 - t * t, 1e-6)); m = np.r_[-e / l * t * H / l, -r]; return m / np.linalg.norm(m)
    for i in range(n):
        for j in range(n):
            Q = [(g[i], g[j]), (g[i + 1], g[j]), (g[i + 1], g[j + 1]), (g[i], g[j + 1])]; dg = (i + j == n - 1); T = ([0, 1, 3], [1, 2, 3]) if dg else ([0, 1, 2], [0, 2, 3])
            for t in T:
                P = [pt(*Q[k]) for k in t]; m = np.mean([Q[k] for k in t], 0); ax = 0 if abs(m[0]) < abs(m[1]) else 1; N = [norma(*Q[k], ax) for k in t]; f = np.cross(P[1] - P[0], P[2] - P[0]); I = [0, 1, 2] if f @ np.sum(N, 0) > 0 else [0, 2, 1]
                M.tri(P, [[p[0] + 900, p[1] + 900] for p in P], mat, I, np.array(N), w=98 if mat == INTON else None)
    if nerv is not None:
        for s_ in (1, -1):
            Q = [pt(t, t * s_) for t in np.linspace(-1, 1, 15)]
            for k in range(14):
                e = Q[k + 1] - Q[k]; l = np.array([-e[1], e[0], 0]); l = l / np.linalg.norm(l) * .17; dn = np.array([0, 0, .22]); A, B = Q[k], Q[k + 1]
                M.quad(A - l - dn, B - l - dn, B + l - dn, A + l - dn, nerv, N=np.array([0, 0, -1.])); M.quad(A - l, B - l, B - l - dn, A - l - dn, nerv, N=-l / .17); M.quad(B + l, A + l, A + l - dn, B + l - dn, nerv, N=l / .17)
@monumento
def lanzi():
    a, b, c, d = [np.array(q) for q in ((-44.2, -426.8), (-7.8, -440.9), (-11.9, -452.4), (-48.7, -439.8))]; z = 49.7; M = Mo("lanzi", -28, -440, z, (175, 22)); zp = z + 1.0
    R = [a, d, c, b]; L = lung(b, a); P = 1.7; W = (L - 4 * P) / 3; H = 13.1; M.bug = 0
    f3 = [("arco", P + W / 2 + k * (W + P), zp + .01, W, H, None, P) for k in range(3)]; M.muro2(b, a, zp - 1.5, 69.2, PIETRA if False else SERENA if False else CONCI, f3, P); l2 = lung(c, b); M.muro2(c, b, zp - 1.5, 69.2, CONCI, [("arco", l2 / 2 - .6, zp + .01, min(W, l2 - 3.2), H, None, P)], P)
    M.muro(a, d, z - 1, 69.2, CONCI); M.w = 14; M.muro(d, c, z - 1, 69.2, INTON); t = (b - a) / L; nr = np.array([-t[1], t[0]]); nr = nr if nr[1] > 0 else -nr
    M.muro(lungo(c, d, 1) + nr * 1.0, lungo(c, d, lung(c, d) - .5) + nr * 1.0, zp, 68, INTON); M.muro(d + t * 1.0, a + t * 1.0, zp, 68, INTON); M.w = 0
    M.piano([d, c, b, a], zp, LASTRE); dq = (d - a) / lung(a, d); [crociera(M, (b + (a - b) * (P / 2 + k * (W + P)) / L, b + (a - b) * (P / 2 + (k + 1) * (W + P)) / L, b + (a - b) * (P / 2 + (k + 1) * (W + P)) / L + dq * (lung(a, d) - .9), b + (a - b) * (P / 2 + k * (W + P)) / L + dq * (lung(a, d) - .9)), zp + H - W / 2 - .2, zp + H + .9, INTON, SERENA) for k in range(3)]; M.piano([d, c, b, a], 67.6, INTON, True)
    for k in range(4):                                # pilastri a fascio
        p = b + (a - b) * ((P / 2 + k * (W + P)) / L) - nr * P / 2; M.tornio(*p, [(1.42, zp), (1.42, zp + .5), (1.12, zp + .8), (1.05, zp + H - W / 2 - 1.2), (1.45, zp + H - W / 2 - .1), (1.45, zp + H - W / 2 + .3)], 8, CONCI, 22.5, False); BLOCCO.append(poligono(*p, 1.2, 8, 22.5))
    Q = [c, b, a, d]; M.mensole([c, b, a], 68.6, .9, .9, 1.0, SERENA, False); M.fascia([c, b, a], 69.4, .7, 1.0, SERENA, False); M.w = 12
    M.muro(c + nr * 0, b, 69.9, 72.4, CONCI, [("tondo", l2 * (j + .5) / 4, 70.3, 1.1, 0, None, .2) for j in range(4)]); M.muro(b, a, 69.9, 72.4, CONCI, [("tondo", L * (j + .5) / 14, 70.3, 1.1, 0, None, .2) for j in range(14)]); M.w = 0; M.fascia([c, b, a], 72.2, .4, .3, SERENA, False); M.piano([d, c, b, a], 71.2, LASTRE)
    # gradini e leoni
    m = (a + b) / 2 + nr * .1
    for k in range(6): r = np.array([m - t * 5 + nr * (2.2 - k * .36), m + t * 5 + nr * (2.2 - k * .36), m + t * 5 - nr * .2, m - t * 5 - nr * .2]); M.prisma(r, z - .4, z + .17 * (k + 1), LASTRE, LASTRE)
    IMPALCATI.append((np.array([d, c, b, a]), zp)); [IMPALCATI.append((np.array([m - t * 5 + nr * u_, m + t * 5 + nr * u_, m + t * 5 + nr * v_, m - t * 5 + nr * v_]), z + h_)) for u_, v_, h_ in ((-.2, 1.25, .70), (1.25, 2.4, .34))]
    LIBERO.append([d + nr * 1.8 + t, c + nr * 1.8 - t * .4, b, a + t]); LIBERO.append([m - t * 5 - nr * 2, m + t * 5 - nr * 2, m + t * 5 + nr * 3, m - t * 5 + nr * 3])
    an = math.degrees(math.atan2(nr[1], nr[0]))
    for s in (-1, 1): p = m + t * 6.1 * s + nr * .6; M.scatola(p, an, 2.5, 1.2, z, z + 1.5, MARMO); M.scatola(p, an, 2.7, 1.4, z + 1.35, z + 1.5, MARMO); M.scan("leone", *p, z + 1.5, 1.3, an, 0, sx=s); BLOCCO.append(rettangolo(p, an, 2.5, 1.2))
    for nome, x, n, h, zb, w, l, a_ in (("perseo", -14.6, -439.0, 3.4, 2.9, 1, 1.35, an), ("sabine", -37.7, -431.2, 4.1, 1.7, 0, 1.6, an), ("nesso", -41.6, -435.3, 2.75, 1.5, 0, 2.2, an - 20), ("polissena", -14.3, -445.0, 3.2, 1.7, 0, 1.7, an + 30), ("menelao", -30.3, -440.6, 2.55, 1.5, 0, 1.9, an)):
        M.scatola((x, n), an, l, l, zp, zp + zb, MARMO); M.scatola((x, n), an, l + .3, l + .3, zp, zp + .3, MARMO); M.scatola((x, n), an, l + .2, l + .2, zp + zb - .18, zp + zb, MARMO); BLOCCO.append(rettangolo((x, n), an, l + .2, l + .2)); M.scan(nome, x, n, zp + zb, h, a_, w)
        if nome == "perseo": [M.scatola(np.array([x, n]) + (l / 2 - .02) * np.array([math.cos(R_(an + 90 * k)), math.sin(R_(an + 90 * k))]), an + 90 * k, .1, .62, zp + .7, zp + 2.3, INTON, w=SIENA) for k in range(4)]; [M.scan("fanciullo", *(np.array([x, n]) + (l / 2 + .02) * np.array([math.cos(R_(an + 90 * k)), math.sin(R_(an + 90 * k))])), zp + .85, .95, an + 90 * k, 1, ripiego="satiro") for k in range(4)]
    for k, (x, n) in enumerate(((-15.4, -449.3), (-20.3, -447.6), (-29.4, -444.4), (-33.8, -442.8), (-39.4, -440.7), (-43.4, -439.2))): M.scatola((x, n), an, 1.0, 1.0, zp, zp + 1.1, MARMO); BLOCCO.append(rettangolo((x, n), an, 1.1, 1.1)); M.scan("matrona_b", x, n, zp + 1.1, 2.3, an, 0, sx=-1 if k % 2 else 1)
    return M
@monumento
def uffizi():
    U = np.array(IMP["Uffizi"][0]); z = 49.4; M = Mo("uffizi", -25, -525, z, (150, 26)); INTC = 14; NU = [0]
    lati = [(U[22], U[24], 0), (U[19] + (U[18] - U[19]) * 0, U[20], 1), (U[20], U[22], 2)]
    def lato(a, b, testa=False):
        a, b = np.asarray(a, float), np.asarray(b, float); L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); k = max(1, int(round(L / 10.6))); q = L / k; D = 5.4; W = lambda s, d=0: a + t * s - nr * d
        zc, ga = z + 6.1, z + .25
        # portico
        M.piano([W(0, D), W(0), W(L), W(L, D)], ga, LASTRE); M.muro(a, b, z - 1, ga, SERENA); M.piano([W(0, D), W(0), W(L), W(L, D)], zc, T5.VOLTA, True); M.w = INTC
        M.muro(W(0, D), W(L, D), ga, zc + .1, INTON, [("arco", q * (j + .5) + e * q / 3, ga, 1.9, 4.2, LEGNO if (j + e) % 2 else VETRATA, .5, SERENA) for j in range(k) for e in (-1, 0, 1)]); M.w = 0
        IMPALCATI.append((np.array([W(0, D), W(0), W(L), W(L, D)]), ga)); LIBERO.append([W(0, D - .4), W(0, -1), W(L, -1), W(L, D - .4)])
        for j in range(k + 1):
            c = W(min(max(j * q, .8), L - .8), .8); an = math.degrees(math.atan2(t[1], t[0])); M.scatola(c, an, 1.6, 1.6, z - .5, zc, SERENA); BLOCCO.append(rettangolo(c, an, 1.6, 1.6)); p = c + nr * .82; M.muro(p - t * .62, p + t * .62, ga + .4, ga + 4.6, SERENA, [("arco", .62, ga + 1.3, .95, 3.0, INTON, .45)], det=True); M.scatola(p + nr * .05, an, .85, .7, ga, ga + 1.25, MARMO, det=True); NU[0] += 1; M.scan(("profeta", "togato", "dante_l", "profeta", "dante_l", "togato")[NU[0] % 6], *(p + nr * .05), ga + 1.25, 2.25, math.degrees(math.atan2(nr[1], nr[0])), 0, True, sx=-1 if NU[0] % 4 > 1 else 1)
            if j < k:
                for e in (1, 2): c = W(j * q + q * e / 3, .75); M.colonna(*c, ga, zc, .42, SERENA, 12); BLOCCO.append(poligono(*c, .45, 8))
        M.fascia([a, b], zc, .95, .12, SERENA, False); M.cornice([a, b], zc + .9, .45, .55, SERENA, False)
        # mezzanino, piano nobile, loggia
        M.w = INTC; F = []
        for j in range(k):
            for e in range(3):
                s = q * j + q * (e + .5) / 3; F += [("rett", s, zc + 2.0, 1.45, 1.35, VETRATA, .4, SERENA), ("rett", s, zc + 6.4, 1.75, 3.7, VETRATA, .4, SERENA), ("rett", s, zc + 13.9, 2.15, 3.6, VETRATA, .5, SERENA)]
                c = W(s); M.fascia([c - t * 1.25, c + t * 1.25], zc + 10.4, .35, .35, SERENA, False)
                if e != 1: M.muro(c - t * 1.35 + nr * .3, c + t * 1.35 + nr * .3, zc + 10.75, zc + 10.8, SERENA, top=[(2.7, zc + 10.75), (1.35, zc + 11.7), (0, zc + 10.75)], det=True)
                else: M.muro(c - t * 1.35 + nr * .3, c + t * 1.35 + nr * .3, zc + 10.75, zc + 10.8, SERENA, top=[(2.7, zc + 10.75), (2.2, zc + 11.3), (1.35, zc + 11.6), (.5, zc + 11.3), (0, zc + 10.75)], det=True)
                M.fascia([c - t * 1.2, c + t * 1.2], zc + 6.0, .4, .35, SERENA, False, det=True)
                for g in (-1.05, 1.05): M.scatola(c + t * g + nr * .05, 0, .3, .3, zc + 6.4, zc + 10.4, SERENA, det=True); M.scatola(c + t * g * 1.17 + nr * .04, 0, .34, .34, zc + 13.9, zc + 17.6, SERENA, det=True)
            M.scatola(W(q * j, -.1), math.degrees(math.atan2(t[1], t[0])), 1.1, .4, zc + 5.2, zc + 12.4, SERENA) if j else None; M.scatola(W(q * j, -.1), math.degrees(math.atan2(t[1], t[0])), 1.3, .4, zc + 13.4, zc + 18.0, SERENA) if j else None
        M.muro(a, b, zc + 1.3, 75.6, INTON, F); M.w = 0
        for zz, h, sp in ((zc + 4.7, .45, .45), (zc + 12.6, .7, .6), (zc + 17.9, .5, .4)): M.cornice([a, b], zz, h, sp, SERENA, False)
    lato(U[22], U[24]); lato(U[17], U[20])
    # testata verso l'Arno: serliana aperta, e tutto il fronte sul lungarno sul filo vero del rilievo
    a, b = U[20], U[22]; L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); zc = z + 6.1; T5_ = 75.6
    F1, F4 = U[1], U[4]; Lf = lung(F1, F4); tf = (F4 - F1) / Lf; nf = np.array([tf[1], -tf[0]]); sul = lambda p: F1 + tf * ((p - F1) @ tf); a2, b2 = sul(a), sul(b); sb, sa = (b2 - F1) @ tf, (a2 - F1) @ tf; cm = (sa + sb) / 2
    ape = lambda c, g=0.: [("arco", c, z + .1 - g, 5.4, 12.0 + g, None, 1.0)] + [("rett", c + e * 4.75, z + .1 - g, 2.2, 6.0 + g, None, 1.0) for e in (-1, 1)]; alte = lambda c, n_, l_: [("rett", c + l_ * ((j + .5) / n_ - .5), z + 19.8, 2.0, 3.6, VETRATA, .5, SERENA) for j in range(n_)]
    M.muro(a, b, z - 1.4, T5_, SERENA, ape(L / 2, .95) + alte(L / 2, 5, L)); c1, c2 = F1 + tf * (sb + .0), F1 + tf * sa
    M.muro(c1, c2, z - 6, T5_, SERENA, ape((sa - sb) / 2) + alte((sa - sb) / 2, 5, sa - sb))
    for e in (-1, 1):          # colonne doriche ai lati dell'arco e busto di Cosimo sopra la serliana
        for lato_ in (-1, 1): q_ = c1 + tf * ((sa - sb) / 2 + e * 3.15) + nf * .1; M.scatola(q_, math.degrees(math.atan2(tf[1], tf[0])), .75, .5, z + .1, z + 6.1, SERENA); break
    def fianco(a, b, passo=4.4, porte=()):          # muri esterni: stessi piani e stesse cornici del cortile, senza portico
        a, b = np.asarray(a, float), np.asarray(b, float); l = lung(a, b); k = max(1, int(round(l / passo))); F = []; t = (b - a) / l; nr = np.array([t[1], -t[0]]); W = lambda s, d=0: a + t * s - nr * d; M.w = INTC
        for j in range(k):
            s = l * (j + .5) / k; F += [("arco", s, z + .1, 2.3, 4.3, LEGNO, .45, SERENA) if j in porte else ("rett", s, z + 1.7, 1.35, 2.3, VETRATA, .4, SERENA), ("rett", s, zc + 2.0, 1.45, 1.35, VETRATA, .4, SERENA), ("rett", s, zc + 6.4, 1.75, 3.7, VETRATA, .4, SERENA), ("rett", s, zc + 13.9, 2.15, 3.6, VETRATA, .5, SERENA)]
            c = W(s); M.fascia([c - t * 1.25, c + t * 1.25], zc + 10.4, .35, .35, SERENA, False); M.fascia([c - t * 1.1, c + t * 1.1], zc + 5.9, .3, .3, SERENA, False)
            if j not in porte: M.fascia([c - t * .95, c + t * .95], z + 1.4, .3, .28, SERENA, False)
            q3 = [(2.7, zc + 10.75), (1.35, zc + 11.7), (0, zc + 10.75)] if j % 2 else [(2.7, zc + 10.75), (2.2, zc + 11.3), (1.35, zc + 11.6), (.5, zc + 11.3), (0, zc + 10.75)]; M.muro(c - t * 1.35 + nr * .3, c + t * 1.35 + nr * .3, zc + 10.75, zc + 10.8, SERENA, top=q3, det=True)
        M.muro(a, b, z - 3, T5_, INTON, F); M.w = 0; M.muro(a + nr * .09, b + nr * .09, z - 3, z + .9, SERENA); M.fascia([a, b], z + .9, .12, .09, SERENA, False)
        for zz, h, sp in ((zc, .95, .12), (zc + .9, .45, .55), (zc + 4.7, .45, .45), (zc + 12.6, .7, .6), (zc + 17.9, .5, .4)): M.cornice([a, b], zz, h, sp, SERENA, False)
    fianco(F1, c1, porte=(1,)); fianco(c2, F4, porte=(2,)); fianco(U[0], U[1]); BLOCCO.append([U[0], U[1], c1, b])
    LIBERO.append([a + nr * 1 + t * 1.0, b + nr * 1 - t * 1.0, c1 + nf * 3 + tf * 1.0, c2 + nf * 3 - tf * 1.0]); M.w = INTC
    M.muro(c2, a, z - 1, z + 12.1, INTON, [("arco", lung(c2, a) / 2, z + .1, 2.4, 4.6, LEGNO, .5, SERENA)]); M.muro(b, c1, z - 1, z + 12.1, INTON, [("arco", lung(b, c1) / 2, z + .1, 2.4, 4.6, LEGNO, .5, SERENA)])
    M.w = 0; crociera(M, [a, b, c1, c2], z + 7.6, z + 12.3, INTON, SERENA); M.cornice([a, b], z + 18.7, .5, .45, SERENA, False); M.cornice([a, b], z + 24, .5, .45, SERENA, False); [M.cornice([c1, c2], zz, .5, .45, SERENA, False) for zz in (z + 12.9, z + 18.7, z + 24)]; M.scan("togato", *(b + nr * .55 - t * 0 + t * -L / 2), z + 13.6, 2.6, math.degrees(math.atan2(nr[1], nr[0])), 0); M.scatola(b + nr * .5 - t * L / 2, math.degrees(math.atan2(t[1], t[0])), 1.7, 1.2, z + 12.9, z + 13.6, SERENA); return M

# =============================================================================================== PONTI
def quota_ponte(a, b, w, k=60):
    """profilo dell'impalcato dal DSM, lisciato e raccordato alle strade"""
    x0, x1, n0, n1 = min(a[0], b[0]) - 25, max(a[0], b[0]) + 25, min(a[1], b[1]) - 25, max(a[1], b[1]) + 25; x0, n0 = math.floor(x0), math.floor(n0); d = mosaico("dsm05", x0, math.ceil(x1), n0, math.ceil(n1)); hn = math.ceil(n1)
    a, b = np.array(a), np.array(b); L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); S = np.linspace(0, L, k + 1); Z = []
    for s in S:
        v = [d[int((hn - p[1]) * 2), int((p[0] - x0) * 2)] for o in np.linspace(-w * .32, w * .32, 9) for p in [a + t * s + nr * o]]; Z.append(np.nanpercentile(v, 30))
    c = np.polyfit(S / L, Z, 4); return S, np.polyval(c, S / L), t, nr
def ponte(nome, a, b, w, archi, pila, m, spess=1.4, luce=(140, 14), parap=PIETRA, piano=LASTRE, pile_larghe=0, forma="arco", zacqua=41.6, S_Z=None, alto=1.05):
    """a-b asse da riva a riva; archi = numero luci; pila = spessore pile"""
    a, b = np.array(a, float), np.array(b, float); S, Z, t, nr = quota_ponte(a, b, w) if S_Z is None else S_Z; L = S[-1]; M = Mo(nome, *((a + b) / 2), zacqua, luce); q = (L - pila * (archi + 1)) / archi; top = lambda s: np.interp(s, S, Z); hw = w / 2
    for sg in (1, -1):
        A, B = (a + nr * hw, b + nr * hw) if sg > 0 else (b - nr * hw, a - nr * hw); P = [(0, zacqua - 3)]; f = (lambda s: s) if sg > 0 else (lambda s: L - s); xs = []
        for k in range(archi):
            s0 = pila + k * (q + pila); s1 = s0 + q
            if sg < 0: s0, s1 = L - s1, L - s0
            xs.append((s0, s1))
        for s0, s1 in sorted(xs):
            zi = zacqua + (1.0 if forma != "piatto" else 2.6); mid = min(top(f((s0 + s1) / 2)) - spess, 99); e = 16; P += [(s0, zacqua - 3), (s0, zi)]
            for j in range(1, e):
                u = j / e * 2 - 1; y = {"arco": (math.sqrt(max(0, 1 - (u * .97) ** 2)) - .243) / .757, "ellisse": (1 - abs(u) ** 2.4) ** .55, "piatto": 1 - u * u}[forma]; P.append((s0 + (s1 - s0) * j / e, zi + (mid - zi) * max(y, 0)))
            P += [(s1, zi), (s1, zacqua - 3)]
        P += [(L, zacqua - 3)] + [(s, float(top(f(s)))) for s in np.linspace(L, 0, 41)]
        p0 = Polygon(P); p0 = p0 if p0.is_valid else p0.buffer(0); tt = (B - A) / L; n3 = np.array([tt[1], -tt[0]])
        for g in getattr(p0, "geoms", [p0]):
            V = np.array(orient(g).exterior.coords)[:-1]; I = earcut.triangulate_float64(V, np.array([len(V)], np.uint32)); M.tri(np.c_[A[0] + tt[0] * V[:, 0], A[1] + tt[1] * V[:, 0], V[:, 1]], np.c_[V[:, 0], V[:, 1] - zacqua], m, I, np.array([*n3, 0]))
        if sg > 0:                                    # intradosso
            V = P[1:-41]
            for (s0, z0), (s1, z1) in zip(V[:-1], V[1:]): M.quad([*(a + t * s0 + nr * hw), z0], [*(a + t * s0 - nr * hw), z0], [*(a + t * s1 - nr * hw), z1], [*(a + t * s1 + nr * hw), z1], m)
        for s0, s1 in zip(S[:-1:3], list(S[3::3]) + []):     # parapetto e cornice
            p, r = a + t * s0 + nr * sg * hw, a + t * s1 + nr * sg * hw; z0, z1 = top(s0), top(s1); o = nr * sg
            if sg < 0: p, r, z0, z1 = r, p, z1, z0
            M.quad([*p, z0 - .5], [*r, z0 * 0 + z1 - .5], [*r, z1 + alto], [*p, z0 + alto], parap); i0, i1 = p - o * .38, r - o * .38; M.quad([*i1, z1], [*i0, z0], [*i0, z0 + alto], [*i1, z1 + alto], parap); M.quad([*p, z0 + alto], [*r, z1 + alto], [*i1, z1 + alto], [*i0, z0 + alto], parap)
            u0, u1 = p + o * .22, r + o * .22; M.quad([*u0, z0 - .45], [*u1, z1 - .45], [*u1, z1 - .1], [*u0, z0 - .1], parap); M.quad([*u0, z0 - .1], [*u1, z1 - .1], [*r, z1 - .1], [*p, z0 - .1], parap)
    for s0, s1 in zip(S[:-1], S[1:]): M.quad([*(a + t * s0 + nr * hw), top(s0)], [*(a + t * s1 + nr * hw), top(s1)], [*(a + t * s1 - nr * hw), top(s1)], [*(a + t * s0 - nr * hw), top(s0)], piano, [[s0, hw], [s1, hw], [s1, -hw], [s0, -hw]])
    for k in range(archi + 1):                        # rostri
        s = pila / 2 + k * (q + pila); c = a + t * s
        if 0 < k < archi:
            for sg in (1, -1): R = np.array([c - t * pila / 2 + nr * sg * hw, c + nr * sg * (hw + pile_larghe + pila * .6), c + t * pila / 2 + nr * sg * hw]); R = R if sg > 0 else R[::-1]; zt = zacqua + (4.2 if forma != "piatto" else 2.8); M.muro(R[0], R[1], zacqua - 3, zt, m); M.muro(R[1], R[2], zacqua - 3, zt, m); M.tri([[*R[0], zt], [*R[1], zt], [*R[2], zt + 0], [*((R[0] + R[2]) / 2), zt + 1.4]], np.zeros((4, 2)), m, [0, 1, 3, 1, 2, 3])
    Q = np.array([a + nr * hw, b + nr * hw, b - nr * hw, a - nr * hw]); IMPALCATI.append((Q, (a, t, S, Z))); LIBERO.append(np.array([a + nr * (hw - .45) - t * 3, b + nr * (hw - .45) + t * 3, b - nr * (hw - .45) + t * 3, a - nr * (hw - .45) - t * 3])); return M, S, Z, t, nr
@monumento
def trinita():
    M, S, Z, t, nr = ponte("trinita", (-428.3, -424.9), (-470.0, -516.4), 11.0, 3, 7.4, CONCI, 1.0, (170, 16), forma="ellisse", pile_larghe=1.0); a, L = np.array([-428.3, -424.9]), S[-1]
    for s, k in ((3.5, 0), (L - 3.5, 1)):
        for sg in (-1, 1): p = a + t * s + nr * sg * 5.9; z = np.interp(s, S, Z); M.scatola(p, math.degrees(math.atan2(t[1], t[0])), 1.6, 1.6, z - 3, z + 2.1, MARMO); g_s = {(-422.8, -426.5): "matrona_a", (-432.5, -421.8): "apollo", (-474.9, -512.1): "matrona_b", (-464.3, -517.0): "togato"}; q_ = min(g_s, key=lambda k_: math.hypot(k_[0] - p[0], k_[1] - p[1])); M.scan(g_s[q_], *p, z + 2.1, 2.9, math.degrees(math.atan2(*(t * (1 if s < L / 2 else -1))[::-1])) + 180, 0)
    return M
@monumento
def carraia(): return ponte("carraia", (-660.6, -280.9), (-725.5, -402.6), 17.0, 5, 4.4, CONCI, 1.0, (140, 14), piano=50)[0]
@monumento
def grazie(): return ponte("grazie", (257.3, -700.5), (215.6, -834.5), 18.0, 5, 2.8, MARMO, .9, (140, 14), piano=50, forma="piatto")[0]
@monumento
def vespucci(): return ponte("vespucci", (-1008.0, -92.5), (-1095.2, -231.0), 19.0, 3, 3.2, MARMO, .8, (130, 14), piano=50, forma="piatto", zacqua=36.82 if False else 41.6)[0]
@monumento
def sanniccolo(): return ponte("sanniccolo", (1240.5, -827.5), (1222.4, -958.6), 21.4, 1, 22.4, MARMO, .9, (120, 14), piano=50, forma="piatto", zacqua=45.8)[0]
@monumento
def pontevecchio():
    """rifatto bottega per bottega: quote e sporgenze dal rilievo laser, larghezze e altezze dalle due foto frontali raddrizzate (s = metri da nord a sud, d = metri dall'asse, positivi verso valle)"""
    a, b = np.array([-194.4, -528.0]), np.array([-245.2, -632.0]); L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); W = lambda s, d: a + t * s + nr * d; Z0A = 41.6
    S = np.linspace(0, L, 61); Z = np.interp(S / L, [0, .12, .3, .5, .7, .88, 1], [48.5, 48.9, 49.9, 50.35, 49.9, 48.7, 48.1]); top = lambda s: float(np.interp(s, S, Z)); M = Mo("pontevecchio", *((a + b) / 2), Z0A, (165, 18)); rng = np.random.default_rng(5)
    J = [60 + i for i, p in enumerate(PIANI) if p["m"] == "pontevecchio"]; FOTO_ = {1: [(-99, 2.3, INTON), (2.3, 50.3, J[0]), (50.3, 98.3, J[1]), (98.3, 999, INTON)], -1: [(-99, 2.3, INTON), (2.3, 50.3, J[3]), (50.3, 98.3, J[2]), (98.3, 999, INTON)]}
    hv, DW, DE, CW, CE, c0, c1 = 4.6, 9.6, -10.9, -5.0, -10.9, 43.95, 62.0; box_ = lambda s0, z0, s1, z1: Polygon([(s0, z0), (s1, z0), (s1, z1), (s0, z1)])
    def faccia(P, d, sg, mat=None):
        """parete parallela al fiume, sagoma P in (s, quota), alla distanza d; senza materiale prende la foto del suo lato"""
        for lo, hi, m in (FOTO_[sg] if mat is None else [(-99, 999, mat)]):
            G = P.intersection(box_(lo, 0, hi, 99))
            for g in getattr(G, "geoms", [G]):
                if g.geom_type != "Polygon" or g.area < 1e-3: continue
                g = orient(Polygon([(sg * x, y) for x, y in g.exterior.coords], [[(sg * x, y) for x, y in i.coords] for i in g.interiors])); R = [np.array(g.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in g.interiors]; V = np.concatenate(R)
                I = earcut.triangulate_float64(V, np.cumsum([len(r) for r in R]).astype(np.uint32)); M.tri(np.array([[*W(sg * x, d), y] for x, y in V]), np.c_[V[:, 0], V[:, 1] - Z0A], m, I, np.array([nr[0] * sg, nr[1] * sg, 0.]))
    # tre arcate ribassate misurate sulle foto, piloni a punta
    ARC = [(7.6, 32.8, 44.9, 48.35), (39.7, 66.3, 45.1, 49.0), (73.1, 98.3, 44.9, 48.4)]
    def arco_(s0, s1, zi, zc, n=18): h = zc - zi; r = ((s1 - s0) ** 2 / 4 + h * h) / (2 * h); m = (s0 + s1) / 2; x = np.linspace(s0, s1, n + 1); return np.c_[x, np.sqrt(np.maximum(r * r - (x - m) ** 2, 0)) - r + zc]
    corpo = Polygon([(0, Z0A - 3), (L, Z0A - 3)] + [(s, top(s)) for s in np.linspace(L, 0, 41)])
    for q in ARC: A_ = arco_(*q); corpo = corpo.difference(Polygon([(q[0], Z0A - 4), *A_, (q[1], Z0A - 4)]))
    for sg, d in ((1, DW), (-1, DE)):
        for lo, hi, mm in ((-9, 2.3, CONCI), (2.3, 98.3, None), (98.3, 999, CONCI)): faccia(corpo.intersection(box_(lo, 0, hi, 99)), d, sg, mm)
    for q in ARC:
        A_ = np.r_[[[q[0], Z0A - 3]], arco_(*q), [[q[1], Z0A - 3]]]
        for (s0, z0), (s1, z1) in zip(A_[:-1], A_[1:]): M.quad([*W(s0, DW), z0], [*W(s0, DE), z0], [*W(s1, DE), z1], [*W(s1, DW), z1], CONCI)
    def spigolo(s0, z0, d0, s1, z1, d1, sg):
        """faccia verticale obliqua di un pilone, con la foto"""
        P = [(s0, d0), (s1, d1)] if sg > 0 else [(s1, d1), (s0, d0)]; m = [m for lo, hi, m in FOTO_[sg] if lo <= (s0 + s1) / 2 < hi][0]; (sa, da), (sb, db) = P; M.quad([*W(sa, da), z0], [*W(sb, db), z0], [*W(sb, db), z1], [*W(sa, da), z1], m)
    for s0, s1 in ((32.75, 39.7), (66.25, 73.1)):
        for sg, d, dp in ((1, DW, 14.6), (-1, DE, -15.6)):
            sm = s0 + (s1 - s0) * (.40 if sg > 0 else .54); zt = 49.75 if sg > 0 else 49.2; m = d + sg * 1.2; spigolo(s0, Z0A - 3, m, sm, zt, dp, sg); spigolo(sm, Z0A - 3, dp, s1, zt, m, sg)
            for x, k in ((s0, -1), (s1, 1)): P = (W(x, d), W(x, m)) if k * sg < 0 else (W(x, m), W(x, d)); M.muro(*P[::-1], Z0A - 3, zt, CONCI)
            R = [W(s0, d), W(s0, m), W(sm, dp), W(s1, m), W(s1, d)]; M.piano(R, zt, CONCI)
    for s0, s1 in zip(S[:-1], S[1:]): M.quad([*W(s0, DW), top(s0)], [*W(s1, DW), top(s1)], [*W(s1, DE), top(s1)], [*W(s0, DE), top(s0)], LASTRE, [[s0, DW], [s1, DW], [s1, DE], [s0, DE]])
    IMPALCATI.append((np.array([W(-1, DW), W(L + 1, DW), W(L + 1, DE), W(-1, DE)]), (a, t, S, Z))); LIBERO.append([W(-3, hv - .15), W(L + 3, hv - .15), W(L + 3, -hv + .15), W(-3, -hv + .15)]); LIBERO.append([W(c0 + .3, DW - .55), W(c1 - .3, DW - .55), W(c1 - .3, 4), W(c0 + .3, 4)])
    # ---- lato strada: le vetrine vere degli orafi
    VETR = json.load(open(f"{CACHE}/botteghe.json")) if os.path.exists(f"{CACHE}/botteghe.json") else []; VETR = VETR or [["", 3.6]]; uso = [0] * len(VETR)
    def fronte(A, B, z, zt):
        """una bottega fotografata dopo l'altra, poi intonaco fino alla gronda"""
        l = lung(A, B); n = max(1, round(l / 4.0)); w = l / n; hh = min(5.3, zt - z); t_ = (B - A) / l; o = np.array([t_[1], -t_[0]])
        for j in range(n):
            c = [(abs(math.log(v[1] / w)) + .30 * uso[i] + .15 * rng.random(), i) for i, v in enumerate(VETR)]; i = min(c)[1]; uso[i] += 1; P, Q = A + t_ * w * j, A + t_ * w * (j + 1); N = np.array([o[0], o[1], 0.])
            M.tri([[*P, z], [*Q, z], [*Q, z + hh], [*P, z + hh]], [[0, 0], [w, 0], [w, hh], [0, hh]], BOTTEGA, [0, 1, 2, 0, 2, 3], N, extra=(int(w * 20), 106, i))
        M.muro(A, B, z - .6, z + .02, PIETRA)
        if zt - z > 5.35: M.muro(A, B, z + 5.3, zt, INTON, [("rett", w * (j + .5), z + 5.75, .95, min(1.25, zt - z - 6.1), VETRATA, .2, SERENA) for j in range(n)] if zt - z > 6.9 else ())
        zz = z + min(hh, 5.3) - .12; e = o * .62; M.quad([*(A + e), zz - .16], [*(B + e), zz - .16], [*B, zz + .14], [*A, zz + .14], COPPI); M.quad([*A, zz + .06], [*B, zz + .06], [*(B + e), zz - .2], [*(A + e), zz - .2], LEGNO); M.quad([*(A + e), zz - .22], [*(B + e), zz - .22], [*(B + e), zz - .14], [*(A + e), zz - .14], LEGNO)
    # ---- le botteghe: s inizio, s fine, fondo, gronda, colmo (0 = terrazza), sporgenza, colore dei fianchi
    OV = [(2.4, 6.5, 47.2, 58.3, 59.0, 15.6, 5), (6.5, 10.2, 46.5, 60.6, 61.6, 10.9, 5), (10.2, 13.7, 49.7, 57.8, 58.8, 12.2, 13), (13.7, 23.3, 50.0, 57.9, 58.6, 10.8, 3), (23.3, 26.5, 50.0, 57.7, 58.9, 11.0, 8), (26.5, 33.1, 50.1, 58.2, 0, 10.7, 6), (33.1, 37.6, 50.2, 59.2, 0, 15.0, OCRA),
          (37.6, c0, 50.2, 57.7, 58.6, 10.9, 11), (c1, 65.6, 50.1, 57.9, 0, 10.9, OCRA), (65.6, 68.3, 50.1, 57.3, 0, 11.6, OCRA), (68.3, 71.6, 50.2, 55.5, 56.0, 14.7, 1), (71.6, 75.8, 50.2, 57.9, 58.6, 12.5, 1), (75.8, 79.6, 50.1, 57.9, 58.5, 12.6, 13), (79.6, 83.0, 50.0, 57.9, 0, 12.6, 6), (83.0, 89.3, 49.9, 58.0, 0, 11.0, 8), (89.3, 92.6, 49.8, 58.0, 0, 11.1, 1), (92.6, 96.0, 49.8, 58.0, 0, 11.1, 9), (96.0, 98.5, 49.8, 57.9, 58.3, 11.1, 9)]
    ES = [(7.6, 12.2, 49.0, 54.6, 0, -12.6, OCRA), (12.2, 15.5, 49.0, 54.9, 0, -13.0, OCRA), (15.5, 18.4, 49.2, 56.9, 57.4, -13.0, OCRA), (18.4, 21.7, 49.2, 55.4, 0, -13.3, OCRA), (21.7, 24.9, 49.4, 54.9, 0, -13.7, 7), (24.9, 28.0, 49.4, 55.0, 55.5, -14.1, 0), (28.0, 31.0, 49.6, 56.7, 57.3, -14.3, OCRA), (31.0, 34.0, 49.6, 56.7, 57.3, -14.8, 13), (34.0, 37.3, 49.5, 56.7, 57.3, -15.9, 13), (37.3, 40.4, 49.9, 56.6, 57.2, -13.4, OCRA), (40.4, c0, 49.9, 54.7, 0, -12.7, OCRA),
          (c1, 65.8, 49.5, 56.2, 56.9, -14.0, 14), (65.8, 67.6, 49.5, 55.0, 55.6, -14.2, 14), (67.6, 72.4, 49.3, 55.7, 56.6, -17.6, 1), (72.4, 75.4, 49.8, 56.6, 57.3, -15.4, 13), (75.4, 78.7, 49.5, 54.9, 0, -15.2, 7), (78.7, 81.8, 49.6, 56.4, 56.9, -15.0, 9), (81.8, 84.9, 49.6, 54.2, 54.7, -14.4, 7), (84.9, 88.0, 49.6, 54.2, 0, -12.9, 14), (88.0, 91.2, 49.5, 54.2, 54.7, -13.8, 9), (91.2, 94.3, 49.4, 54.2, 54.7, -14.4, 1)]
    finto = lambda l, z, zt: [("rett", l * u_, z + zz_, .9, 1.3, VETRATA, .16, SERENA) for u_ in (.32, .7) for zz_ in ((1.3, 4.1) if zt - z > 6.6 else (1.3,))]
    def fianchi(s0, s1, d0, d1, zb, zt, w, aperti=()):
        for s, k in ((s0, -1), (s1, 1)): P = (W(s, d0), W(s, d1)) if k * (1 if d1 > d0 else -1) < 0 else (W(s, d1), W(s, d0)); M.w = w; M.muro(*P[::-1], zb, zt, INTON, finto(abs(d1 - d0), top(s), zt) if s in aperti else ()); M.w = 0
    def sotto(s0, s1, zb, d0, d1):
        """solaio di legno a sbalzo e saettoni"""
        if abs(d1 - d0) < .3: return
        M.piano([W(s0, d0), W(s0, d1), W(s1, d1), W(s1, d0)], zb, LEGNO, True); n = max(2, round((s1 - s0) / 1.35)); g = 1 if d1 > 0 else -1
        for j in range(n): s = s0 + (s1 - s0) * (j + .5) / n; tubo3(M, (*W(s, d0 - g * .1), zb - min(1.9, .55 + .6 * abs(d1 - d0))), (*W(s, d1 - g * .25), zb + .05), .11, .10, LEGNO, 4)
    def falda(s0, s1, d0, z0, d1, z1, sp=.42):
        """una falda di coppi con gronda sporgente: d0 colmo, d1 gronda"""
        g = 1 if d1 > d0 else -1; k = (z1 - z0) / abs(d1 - d0); de, ze = d1 + g * sp, z1 + k * sp; P = [[*W(s0, de), ze], [*W(s1, de), ze], [*W(s1, d0), z0], [*W(s0, d0), z0]]; P = P if g < 0 else [P[1], P[0], P[3], P[2]]; M.quad(*P, COPPI); H = [[*p[:2], p[2] - .12] for p in P]; M.quad(*H[::-1], LEGNO); M.quad(H[0], H[1], P[1], P[0], COPPI)
    for s0, s1, zb, zt, zc, d, w in OV:
        z = top((s0 + s1) / 2); faccia(box_(s0, zb, s1, zt), d, 1); fronte(W(s1, hv), W(s0, hv), z, min(zt, 58.0)); fianchi(s0, s1, hv, d, zb, zt, w, (c0, c1)); sotto(s0, s1, zb, DW, d)
        if zc: m = (hv + d) / 2; falda(s0, s1, m, zc, d, zt); falda(s0, s1, m, zc, hv, zt, .3); M.w = w; [M.tri([[*W(s, hv), zt], [*W(s, d), zt], [*W(s, m), zc - .05]], [[0, 7], [3, 7], [1.5, 8]], INTON, [0, 1, 2]) for s in (s0 + .02, s1 - .02)]; [M.tri([[*W(s, d), zt], [*W(s, hv), zt], [*W(s, m), zc - .05]], [[0, 7], [3, 7], [1.5, 8]], INTON, [0, 1, 2]) for s in (s0 + .02, s1 - .02)]; M.w = 0
        else: M.piano([W(s0, hv), W(s0, d), W(s1, d), W(s1, hv)][::-1], zt - .55, LASTRE); [M.muro(*P, zt - .6, zt, INTON) for P in ((W(s1, d - .18), W(s0, d - .18)),)]
    fronte(W(2.38, 15.6), W(2.38, hv), top(2.4), 58.3)          # testata verso Por Santa Maria
    # torrette che spuntano sopra le botteghe a valle
    for s0, s1, d0, d1, z0, z1, zc, w in ((2.7, 6.7, 5.4, 13.6, 58.2, 60.8, 61.9, 5), (65.6, 73.0, 5.0, 10.6, 57.2, 60.5, 0, OCRA), (69.6, 72.6, 5.0, 12.4, 55.4, 58.4, 59.2, 1)):
        faccia(box_(s0, z0, s1, z1), d1, 1); fianchi(s0, s1, d0, d1, z0, z1, w); M.w = w; M.muro(W(s1, d0), W(s0, d0), z0, z1, INTON); M.w = 0
        if zc: m = (d0 + d1) / 2; falda(s0 - .3, s1 + .3, m, zc, d1, z1); falda(s0 - .3, s1 + .3, m, zc, d0, z1)
        else: M.piano([W(s0, d0), W(s0, d1), W(s1, d1), W(s1, d0)][::-1], z1 - .5, LASTRE)
    for s0, s1, zb, zt, zc, d, w in ES:
        z = top((s0 + s1) / 2); faccia(box_(s0, zb, s1, zt), d, -1); fianchi(s0, s1, CE, d, zb, zt, w); sotto(s0, s1, zb, DE, d)
        if zc: falda(s0, s1, CE, zc + .35, d, zt, .35)
        else: M.piano([W(s0, CE), W(s1, CE), W(s1, d), W(s0, d)][::-1], zt - .6, LASTRE); M.muro(W(s0, d + .18), W(s1, d + .18), zt - .65, zt, INTON)
    for s0, s1 in ((3.0, c0), (c1, 104.)):                                          # botteghe a monte, lato strada, in tratti di 8-9 metri
        n = max(1, round((s1 - s0) / 8.5)); q = (s1 - s0) / n; [fronte(W(s0 + q * j, -hv), W(s0 + q * (j + 1), -hv), top(s0 + q * (j + .5)), top(s0 + q * (j + .5)) + 6.0) for j in range(n)]
    for s in (c0, c1): M.w = OCRA; M.muro(*((W(s, -hv), W(s, CE)) if s == c1 else (W(s, CE), W(s, -hv))), 49, 57.2, INTON, finto(6.3, top(s), 56)); M.w = 0
    # ---- Corridoio Vasariano, con i tre archi del belvedere
    AR = [(47.15, 5.3), (53.2, 4.95), (59.2, 5.25)]; zp = top(53); s0, s1, ze, zc = 1.2, 94.4, 60.9, 62.35; archi = [Polygon([(m + x, y) for x, y in np.array(FORME["arco"](w, 56.5 - zp + .3)) + [0, zp - .3]]) for m, w in AR]
    est = box_(s0, 48.6, s1, ze); ov1 = box_(c0, zp - .3, c1, ze); ov2 = unary_union([box_(s0, 58.6, 65.5, ze), box_(73.2, 58.6, s1, ze)]).difference(ov1); ov3 = unary_union([box_(s0, 54.6, c0, 58.6), box_(c1, 54.6, s1, 58.6), box_(65.5, 58.6, 73.2, ze)])
    for A_ in archi: est = est.difference(A_); ov1 = ov1.difference(A_)
    faccia(est, CE, -1); faccia(ov1, CW, 1); faccia(ov2, CW, 1); M.w = OCRA; faccia(ov3, CW, 1, INTON); M.w = 2
    for sg, d in ((-1, CE), (1, CW)):
        dd = d - sg * .85; muro_ = box_(c0, zp - .3, c1, 57.2)
        for A_ in archi:
            muro_ = muro_.difference(A_); C = np.array(orient(A_).exterior.coords)
            for (x0, y0), (x1, y1) in zip(C[:-1], C[1:]):
                if abs(y0 - y1) < 1e-6 and y0 < zp: continue
                P = [[*W(x0, d), y0], [*W(x0, dd), y0], [*W(x1, dd), y1], [*W(x1, d), y1]]; M.quad(*(P if sg > 0 else P[::-1]), CONCI)
        faccia(muro_, dd, -sg, INTON)
        for x in (50.3, 56.15): BLOCCO.append([W(x - .55, d), W(x + .55, d), W(x + .55, dd), W(x - .55, dd)])
    M.piano([W(c0, CW), W(c1, CW), W(c1, CE), W(c0, CE)], 57.2, INTON, True); M.muro(W(s0, CE), W(s0, CW), 56.8, ze, INTON); M.muro(W(s1, CW), W(s1, CE), 56.8, ze, INTON); mc = (CW + CE) / 2; falda(s0 - .3, s1 + .2, mc, zc, CE, ze, .5); falda(s0 - .3, s1 + .2, mc, zc, CW, ze, .5); M.w = 0
    # casa gialla d'angolo a sud, dove il Corridoio gira attorno alla torre
    M.w = 8; h0, h1, dz = 94.3, 107.4, -15.2; faccia(box_(h0, 48.2, h1, 62.6), dz, -1); M.muro(W(h0, dz), W(h0, CW), 54, 62.6, INTON); M.muro(W(h1, CW), W(h1, dz), 47.5, 62.6, INTON); M.muro(W(h1, CW), W(h0, CW), 54.6, 62.6, INTON, [("rett", 1.8 + 3.1 * j, 57.6, 1.0, 1.7, VETRATA, .2, SERENA) for j in range(4)]); M.w = 0; mc = (dz + CW) / 2; falda(h0 - .3, h1 + .3, mc, 65.0, dz, 62.6, .5); falda(h0 - .3, h1 + .3, mc, 65.0, CW, 62.6, .5)
    # parapetti del belvedere
    for sg, d, zt in ((1, DW, 51.4), (-1, DE, 51.1)):
        faccia(box_(c0, top(c0) - .1, c1, zt), d + sg * .02, sg); faccia(box_(c0, zp - .5, c1, zt), d - sg * .42, -sg, PIETRA); M.piano([W(c0, d + sg * .06), W(c1, d + sg * .06), W(c1, d - sg * .46), W(c0, d - sg * .46)][::sg], zt, PIETRA)
    LIBERO.append([W(c0 + .4, -4), W(c1 - .4, -4), W(c1 - .4, DE + .95), W(c0 + .4, DE + .95)]); z = zp
    p = W((c0 + c1) / 2, 6.9); M.tornio(*p, [(1.25, z), (1.25, z + .16), (1.0, z + .18), (1.0, z + .5), (.82, z + .62)], 8, MARMO, 22.5, False); M.scatola(p, 25, .98, .98, z + .6, z + .8, MARMO); M.scatola(p, 25, .80, .80, z + .8, z + 2.2, MARMO); M.cornice(rettangolo(p, 25, .80, .80), z + 2.2, .22, .14, MARMO); M.scatola(p, 25, .62, .62, z + 2.42, z + 2.55, MARMO)
    M.tornio(*p, [(.16, z + 2.55), (.14, z + 2.68), (.30, z + 2.80), (.36, z + 3.02), (.30, z + 3.16), (.12, z + 3.24), (.11, z + 3.32)], 10, STATUA, w=1); M.sfera(*p, z + 3.47, .19, STATUA, 8, w=1); BLOCCO.append(rettangolo(p, 25, 1.7, 1.7)); inferriata(M, poligono(*p, 1.75, 10), z, 1.15); return M

def inferriata(M, R, z, h, passo=.16):
    """ringhiera di ferro: due correnti e bacchette sottili"""
    k = len(R)
    for i in range(k):
        a, b = np.asarray(R[i], float), np.asarray(R[(i + 1) % k], float); l = lung(a, b); an = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for q in (.12, h - .05): M.scatola((a + b) / 2, an, l, .035, z + q, z + q + .04, STATUA, w=1, det=True)
        n = max(2, int(l / passo))
        for j in range(n): M.scatola(a + (b - a) * j / n, an, .05 if j == 0 else .02, .05 if j == 0 else .02, z, z + h + (.12 if j == 0 else .05), STATUA, w=1, det=True)
@monumento
def corridoio():
    """Corridoio Vasariano fuori dal ponte: portico sul lungarno, cavalcavia verso gli Uffizi, mensole attorno alla Torre dei Mannelli, arco su Via de' Bardi. Misure dal LiDAR 2023."""
    z = 47.3; M = Mo("corridoio", -170, -590, z, (120, 16)); OCR = 1; M.w = OCR; a, b = np.array([-189.8, -527.8]), np.array([-100.9, -572.3]); t = (b - a) / lung(a, b); q = np.array([t[1], -t[0]]); W = lambda s, d=0.: a + t * s + q * d      # q guarda il fiume
    an = math.degrees(math.atan2(t[1], t[0])); d0, d1 = .35, 5.05; S0, SE, S1 = .2, 99.0, 104.6; zc, zf, zg, zk = z + 8.5, z + 9.15, 61.45, 62.65; nb = 15; p = (SE - 3.4) / nb; pil = 2.05
    def finestre(l, n, z0=z + 10.5, larg=.86, h=1.12): return [("rett", l * (j + .5) / n, z0, larg, h, VETRATA, .3, SERENA) for j in range(n)]
    def riquadri(P, n, z0=z + 10.5, larg=.86, h=1.12):                     # cornice di pietra e grata davanti a ogni finestrella
        A, B = P; l = lung(A, B); u = (B - A) / l; o = np.array([u[1], -u[0]]); g = math.degrees(math.atan2(u[1], u[0]))
        for j in range(n):
            c = A + u * l * (j + .5) / n + o * .03
            for e in (-1, 1): M.scatola(c + u * e * (larg / 2 + .08), g, .16, .10, z0 - .16, z0 + h + .16, SERENA, det=True)
            for zz in (z0 - .2, z0 + h): M.scatola(c, g, larg + .4, .14, zz, zz + .18, SERENA, det=True)
            for e in range(5): M.scatola(c + u * (e - 2) * larg / 5, g, .025, .03, z0, z0 + h, STATUA, w=1, det=True)
            for e in range(4): M.scatola(c, g, larg, .03, z0 + h * (e + .5) / 4, z0 + h * (e + .5) / 4 + .025, STATUA, w=1, det=True)
    arc = lambda l, da: [("arco", da + p * (j + .5), z - .2, p - pil, 7.5) for j in range(nb)]
    # due file di arcate alte, verso la strada (con piedritti a terra) e verso l'Arno (con parapetto)
    A_, B_ = W(SE, d0), W(3.4, d0); M.muro2(A_, B_, z - .6, zf, INTON, [(*f, .95, INTON) if False else (f[0], f[1], f[2], f[3], f[4], None) for f in arc(SE - 3.4, 0)], .95)
    A2, B2 = W(3.4, d1), W(SE, d1); M.muro2(A2, B2, z - .6, zf, INTON, [(f[0], f[1], z + .95, f[3], 6.35, None) for f in arc(SE - 3.4, 0)], .95); M.muro(A2, B2, 40.2, z - .55, CONCI); M.fascia([W(S0, d1), W(S1, d1)], z - .75, .35, .14, SERENA, False)
    for j in range(nb + 1):
        s = 3.4 + p * j; ec = 0 if 0 < j < nb else (.0)
        for D, sg in ((d0, -1), (d1, 1)):
            c = W(s, D + .02 * sg); l0, l1 = pil * .5, pil * .5
            if j == 0: l0 = 0
            if j == nb: l1 = 0
            M.fascia([W(s - l0, D), W(s + l1, D)] if sg > 0 else [W(s + l1, D), W(s - l0, D)], z + 5.02, .26, .09, INTON, False)          # imposta
        # arcatelle trasversali: danno la fuga di archi del camminamento
        e0, e1 = W(s - .55, d0 + .95), W(s - .55, d1 - .95); l = lung(e0, e1); M.muro2(e1, e0, z - .4, zc, INTON, [("arco", l / 2, z - .2, 1.95, 3.9, None)], 1.1); BLOCCO.append([W(s - pil / 2, d0), W(s + pil / 2, d0), W(s + pil / 2, d0 + .95), W(s - pil / 2, d0 + .95)]); BLOCCO.append([W(s - pil / 2, d1), W(s + pil / 2, d1), W(s + pil / 2, d1 - .95), W(s - pil / 2, d1 - .95)])
        for x0, x1 in ((d0 + .9, d0 + .95 + (l - 1.95) / 2), (d1 - .95 - (l - 1.95) / 2, d1 - .9)): BLOCCO.append([W(s - .55, x0), W(s + .55, x0), W(s + .55, x1), W(s - .55, x1)])
    BLOCCO.append([W(S0, d1 - .3), W(S1, d1 - .3), W(S1, d1 + .1), W(S0, d1 + .1)])
    M.piano([W(S0, d0 - .02), W(S0, d1), W(S1, d1), W(S1, d0 - .02)], z + .06, LASTRE); M.piano([W(S0, d0), W(S0, d1), W(S1, d1), W(S1, d0)], zc, INTON, True); IMPALCATI.append((np.array([W(S0, d0 - .1), W(S1, d0 - .1), W(S1, d1), W(S0, d1)]), z + .06)); LIBERO.append([W(S0 - 1, d0 - .5), W(S1 + 1, d0 - .5), W(S1 + 1, d1 - .3), W(S0 - 1, d1 - .3)])
    # piloni alle due estremita', con il passaggio pedonale ad arco
    for s0, s1, test in ((S0, 3.4, 0), (SE, S1, 1)):
        if not test: M.muro(W(s1, d0), W(s0, d0), z - .6, zf, INTON)
        M.muro(W(s0, d1), W(s1, d1), 40.2, zf, INTON); s = s1 if test else s0; P0, P1 = (W(s, d1), W(s, d0)) if test else (W(s, d0), W(s, d1)); l = lung(P0, P1); M.muro2(P0, P1, z - .6, zf, INTON, [("arco", l / 2, z - .2, 2.0, 3.95, None)], .8)
        u = (P1 - P0) / l; o = np.array([u[1], -u[0]]); g = math.degrees(math.atan2(u[1], u[0])); T_ = np.linspace(0, math.pi, 13); c = P0 + u * l / 2 + o * .06      # mostra dell'arco
        for i in range(12): pt = lambda r, th: [*(c + u * math.cos(th) * r), z + 2.75 + math.sin(th) * r]; M.quad(pt(1.0, T_[i]), pt(1.42, T_[i]), pt(1.42, T_[i + 1]), pt(1.0, T_[i + 1]), INTON)
        for e in (-1, 1): M.scatola(c + u * e * 1.21, g, .42, .12, z - .3, z + 2.75, INTON); M.scatola(c + u * e * 1.21, g, .5, .18, z + 2.62, z + 2.8, INTON); BLOCCO.append(rettangolo(P0 + u * (l / 2 + e * 1.75) - o * .4, g, 1.45, .9))
    # cavalcavia sulla strada: due fronti con il grande arco ribassato
    dn = -6.6; C0, C1 = W(SE, dn), W(SE, d0); l = lung(C0, C1)
    for P0, P1 in ((W(SE, dn), W(SE, d0)), (W(S1, d0), W(S1, dn))): M.muro2(P0, P1, z - .6, zf, INTON, [("arco", l / 2, z - .2, 5.5, 7.1, None)], .7)
    M.piano([W(SE, dn), W(SE, d0), W(S1, d0), W(S1, dn)], zc, INTON, True)
    # il corridoio vero e proprio, con cornici, finestrelle e tetto in coppi
    G = [W(S0, d1), W(S1, d1), W(S1, dn), W(SE, dn), W(SE, d0), W(S0, d0)]; nn = (nb + 1, 2, 0, 1, nb, 1)
    for i in range(6):
        P0, P1 = G[i], G[(i + 1) % 6]; l = lung(P0, P1); n = nn[i]; M.muro(P0, P1, zf - .02, zg, INTON, finestre(l, n) if n else ())
        if n: riquadri((P0, P1), n)
    M.fascia(G, zc + .55, .22, .10, INTON); M.fascia(G, zc + .30, .10, .05, INTON); M.cornice(G, zg - .42, .42, .32, INTON); O = offset(G, .62); m0, m1 = W(S0 - .5, (d0 + d1) / 2), W((SE + S1) / 2, (d0 + d1) / 2); m2 = W((SE + S1) / 2, dn)
    M.piano(O, zg - .02, LEGNO, True); zr = zg + .02
    for P in ((O[0], O[1], m1, m0), (O[4], O[5], m0, m1), (O[1], O[2], m2, m1), (O[3], O[4], m1, m2)): l = lung(P[0], P[1]); w = 2.97; M.tri([[*P[0], zr], [*P[1], zr], [*P[2], zk], [*P[3], zk]], [[0, 0], [l, 0], [l - (w if np.allclose(P[2], m1) else 0), w * 1.08], [w if np.allclose(P[3], m1) else 0, w * 1.08]], COPPI, [0, 1, 2, 0, 2, 3])
    M.tri([[*O[5], zr], [*O[0], zr], [*m0, zk]], [[0, 0], [5.9, 0], [2.95, 3]], COPPI, [0, 1, 2])
    # attorno alla Torre dei Mannelli, su mensoloni di pietra
    T = np.array([(-238.1, -626.7), (-242.5, -634.7), (-234.1, -639.2), (-229.7, -631.3)]); u = (T[1] - T[0]) / lung(T[0], T[1]); o = np.array([u[1], -u[0]]); v = (T[2] - T[1]) / lung(T[1], T[2]); r = np.array([v[1], -v[0]]); sp = 1.75; zb, zt = 56.4, 60.9
    X = [T[0] + o * sp - u * 1.6, T[1] + o * sp + r * sp, T[2] + r * sp, T[2], T[1], T[0] - u * 1.6]                                      # contorno in pianta della parte a sbalzo
    for P0, P1, n in ((X[0], X[1], 3), (X[1], X[2], 3), (X[5], X[0], 0)):
        l = lung(P0, P1); M.muro(P0, P1, zb, zt, INTON, [("tondo", l * (j + .5) / n, zb + 2.0, .62, 0, VETRATA, .25, SERENA) for j in range(n)] if n else ()); M.fascia([P0, P1], zt - .35, .3, .3, INTON, False); d = (P1 - P0) / l; e = np.array([d[1], -d[0]]); g = math.degrees(math.atan2(d[1], d[0])); k = 4 if n else 0
        for j in range(k):                                                     # mensoloni obliqui e archetti
            c = P0 + d * (l * (j + .12 if j == 0 else j + .5 if j < k - 1 else j + .88) / k); f = d * .22; i0, i1 = c - e * (sp - .05), c
            for sg in (-1, 1): M.tri([[*(i0 + f * sg), zb - 2.9], [*(i1 + f * sg), zb - .45], [*(i1 + f * sg), zb], [*(i0 + f * sg), zb - 1.7]], [[0, 0], [sp, 2.4], [sp, 2.9], [0, 1.2]], SERENA, [0, 1, 2, 0, 2, 3], np.array([*(d * sg), 0.]))
            M.quad([*(i0 - f), zb - 2.9], [*(i0 + f), zb - 2.9], [*(i1 + f), zb - .45], [*(i1 - f), zb - .45], SERENA); M.quad([*(i1 - f), zb - .45], [*(i1 + f), zb - .45], [*(i1 + f), zb], [*(i1 - f), zb], SERENA); M.scatola(i1 - e * .1, g, .62, .3, zb - .12, zb + .06, SERENA)
        for j in range(max(k - 1, 0)):
            s0, s1 = [l * (h + .12 if h == 0 else h + .5 if h < k - 1 else h + .88) / k for h in (j, j + 1)]; w = s1 - s0; M.muro(P0 + d * s0 + e * .02, P0 + d * s1 + e * .02, zb - .02, zb + .85, INTON, top=[(w, zb + .02)] + [(w / 2 + w / 2 * math.cos(h), zb + .85 * math.sin(h) + .02) for h in np.linspace(0, math.pi, 9)][1:-1] + [(0, zb + .02)]) if False else None
    M.piano(X, zb, INTON, True); X2 = [X[0] + o * .5, X[1] + (o + r) * .5, X[2] + r * .5]
    for (P0, P1), (Q0, Q1) in (((X2[0], X2[1]), (T[0] - u * 1.6, T[1])), ((X2[1], X2[2]), (T[1], T[2]))): l = lung(P0, P1); M.quad([*P0, zt], [*P1, zt], [*Q1, zt + .85], [*Q0, zt + .85], COPPI, [[0, 0], [l, 0], [l - 2.2, 2.4], [0, 2.4]]); M.quad([*Q0, zt - .03], [*Q1, zt - .03], [*P1, zt - .03], [*P0, zt - .03], LEGNO)
    # arco su Via de' Bardi, fino alle case di Santa Felicita
    E0_, E1_, O0_, O1_ = np.array([-234.6, -640.4]), np.array([-241.5, -657.8]), np.array([-240.6, -638.6]), np.array([-247.4, -656.3]); zw = 48.1
    for P0, P1, inv in ((O0_, O1_, 0), (E1_, E0_, 1)):
        l = lung(P0, P1); F = [("arco", l * .24, zw - .4, 5.0, 5.0, None), ("arco", l * .70, zw - .4, 8.6, 6.9, None)]; F = [(f[0], l - f[1], *f[2:]) for f in F] if inv else F; M.muro2(P0, P1, zw - 1, 56.4, INTON, F, .75); M.muro(P0, P1, 56.38, 61.0, INTON, finestre(l, 4, 58.0, .9, 1.25)); riquadri((P0, P1), 4, 58.0, .9, 1.25); d = (P1 - P0) / l; e = np.array([d[1], -d[0]]); M.cornice([P0, P1], 60.6, .4, .3, INTON, False); P2, P3 = P0 + e * .6, P1 + e * .6; m_ = (E0_ + O0_) / 2, (E1_ + O1_) / 2; m_ = m_[::-1] if inv else m_
        M.quad([*P2, 60.98], [*P3, 60.98], [*m_[1], 62.1], [*m_[0], 62.1], COPPI, [[0, 0], [l, 0], [l, 3.6], [0, 3.6]]); M.quad([*P0, 60.95], [*P1, 60.95], [*P3, 60.95], [*P2, 60.95], LEGNO)
    M.piano([O0_, O1_, E1_, E0_], 55.4, INTON, True); LIBERO.append([O0_, O1_, E1_, E0_]); l = lung(O0_, O1_); d = (O1_ - O0_) / l
    for s0, s1 in ((-.2, .24 * l - 2.5), (.24 * l + 2.5, .70 * l - 4.3), (.70 * l + 4.3, l + .3)): BLOCCO.append([O0_ + d * s0, O0_ + d * s1, E0_ + d * s1, E0_ + d * s0]); [M.muro(*(P if sg > 0 else P[::-1]), zw - 1, 55.4, INTON) for s, sg in ((s0, -1), (s1, 1)) for P in ((O0_ + d * s, E0_ + d * s),)]
    M.w = 0; return M

# =============================================================================================== CHIESE
@monumento
def santacroce():
    U = np.array(IMP["SCroce"][0]); a, b = np.array([520.4, -468.1]), np.array([500.9, -505.0]); z = 48.4; L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); M = Mo("santacroce", 560, -515, z, (175, 32)); M.pan = (1.7, 3.0); W = lambda s, d=0: a + t * s + nr * d; o = 1.0
    c = L / 2; an = math.degrees(math.atan2(t[1], t[0])); A, B = W(0, o), W(L, o); g = L / 41.7
    P = [(L, z + 22.4), (39.5 * g, z + 22.6), (35.4 * g, z + 26.8), (32.0 * g, z + 23.0), (32.0 * g, z + 35.9), (29.2 * g, z + 36.0), (20.75 * g, z + 43.6), (12.4 * g, z + 36.0), (9.5 * g, z + 35.9), (9.5 * g, z + 23.0), (5.9 * g, z + 26.7), (2.3 * g, z + 22.6), (0, z + 22.4)]
    F = [("ogiva", 20.9 * g, z + 1.2, 6.3, 14.9, MARMO, .8, MARMO), ("ogiva", 5.85 * g, z + 1.2, 4.2, 10.5, MARMO, .6, MARMO), ("ogiva", 35.9 * g, z + 1.2, 4.2, 10.5, MARMO, .6, MARMO), ("tondo", 20.85 * g, z + 25.6, 5.9, 0, MARMO, .7, MARMO)]
    F, P = alza(z, .93, F, P); M.muro(A, B, z - 1, z + 20, MARMO, F, top=P); M.muro(W(L, -1), W(0, -1), z, z + 20, MARMO, top=[(L - q_, y) for q_, y in P[::-1]])
    for s0, s1, z0, z1, sp in ((0, 1.9, -1, 22, .45), (9.6, 11.9, -1, 34, .45), (29.8, 32.0, -1, 34, .45), (39.8, 41.7, -1, 22, .45), (0, 41.7, 21.4, 22.5, .6), (9.4, 32.1, 34.0, 34.6, .6), (0, 41.7, 16.3, 16.8, .2), (0, 3.3, 10.9, 11.4, .55), (8.5, 17.0, 10.9, 11.4, .55), (24.6, 33.2, 10.9, 11.4, .55), (38.5, 41.7, 10.9, 11.4, .55)): lastra(M, A, B, s0 * g, s1 * g, z + z0 * 0.93, z + z1 * 0.93, sp)
    for (s0, z0), (s1, z1) in zip(P[:-1], P[1:]):
        if abs(s0 - s1) > .1: M.quad([*W(s1, o + .02), z1], [*W(s0, o + .02), z0], [*W(s0, -1), z0], [*W(s1, -1), z1], MARMO)
        else: M.muro(W(s0, -1) if s0 < c else W(s0, o), W(s0, o) if s0 < c else W(s0, -1), min(z0, z1), max(z0, z1), POLI)
    M.muro(W(0, -1), W(0, o), z - 1, z + 20.8, POLI); M.muro(W(L, o), W(L, -1), z - 1, z + 20.8, POLI)
    for q, zt, h in ((1.0, 22.5, 6.4), (10.9, 36.0, 6.2), (30.6, 36.0, 6.2), (40.6, 22.5, 6.4)): M.scatola(W(q * g, .4), an, 1.3, 1.3, z + zt * .93 - .2, z + zt * .93 + 2.2, MARMO); M.pinnacolo(*W(q * g, .4), z + zt * .93 + 2.0, h - 2.0, .8, MARMO, det=False)
    M.pinnacolo(*W(20.75 * g, .3), z + 40.3, 3.6, .5, MARMO, det=False); M.pinnacolo(*W(5.9 * g, .3), z + 24.6, 2.2, .35, MARMO); M.pinnacolo(*W(35.4 * g, .3), z + 24.7, 2.2, .35, MARMO)
    for k in range(7): r = [W(-1.2, 4.6 - k * .4 + .6), W(L + 1.2, 4.6 - k * .4 + .6), W(L + 1.2, 0), W(-1.2, 0)]; M.prisma(r[::-1] if Polygon(r).exterior.is_ccw is False else r, z - .8, z + .18 * (k + 1), LASTRE, LASTRE)
    IMPALCATI.append((np.array([W(-1.2, 2.9), W(L + 1.2, 2.9), W(L + 1.2, 0), W(-1.2, 0)]), z + 1.26)); IMPALCATI.append((np.array([W(-1.2, 4.1), W(L + 1.2, 4.1), W(L + 1.2, 2.9), W(-1.2, 2.9)]), z + .65)); 
    # campanile a cuspide (Baccani)
    x, n = 599.9, -563.9; M.luce = (170, 80); an2 = -28.5; S = rettangolo((x, n), an2, 7.0, 7.0)
    for i in range(4): M.muro(S[i], S[(i + 1) % 4], 60, 104, CONCI, [("ogiva", 3.5, 76, 1.5, 5, BUIO, .5), ("ogiva", 2.2, 90, 1.4, 8, BUIO, .6), ("ogiva", 4.8, 90, 1.4, 8, BUIO, .6)])
    for zz in (72, 86, 103.4): M.cornice(S, zz, .8, .5, SERENA)
    for i in range(4): p, q = S[i], S[(i + 1) % 4]; M.muro(p, q, 104, 104.05, CONCI, top=[(7, 104), (3.5, 110), (0, 104)]); M.pinnacolo(*p, 104, 5, .55, SERENA, det=False)
    M.tornio(x, n, [(3.6, 104.0), (.12, 124.2)], 8, CONCI, 22.5 + an2, False); M.sfera(x, n, 124.4, .4, ORO); M.croce(x, n, 124.6, 1.7)
    D_ = np.array([519.6, -457.6]); zd = g_(*D_); an = 152; f_ = np.array([math.cos(R_(an)), math.sin(R_(an))]); e_ = np.array([-f_[1], f_[0]])            # Dante, coi quattro leoni sul basamento
    M.scatola(D_, an, 4.4, 4.4, zd - .5, zd + .28, SERENA); M.scatola(D_, an, 3.7, 3.7, zd + .28, zd + .62, MARMO); M.scatola(D_, an, 2.0, 2.0, zd + .62, zd + 3.5, MARMO); M.scatola(D_, an, 2.35, 2.35, zd + 3.2, zd + 3.5, MARMO); M.scatola(D_, an, 1.75, 1.75, zd + 3.5, zd + 4.1, MARMO); M.scan("dante", *D_, zd + 4.1, 5.5, an, 0); BLOCCO.append(rettangolo(D_, an, 4.2, 4.2))
    for q in (-1, 1):
        for r_ in (-1, 1): c = D_ + f_ * 1.38 * q + e_ * 1.38 * r_; M.scatola(c, an, .8, .8, zd + .62, zd + 1.0, MARMO); M.scan("marzocco", *c, zd + 1.0, 1.35, an + (0 if q > 0 else 180), 0, sx=r_)
    return M
@monumento
def santamarianovella():
    a, b = np.array([-526.0, 103.5]), np.array([-560.0, 104.4]); a, b = b, a; z = 45.95; L = lung(a, b); M = Mo("santamarianovella", -545, 150, z, (180, 24)); t = (b - a) / L; nr = np.array([t[1], -t[0]]); W = lambda s, d=0: a + t * s + nr * d; c = L / 2; o = .6; M.pan = (1.35, 2.7); z1, z2, z3 = z + 13.2, z + 17.0, z + 28.6
    q = 8.4; A, B = W(0, o), W(L, o); g = L / 34.0
    P = [(L, z + 17.3), (32.2, z + 17.6), (32.1, z + 18.9), (30.6, z + 20.0), (27.5, z + 21.6), (25.9, z + 23.4), (25.8, z + 24.6), (24.8, z + 24.9), (24.8, z + 27.5), (25.6, z + 28.0), (25.6, z + 28.6), (17.05, z + 33.0), (8.4, z + 28.5), (8.5, z + 27.9), (9.1, z + 27.5), (9.1, z + 24.6), (8.2, z + 24.5), (8.0, z + 23.3), (6.4, z + 21.5), (3.6, z + 20.1), (1.8, z + 18.8), (1.8, z + 17.5), (0, z + 17.3)]
    F = [("arco", 17.0, z + .4, 4.7, 9.7, MARMO, .9, MARMO), ("tondo", 17.0, z + 17.45, 5.0, 0, MARMO, .6, MARMO)] + [("ogiva", x_, z + 2.25, 2.0, 2.9, MARMO, .45, MARMO) for x_ in (3.55, 6.15, 11.45, 21.95, 27.35, 29.95)] + [("rett", x_, z + .3, 1.8, 4.2, MARMO, .5, MARMO) for x_ in (8.65, 24.7)]
    F, P = alza(z, 1.055, F, P); M.muro(A, B, z - 1, z + 15, MARMO, F, top=P); M.fascia([A, B], z - .3, 1.45, .28, MARMO, False)
    for s0, s1, z0, z1, sp in ((-.2, 34.2, 12.5, 13.15, .75), (-.2, 34.2, 16.6, 17.3, .6), (0, 1.1, -1, 12.5, .3), (32.4, 34, -1, 12.5, .3), (8.5, 25.6, 27.3, 28.0, .6), (0, 1.5, 13.1, 16.6, .25), (32.3, 34.0, 13.1, 16.6, .25), (9.1, 9.9, 17.6, 27.3, .25), (13.0, 13.8, 17.6, 25.6, .2), (20.1, 20.9, 17.6, 25.6, .2), (24.0, 24.8, 17.6, 27.3, .25)): lastra(M, A, B, s0 * g, s1 * g, z + z0 * 1.055, z + z1 * 1.055, sp)
    for s_ in (1.75, 13.1, 20.4, 31.75): M.colonna(*W(s_, o + .3), z, z + 13.1, .42, MARMO, 12)
    for (s0, z0_), (s1, z1_) in zip(P[:-1], P[1:]):
        if abs(s0 - s1) > .3: M.quad([*W(s1, o + (.5 if z0_ > z + 29.8 else .02)), z1_], [*W(s0, o + (.5 if z0_ > z + 29.8 else .02)), z0_], [*W(s0, -.8), z0_], [*W(s1, -.8), z1_], MARMO)
        else: M.muro(W(s0, -.8) if s0 < c else W(s0, o), W(s0, o) if s0 < c else W(s0, -.8), min(z0_, z1_), max(z0_, z1_), MARMO)
    M.muro(W(L, -.8), W(0, -.8), z + 15, z + 15.1, MARMO, top=[(L - q_, y) for q_, y in P[::-1]])
    M.muro(W(L, -.8), W(0, -.8), z, z2 + .5, PIETRA); M.muro(W(c + q, -.8), W(c - q, -.8), z2, z3 + .8, PIETRA); M.muro(W(0, -.8), W(0, o), z - 1, z2 + .6, POLI); M.muro(W(L, o), W(L, -.8), z - 1, z2 + .6, POLI)
    # campanile romanico
    x, n = -566.0, 184.0; M.luce = (150, 60); S = rettangolo((x, n), -1, 6.6, 6.6)
    for i in range(4): M.muro(S[i], S[(i + 1) % 4], 50, 97.6, CONCI, [("arco", 3.3, zz, w, 4.0, BUIO, .5, SERENA) for zz, w in ((72, 1.2), (79.5, 2.2), (87, 3.4))])
    for i in range(4):
        p, q_ = S[i], S[(i + 1) % 4]; tt = (q_ - p) / 6.6; nn = np.array([tt[1], -tt[0]]); [M.colonna(*(p + tt * (3.3 + e) - nn * .25), zz, zz + 2.6, .13, MARMO, 6) for zz, es in ((79.5, (0,)), (87, (-.6, .6))) for e in es]
        M.muro(p, q_, 97.6, 97.65, CONCI, top=[(6.6, 97.6), (3.3, 101), (0, 97.6)])
    for zz in (70, 77.6, 85.2, 93.5): M.cornice(S, zz, .5, .3, SERENA)
    M.tornio(x, n, [(4.6, 97.6), (.1, 109.6)], 4, MATTONE, 44, False); M.croce(x, n, 109.4, 1.8)
    M.luce = (150, 60); piazza_smn(M)
    return M
@monumento
def sanmarco():
    M = Mo("sanmarco", 210, 575, 50.5, (150, 60)); M.w = SIENA; S = [(0, 0), (0, 22.6), (.15, 23.9), (1.3, 23.95), (2.5, 24.5), (3.3, 25.5), (3.75, 26.8), (3.85, 28.2), (3.1, 28.8), (6.6, 30.35), (10.25, 31.55), (13.9, 30.35), (17.5, 28.8), (16.75, 28.2), (16.85, 26.8), (17.3, 25.5), (18.2, 24.5), (19.4, 23.95), (20.75, 23.9), (20.9, 22.6), (20.9, 0)]
    W = fronte(M, [("smarco", -1.1, -1.2, 22.1)], (200.8, 572.9), (219.3, 563.1), 50.5, S, o=.55, dietro=.6, mf=INTON, w=SIENA, cornici=[(-1.05, 21.95, 22.35, 23.25, .55), (-1.05, 21.95, 12.95, 13.65, .45), (3.05, 17.6, 28.0, 28.8, .5), (8.6, 12.0, 6.75, 7.3, .35)])
    M.w = 0
    for s in (.5, 20.3): p = W(s, 0); M.tornio(p[0], p[1], [(.62, 73.9), (.62, 74.8), (.3, 75.0), (.2, 75.5), (.62, 76.0), (.66, 76.4), (.3, 76.7), (.25, 77.1), (.05, 78.2)], 10, STATUA)
    p = W(10.25, 0); M.tornio(p[0], p[1], [(1.0, 81.6), (.8, 82.4), (.95, 82.6), (.35, 83.2), (.3, 83.7), (.08, 84.0)], 8, STATUA); M.croce(p[0], p[1], 83.9, 2.4); return M
@monumento
def ognissanti():
    M = Mo("ognissanti", -822, -104, 43.72, (150, 60)); S = [(0, 0), (0, 16.75), (5.0, 19.15), (5.0, 20.3), (4.4, 21.1), (5.2, 21.5), (6.6, 22.45), (8.2, 22.85), (9.9, 22.45), (11.3, 21.6), (12.0, 21.1), (11.5, 20.3), (11.5, 19.15), (16.4, 16.75), (16.4, 0)]
    fronte(M, [("ognissanti", -.6, -.6, 17.)], (-829.1, -98.3), (-816.8, -109.2), 43.72, S, o=.45, dietro=.6, mf=PIETRA, mt=SERENA, cornici=[(-.5, 16.9, 7.65, 8.15, .5), (-.5, 16.9, 16.45, 17.0, .5), (4.9, 11.6, 8.15, 8.3, .4), (6.3, 10.1, 3.75, 3.95, .2)])
    # campanile
    x, n = -778.5, -88.5; return M
@monumento
def carmine():
    M = Mo("carmine", -956, -580, 46.0, (150, 50)); fronte(M, [("carmine", 0., 0., 21.9)], (-945.2, -573.5), (-966.7, -569.2), 46.0, [(0, 0), (.15, 27.0), (10.95, 30.05), (21.35, 27.05), (21.35, 24.4), (21.88, 24.4), (21.88, 0)], o=.4, dietro=.8, gronda=.3, cornici=[(6.75, 16.05, 0, 9.3, .35, INTON, CREMA)]); return M
@monumento
def sanfrediano():
    M = Mo("sanfrediano", -952, -360, 45.65, (150, 50)); fronte(M, [("sfrediano", 0., 0., 25.4)], (-939.8, -357.8), (-964.1, -350.2), 45.65, [(0, 0), (0, 15.8), (5.35, 15.8), (5.35, 25.1), (12.7, 27.6), (20.0, 25.1), (20.0, 15.8), (25.38, 15.8), (25.38, 0)], o=.4, dietro=.8, gronda=.3)
    x, n = -957.0, -391.0; return M
@monumento
def santatrinita():
    """facciata di Bernardo Buontalenti (1593): pietra forte, quattro paraste giganti, timpano, rilievo della Trinita' sul portale"""
    a, b, z = (-403.06, -368.15), (-391.15, -345.4), 46.75; M = Mo("santatrinita", -397, -357, z, (150, 50)); M.w = 104; L, t, nr, AN, W = telaio(a, b); c = 11.8; o = .45; n0, n1 = 6.0, 17.6; sx, dx = 3.0, 21.65; h1 = 13.4
    S = [(0, -.8), (0, 11.0), (n0, 12.9), (n0, 21.7), (c, 24.2), (n1, 21.7), (n1, 12.9), (L, 11.0), (L, -.8)]
    fo = [("rett", c, .5, 2.7, 5.2, LEGNO, .36, SERENA), ("rett", sx, .5, 1.7, 3.7, LEGNO, .4, SERENA), ("rett", dx, .5, 1.7, 3.7, LEGNO, .4, SERENA), ("tondo", c, 15.4, 2.9, 0, VETRATA, .36, SERENA), ("rett", sx, 7.0, 1.3, 2.3, VETRATA, .4, SERENA), ("rett", dx, 7.0, 1.3, 2.3, VETRATA, .4, SERENA)]
    M.muro(W(0, o), W(L, o), z - .8, z + 5, INTON, [(f[0], f[1], z + f[2]) + f[3:] for f in fo], top=[(s, z + v) for s, v in S[1:-1]][::-1]); poli(M, W, nr, Polygon(S), -.8, z, INTON, verso=-1)
    for (s0, v0), (s1, v1) in zip(S[:-1], S[1:]): su = abs(s1 - s0) > .3; e = .5 if su else 0; M.quad([*W(s0, o + e), z + v0], [*W(s1, o + e), z + v1], [*W(s1, -.8), z + v1], [*W(s0, -.8), z + v0], COPPI if su else INTON); su and M.quad([*W(s0, o + e), z + v0 - .45], [*W(s1, o + e), z + v1 - .45], [*W(s1, o + e), z + v1], [*W(s0, o + e), z + v0], SERENA); su and M.quad([*W(s0, o), z + v0 - .45], [*W(s1, o), z + v1 - .45], [*W(s1, o + e), z + v1 - .45], [*W(s0, o + e), z + v0 - .45], SERENA)
    for s in (.7, n0 + .75, n1 - .75, L - .7):          # paraste giganti con festoni sotto i capitelli
        h = 9.9 if s in (.7, L - .7) else 11.4
        M.scatola(W(s, o + .15), AN, 1.3, .34, z - .3, z + h, INTON); M.scatola(W(s, o + .2), AN, 1.55, .5, z - .3, z + 1.1, INTON); M.scatola(W(s, o + .2), AN, 1.6, .5, z + h - .85, z + h, SERENA); p = W(s, o + .36); M.tornio(p[0], p[1], [(.02, z + h - 2.1), (.2, z + h - 1.7), (.28, z + h - 1.1), (.2, z + h - .85)], 8, SERENA)
    M.fascia([W(n0, o), W(n1, o)], z + 11.4, .95, .28, INTON, False); M.cornice([W(n0 - .3, o), W(n1 + .3, o)], z + 12.3, .8, .8, SERENA, False); [M.cornice([W(s0, o), W(s1, o)], z + 9.9, .55, .5, SERENA, False) for s0, s1 in ((0, n0), (n1, L))]
    for s in (n0 + .75, n1 - .75): M.scatola(W(s, o + .12), AN, 1.15, .28, z + 13.1, z + 20.4, INTON); M.scatola(W(s, o + .18), AN, 1.4, .42, z + 19.7, z + 20.4, SERENA)
    M.cornice([W(n0, o), W(n1, o)], z + 20.6, .75, .6, SERENA, False)
    finestra(M, W, AN, c, z + .5, 2.7, 5.2, SERENA, True, o); [finestra(M, W, AN, s, z + v, w, h, SERENA, tp, o) for s, v, w, h, tp in ((sx, .5, 1.7, 3.7, True), (dx, .5, 1.7, 3.7, True), (sx, 7.0, 1.3, 2.0, False), (dx, 7.0, 1.3, 2.0, False))]
    M.scatola(W(c, o + .1), AN, 3.0, .24, z + 7.9, z + 10.5, SERENA); p = W(c, o + .34); M.scan("profeta", p[0], p[1], z + 8.0, 2.1, AN - 90, 2); [M.sfera(*W(c + e * .85, o + .3), z + 9.0, .32, SERENA, 8) for e in (-1, 1)]; anello(M, W, c, z + 15.4 + 1.45, 1.46, 1.9, o + .06, SERENA, 24, a1=2 * math.pi)
    for i in range(3): r = [W(.6, o + 1.5 - i * .4), W(L - .6, o + 1.5 - i * .4), W(L - .6, 0), W(.6, 0)]; M.prisma(r if Polygon(r).exterior.is_ccw else r[::-1], z - .7, z - .02 + .16 * (i + 1), LASTRE, LASTRE)
    M.w = 0
    # Colonna della Giustizia: granito delle Terme di Caracalla, statua di porfido
    x, n = -376.2, -346.8; g = g_(x, n); [M.scatola((x, n), 8, 2 * r, 2 * r, g + h0, g + h1, PIETRA) for r, h0, h1 in ((2.1, -.4, .3), (1.75, .3, .6), (1.2, .6, 2.6), (1.4, 2.6, 2.9))]; M.tornio(x, n, [(.95, g + 2.9), (.98, g + 3.2), (.80, g + 3.45), (.78, g + 8), (.68, g + 13.6), (.74, g + 13.75), (.72, g + 13.9), (.98, g + 14.7)], 22, SERENA); M.scatola((x, n), 8, 2.0, 2.0, g + 14.7, g + 14.95, SERENA); M.scatola((x, n), 8, 1.0, 1.0, g + 14.95, g + 15.4, SERENA); M.scan("matrona_a", x, n, g + 15.4, 3.6, 10, 1); BLOCCO.append(rettangolo((x, n), 8, 3.6, 3.6)); return M
@monumento
def annunziata():
    """Piazza della Santissima Annunziata: portico della basilica, Spedale degli Innocenti (Brunelleschi) e Loggia dei Servi, tutti percorribili"""
    M = Mo("annunziata", 360, 380, 49.3, (140, 50)); K = (LIBERO, IMPALCATI, BLOCCO, LUMI)
    loggiato(M, (400.9, 385.6), (370.4, 345.2), 9, 50.95, 49.32, 66.1, *K, porte=(4, 7)); loggiato(M, (318.7, 381.8), (355., 422.4), 9, 51.06, 49.35, 66.6, *K, porte=(2, 6), terra=LEGNOS, persiane=True); loggiato(M, (368.22, 421.93), (397.31, 396.97), 7, 49.45, 49.1, 63.9, *K, hs=6.55, DP=6.4, porte=(0, 3, 6), piano2=False, tondi=False, marg=1.95, fregio=True)
    palazzo(M, (319.6, 338.4), (331.0, 351.7), 49.2, 70.2, 4, [(1.6, 1.25, 2.4, False, 6.4), (7.6, 1.35, 2.9, True, 0), (11.9, 1.1, 1.0, False, 13.4), (14.6, 1.35, 2.7, True, 0)], MATTONE, 0, porta=2); palazzo(M, (331.0, 351.7), (310.9, 368.2), 49.2, 70.2, 7, [(1.6, 1.25, 2.4, False, 6.4), (7.6, 1.35, 2.9, True, 0), (11.9, 1.1, 1.0, False, 13.4), (14.6, 1.35, 2.7, True, 0)], MATTONE, 0, porta=3)
    cavallo(M, (349.0, 367.6), 49.25, -141, 3.3, 4.1, False)
    for x, n in ((374.0, 371.8), (347.0, 394.0)): fontana_mostri(M, x, n, 49.25)
    parete(M, (370.4, 345.2), (356.5, 326.7), 48.8, 66.1, [(4.5, 49.5, 2.2, 4.2, True, LEGNO), (12, 51.5, 1.3, 2.1, False, VETRATA), (18.5, 51.5, 1.3, 2.1, False, VETRATA)] + [(s, 60.9, 1.25, 2.1, True, VETRATA) for s in (4.5, 11.5, 18.5)], lesene=(.6, 22.5), fasce=(59.4,))
    return M
def fontana_mostri(M, x, n, g):
    """le fontane dei mostri marini di Pietro Tacca (1629)"""
    M.tornio(x, n, [(2.6, g - .2), (2.6, g + .12), (2.2, g + .12), (2.15, g + .5), (2.3, g + .58), (2.1, g + .6), (1.95, g + .25), (.1, g + .25)], 24, SERENA); M.tornio(x, n, [(.1, g + .42), (2.0, g + .42)], 24, STATUA, w=3); M.scatola((x, n), 45, 1.2, 1.2, g + .2, g + .85, MARMO); M.scan("mostri", x, n, g + .85, 2.3, 0, 1); BLOCCO.append(poligono(x, n, 2.5, 8))
def piazza_smn(M):
    """Piazza Santa Maria Novella: aiuole dalla mappa, obelischi al posto giusto, avelli, ingresso del museo, Grand Hotel Minerva, portico di San Paolo, panchine"""
    for r in json.load(open(f"{DATI}/osm/aree_vicine.json"))["elements"]:
        if r["id"] not in (24932387, 116721866, 116721871, 116721873, 116721874, 116721883, 116721885, 116721888): continue
        R = np.array([_metri(p["lon"], p["lat"]) for p in r["geometry"]])[:-1]; aiuola(M, R, ter); BLOCCO.append(Polygon(R).buffer(-.35).exterior.coords[:-1])
    for x, n in ((-526.6, 69.2), (-540.7, -8.5)): obelisco(M, x, n, g_(x, n), BLOCCO)
    # portale accanto alla facciata e muro degli avelli
    A, B, C, D = (-525.6, 103.85), (-520.6, 103.85), (-499.2, 103.9), (-506.1, 154.8); z = 46.1; L, t, nr, AN, W = telaio(A, B)
    M.muro2(W(0, .35), W(L, .35), z - .6, z + 7.2, MARMO, [("ogiva", L / 2, z, 2.7, 5.3, None, 1.0)], 1.0); anello(M, W, L / 2, z + 3.95, 1.36, 1.86, .37, MARMO, 13, alt=(INTON, VERDEC)); M.cornice([W(0, .35), W(L, .35)], z + 6.8, .4, .3, MARMO, False); M.piano([W(0, .45), W(L, .45), W(L, -.65), W(0, -.65)], z + 7.2, SERENA); [poli(M, W, nr, box(0, v, L, v + .14), .37, z, INTON, w=VERDEC) for v in (6.0, 6.5)]
    M.muro(W(L, -.65), W(L, .35), z, z + 7.2, MARMO); M.muro(W(L / 2 - 1.6, -.6), W(L / 2 + 1.6, -.6), z, z + 5.6, BUIO)
    avelli(M, B, C, z, BLOCCO); avelli(M, C, D, 45.95, BLOCCO); avelli(M, D, (-508.1, 169.9), 46.0, BLOCCO); M.scatola(C, 0, 1.5, 1.5, 45.6, 51.15, MARMO)
    # ingresso ai chiostri: corpo basso intonacato con tre archi
    a, b, c = (-561.4, 76.3), (-558.3, 87.6), (-558.0, 99.5); z = 46.1; M.w = CREMA
    for p, q, n in ((a, b, 2), (b, c, 3)):
        L, t, nr, AN, W = telaio(p, q); w = L / n; M.w = CREMA; M.muro(W(0, .15), W(L, .15), z - .6, z + 8.3, INTON, [("arco", w * (k + .5), z + .05, 2.5, 4.3, LEGNO if k == 1 else BUIO, .5, SERENA) for k in range(n)]); M.w = 0; [anello(M, W, w * (k + .5), z + 3.1, 1.24, 1.62, .19, SERENA) for k in range(n)]; M.cornice([W(0, .15), W(L, .15)], z + 5.6, .35, .22, SERENA, False)
    fronte(M, [("minerva", 0., 0., 33.26)], (-568.0, 43.7), (-561.4, 76.3), 45.75, [(0, 0), (0, 22.7), (33.26, 22.7), (33.26, 0)], o=.1, dietro=.3, cornici=[(0, 33.26, 22.05, 22.7, .35, SERENA, 0)])
    M.piano([(-566.9, 57.2), (-563.7, 72.6), (-562.0, 72.2), (-565.2, 56.8)], 45.75 + 4.35, PIOMBO)
    loggiato(M, (-531.7, -52.7), (-579.7, -13.9), 10, 46.05, 45.45, 61.6, LIBERO, IMPALCATI, BLOCCO, LUMI, hs=4.75, DP=5.6, porte=(4,), marg=1.15)
    # panchine: blocchi lunghi di pietra scura e teche di vetro sopra la vecchia pavimentazione
    for x, n, l, m in ((-541, 31, 9, 0), (-532, 34.5, 9, 0), (-543, 24.5, 9, 0), (-531, 27, 9, 1), (-537, 20, 9, 0), (-526, 38, 7, 1)):
        g = g_(x, n); M.scatola((x, n), 4, l, .85, g - .2, g + .46, SERENA if not m else VETRATA); M.scatola((x, n), 4, l + .04, .9, g + .46, g + .5, LEGNO if not m else SERENA); BLOCCO.append(rettangolo((x, n), 4, l, .9))
@monumento
def sanlorenzo():
    M = Mo("sanlorenzo", -190, 195, 47.6, (130, 40)); x, n = -221.2, 202.2          # Cappella dei Principi
    O = poligono(x, n, 17.2, 8, 12.0 + 22.5)
    for i in range(8): a, b = O[i], O[(i + 1) % 8]; l = lung(a, b); M.muro(a, b, 46.5, 83.2, PIETRA, [("arco", l / 2, 70.5, 4.2, 9.0, VETRATA, .9, SERENA)]); M.scatola(a, 0, 1.6, 1.6, 46.5, 83.4, SERENA)
    M.cornice(O, 66.5, 1.0, .8, SERENA); M.cornice(O, 82.8, 1.3, 1.2, MARMO); cupola(M, x, n, [(17.0, 84.0), (16.5, 88.5), (14.8, 94.2), (12.5, 98.5), (10.5, 101), (8.5, 103), (6.4, 104.6), (3.6, 105.8)], 8, 34.5, COPPI, True, SERENA, 1.3, .5); M.tornio(x, n, [(4.0, 105.4), (4.0, 106.8), (3.4, 107), (.3, 108.8)], 8, SERENA, 34.5, False)
    for x, n, r, z0, z1, zl in ((-191.4, 218.3, 7.8, 66.5, 72.6, 76.5), (-194.6, 174.8, 6.4, 64.5, 69.2, 73.0)):
        M.tornio(x, n, [(r, z0 - 6), (r, z0 + 1.6)], 24, INTON, w=6); M.tornio(x, n, [(r + .4, z0 + 1.4), (r + .4, z0 + 2.0), (r * .8, z0 + 2 + (z1 - z0 - 2) * .55), (r * .45, z1 - .5), (1.2, z1)], 24, COPPI); lanterna(M, x, n, z1 - .3, .95, zl - z1 + .8, MARMO)
    S = rettangolo((-196.0, 214.2), 12, 4.6, 4.6); [M.muro(S[i], S[(i + 1) % 4], 55, 93.5, INTON, [("arco", 2.3, 86.5, 1.7, 4.4, BUIO, .4, SERENA)], w=6) for i in range(4)]; M.cornice(S, 84.6, .6, .4, SERENA); M.cornice(S, 93.2, .8, .6, SERENA); M.tornio(-196.0, 214.2, [(3.0, 94), (2.3, 96.5), (1.2, 98.2), (.1, 99.4)], 8, PIOMBO, 22.5, False); M.croce(-196.0, 214.2, 99.2, 1.6)
    a, b = np.array([-126.2, 165.3]), np.array([-119.3, 196.9]); t = (b - a) / lung(a, b); nr = np.array([t[1], -t[0]]); W = lambda s, d=0: a + t * s + nr * d
    M.w = 0; fronte(M, [("slorenzo_sx", 0., 0., 15.8), ("slorenzo_dx", 15.8, 15.8, 31.6)], (-126.4, 165.7), (-119.5, 196.5), 49.28, [(0, 0), (0, 11.5), (1.95, 11.9), (1.95, 15.75), (8.95, 17.6), (8.95, 23.65), (15.3, 26.2), (21.3, 23.65), (21.3, 17.8), (28.2, 15.85), (28.2, 11.9), (31.56, 10.85), (31.56, 0)], o=.5, dietro=1.0, gronda=.35)
    for k in range(6): r = [W(1, 4.2 - k * .45), W(31, 4.2 - k * .45), W(31, 0), W(1, 0)]; M.prisma(r if Polygon(r).exterior.is_ccw else r[::-1], 47, 48.15 + .17 * (k + 1), LASTRE, LASTRE)
    IMPALCATI.append((np.array([W(1, 2.4), W(31, 2.4), W(31, 0), W(1, 0)]), 49.15))
    # monumento a Giovanni delle Bande Nere, all'angolo della piazza: figura seduta su un alto basamento
    p = np.array([-88.8, 203.4]); g = g_(*p); an = 245
    for k in range(2): M.scatola(p, an, 4.4 - k * .6, 3.8 - k * .6, g - .5, g + .2 * (k + 1), PIETRA)
    M.scatola(p, an, 2.5, 2.1, g + .4, g + .8, MARMO); M.scatola(p, an, 2.1, 1.7, g + .8, g + 2.9, MARMO); M.scatola(p, an, 2.6, 2.2, g + 2.9, g + 3.2, MARMO); M.scan("lorenzo", *p, g + 3.2, 2.5, an, 0); BLOCCO.append(rettangolo(p, an, 4.4, 3.8)); return M
@monumento
def santospirito():
    M = Mo("santospirito", -615, -655, 47.8, (140, 30)); x, n = -599.1, -637.1; M.tornio(x, n, [(9.0, 72), (9.0, 78.4)], 24, INTON, w=5); [M.sfera(x + 9 * math.cos(R_(k * 30)), n + 9 * math.sin(R_(k * 30)), 77, .55, VETRATA, 8) for k in range(12)]
    M.tornio(x, n, [(9.5, 78.2), (9.5, 78.9), (8.4, 81.2), (6.5, 84.0), (4.3, 86.2), (1.7, 87.4)], 24, COPPI); lanterna(M, x, n, 87.0, 1.3, 6.8, MARMO, tetto=COPPI)
    S = rettangolo((-644.2, -638.2), 26, 6.0, 6.0); [M.muro(S[i], S[(i + 1) % 4], 50, 98, INTON, [("arco", 3.0, zz, 2.0, 5.0, BUIO, .5, SERENA) for zz in (80, 90)], w=6) for i in range(4)]
    for zz in (77.5, 87.6, 97.5): M.cornice(S, zz, .8, .6, SERENA)
    S2 = rettangolo((-644.2, -638.2), 26, 4.4, 4.4); [M.muro(S2[i], S2[(i + 1) % 4], 98, 105, INTON, [("arco", 2.2, 99.5, 1.5, 3.8, BUIO, .4, SERENA)], w=6) for i in range(4)]; M.cornice(S2, 104.6, .7, .5, SERENA); M.tornio(-644.2, -638.2, [(2.6, 105.2), (1.6, 108), (.9, 110.5), (.1, 113.6)], 8, PIOMBO, 22.5, False); M.croce(-644.2, -638.2, 113.4, 1.8)
    a, b = np.array([-641.0, -691.6]), np.array([-612.9, -705.9]); L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); W = lambda s, d=0: a + t * s + nr * d; z = 47.9; c = L / 2; pr = [(L, 63), (L - 1, 65.5), (L - 4.5, 66.8), (L - 7.6, 70), (L - 8.6, 75.4), (L - 10.5, 77.6), (c + 2.5, 79.6), (c, 80.3), (c - 2.5, 79.6), (10.5, 77.6), (8.6, 75.4), (7.6, 70), (4.5, 66.8), (1, 65.5), (0, 63)]
    M.w = 6; M.muro(W(0, .3), W(L, .3), z - 1, 63, INTON, [("tondo", c, 68.2, 4.6, 0, VETRATA, .6, SERENA), ("rett", c, z + .8, 3.2, 6.4, LEGNO, .4, SERENA), ("rett", 5.4, z + .8, 2.2, 4.6, LEGNO, .4, SERENA), ("rett", L - 5.4, z + .8, 2.2, 4.6, LEGNO, .4, SERENA)], top=pr); M.muro(W(L, -.7), W(0, -.7), z - 1, 63, INTON, top=[(L - s, y) for s, y in reversed(pr)]); M.w = 0
    for (s0, z0), (s1, z1) in zip(pr[:-1], pr[1:]): M.quad([*W(s1, .55), z1 + .15], [*W(s0, .55), z0 + .15], [*W(s0, -.8), z0 + .15], [*W(s1, -.8), z1 + .15], SERENA); M.quad([*W(s1, .55), z1 - .25], [*W(s0, .55), z0 - .25], [*W(s0, .55), z0 + .15], [*W(s1, .55), z1 + .15], SERENA)
    p = (-632.0, -738.0); g = g_(*p); M.tornio(*p, [(3.4, g - .2), (3.4, g + .2), (2.9, g + .2), (2.9, g + .8), (2.6, g + .8), (2.5, g + .5), (.4, g + .5), (.35, g + 1.6), (1.2, g + 1.9), (1.2, g + 2.05), (.2, g + 2), (.2, g + 2.8), (.02, g + 3)], 8, SERENA, 22.5, False); BLOCCO.append(poligono(*p, 3, 8, 22.5)); return M
@monumento
def sanminiato():
    a, b = np.array([757.5, -1476.8]), np.array([743.9, -1493.4]); z = 134.5; L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); M = Mo("sanminiato", 770, -1500, z, (210, 26)); W = lambda s, d=0: a + t * s + nr * d; c = L / 2; M.pan = (.95, 1.9); z1, z2 = z + 7.8, z + 17.6
    A, B = W(0, .3), W(L, .3); P = [(L, z + 9.8), (16.0, z + 12.1), (15.3, z + 14.4), (15.3, z + 15.4), (10.8, z + 16.8), (6.3, z + 15.4), (6.2, z + 14.4), (5.9, z + 12.0), (0, z + 9.8)]
    G_, P = alza(z, 1.25, [("rett", 10.7, z + .1, 2.2, 4.5, MARMO, .4, MARMO), ("rett", 10.75, z + 10.1, .85, 1.3, MARMO, .3, MARMO)], P); M.muro(A, B, z - 1, z + 8, MARMO, G_, top=P); M.muro(W(L, -.6), W(0, -.6), z, z + 8, PIETRA, top=[(L - q_, y) for q_, y in P[::-1]])
    for s_ in (.3, 4.3, 8.55, 12.9, 17.2, L - .3): M.colonna(*W(s_, .5), z, z + 7.1, .27, MARMO, 12)
    for s0, s1, z0, z1, sp in ((-.1, L + .1, 8.75, 9.25, .4), (6.1, 15.4, 14.35, 14.75, .35), (5.9, 6.5, 9.6, 14.3, .2), (9.2, 9.6, 9.6, 14.3, .15), (11.9, 12.35, 9.6, 14.3, .15), (15.0, 15.6, 9.6, 14.3, .2)): lastra(M, A, B, s0, s1, z + z0 * 1.25, z + z1 * 1.25, sp)
    for (s0, z0_), (s1, z1_) in zip(P[:-1], P[1:]):
        if abs(s0 - s1) > .8: M.quad([*W(s1, .75), z1_ + .05], [*W(s0, .75), z0_ + .05], [*W(s0, -.7), z0_ + .05], [*W(s1, -.7), z1_ + .05], MARMO); M.quad([*W(s1, .3), z1_ - .3], [*W(s0, .3), z0_ - .3], [*W(s0, .75), z0_ - .1], [*W(s1, .75), z1_ - .1], MARMO); M.quad([*W(s1, .75), z1_ - .1], [*W(s0, .75), z0_ - .1], [*W(s0, .75), z0_ + .05], [*W(s1, .75), z1_ + .05], MARMO)
        else: M.muro(W(s0, -.6) if s0 < c else W(s0, .3), W(s0, .3) if s0 < c else W(s0, -.6), min(z0_, z1_), max(z0_, z1_), MARMO)
    M.scatola(W(c, 0), 0, .7, .7, z + 20.8, z + 22.0, MARMO); M.sfera(*W(c, 0), z + 22.3, .35, SERENA)
    S = rettangolo((793.6, -1500.0), 39, 8.0, 8.0); M.luce = (170, 45); [M.muro(S[i], S[(i + 1) % 4], z - 1, 167.4, PIETRA, [("arco", s, 156.5, 1.7, 5.5, BUIO, .8, SERENA) for s in (2.5, 5.5)] + [("arco", 4, 146, 1.4, 3, BUIO, .6)]) for i in range(4)]; M.cornice(S, 154, .6, .4, SERENA); M.cornice(S, 166.6, .8, .5, SERENA); M.piano(S, 166.8, LASTRE); BLOCCO.append(S); return M
@monumento
def mercatonuovo():
    """Loggia del Mercato Nuovo (1551), aperta sui quattro lati: piloni d'angolo in pietraforte con le nicchie, colonne composite, volte a crociera; davanti la fontana del Porcellino"""
    U = np.array([(-149.2, -366.3), (-126.0, -367.2), (-124.6, -335.8), (-147.8, -334.9)]); zg = 48.62; M = Mo("mercatonuovo", -137, -351, zg, (150, 14)); scala_piani(M, offset(U, 1.45), zg, 4, .36); zp = zg + .64; IMPALCATI.append((offset(U, 0.4), zp)); LIBERO.append(offset(U, 1.6)); M.piano(U, zp + .01, LASTRE)
    zi, zt = zp + 6.5, 63.2; q = 2.9; G = lambda u, v: U[0] + (U[1] - U[0]) * u + (U[3] - U[0]) * v; V = CREMA; mi = 1.05
    for i in range(4):
        a, b = U[i], U[(i + 1) % 4]; L, t, nr, AN, W = telaio(a, b); k = 3 if i % 2 == 0 else 4; pas = (L - 2 * q + .9) / k; R = pas / 2 - (.62 if k == 3 else .40); cs = [q - .45 + pas * (j + .5) for j in range(k)]; M.w = 104 if k == 3 else V
        f = [("arco", s, zi, 2 * R, R, None, .9) for s in cs]; M.muro2(W(.2), W(L - .2), zi, zt, INTON, f, .9); M.w = 0
        for s in cs:
            anello(M, W, s, zi, R - .02, R + .46, .10, SERENA, 18); anello(M, W, s, zi, R + .34, R + .48, .17, SERENA, 18); anello(M, lambda x, d: W(L - x, -.9 - d), L - s, zi, R - .02, R + .40, .05, SERENA, 18); M.scatola(W(s, .14), AN, .42, .36, zi + R - .05, zi + R + .85, SERENA); M.scatola(W(s, -.45), AN, 2 * R, .035, zi + .35, zi + .385, PIOMBO)
        for j in range(1, k):
            s = q - .45 + pas * j; c = W(s, -.45); M.scatola(W(s, .12), AN, .36, .3, zi + 3.3, zt - .85, SERENA)
            if k == 3: M.w = 104; M.scatola(c, AN, 1.24, .95, zp, zi, INTON); M.w = 0; M.scatola(c, AN, 1.55, 1.25, zp, zp + .55, SERENA); M.scatola(c, AN, 1.4, 1.12, zp + .55, zp + .75, SERENA); M.scatola(c, AN, 1.5, 1.2, zi - .45, zi - .1, SERENA); M.scatola(c, AN, 1.6, 1.3, zi - .1, zi + .02, SERENA); BLOCCO.append(rettangolo(c, AN, 1.5, 1.2))
            else: colonna_c(M, c, AN, zp, zi)
        M.fascia([W(0), W(L)], zt - .95, .28, .22, SERENA, False); M.cornice([W(0), W(L)], zt - .5, .5, .5, SERENA, False)
    for i in range(4):          # piloni d'angolo con le edicole
        a, b, d = U[i], U[(i + 1) % 4], U[i - 1]; e1 = (b - a) / lung(a, b); e2 = (d - a) / lung(a, d); c = a + (e1 + e2) * (q / 2 - .12); an = math.degrees(math.atan2(e1[1], e1[0])); M.w = 104; M.scatola(c, an, q, q, zp - .7, zt - .05, INTON); M.w = 0; M.scatola(c, an, q + .5, q + .5, zp - .7, zp + .35, SERENA); M.scatola(c, an, q + .3, q + .3, zp + .35, zp + .6, SERENA); M.scatola(c, an, q + .3, q + .3, zt - .95, zt - .6, SERENA); BLOCCO.append(rettangolo(c, an, q + .4, q + .4))
        for n_, r in ((-e2, e1), (-e1, -e2)):
            m = c + n_ * (q / 2 + .16); AN = math.degrees(math.atan2(r[1], r[0])); w_ = lambda s, d=0.: m + r * (s) + n_ * d; M.w = 104; M.muro(m - r * .95, m + r * .95, zp + 1.5, zp + 5.3, INTON, [("arco", .95, zp + 2.1, 1.12, 2.75, INTON, .5)]); M.w = 0; finestra(M, w_, AN, 0, zp + 2.0, 1.3, 2.95)
            for s in (-1, 1): M.scatola(m + r * s * .45 + n_ * .12, AN, .22, .35, zp + 1.15, zp + 1.7, SERENA)
            if i != 3 and n_ @ np.array([1., -1.]) > 0: M.scan("profeta", *(m - n_ * .05), zp + 2.12, 2.15, math.degrees(math.atan2(n_[1], n_[0])), 0, True, ripiego="dante")
    us = [(q - .45 + (23.2 - 2 * q + .9) / 3 * j) / 23.2 for j in range(4)]; vs = [(q - .45 + (31.4 - 2 * q + .9) / 4 * j) / 31.4 for j in range(5)]; us[0], us[3], vs[0], vs[4] = .035, .965, .026, .974
    for x in range(3):
        for y in range(4):
            crociera(M, (G(us[x], vs[y]), G(us[x + 1], vs[y]), G(us[x + 1], vs[y + 1]), G(us[x], vs[y + 1])), zi + .02, zi + 3.05, INTON, n=8); c = G((us[x] + us[x + 1]) / 2, (vs[y] + vs[y + 1]) / 2); M.scatola(c, 0, .5, .16, zi + .4, zi + .52, OROLOGIO, w=1)
            if x and y: colonna_c(M, G(us[x], vs[y]), -2, zp, zi)
    E = offset(U, 1.35); ze, zc = zt - .02, 67.0; m0, m1 = (E[0] + E[1]) / 2, (E[2] + E[3]) / 2; d = (m1 - m0) / lung(m0, m1); r0, r1 = m0 + d * 12.6, m1 - d * 12.6; pt = lambda p, z: [*p, z]
    for P in ([pt(E[0], ze), pt(E[1], ze), pt(r0, zc)], [pt(E[1], ze), pt(E[2], ze), pt(r1, zc), pt(r0, zc)], [pt(E[2], ze), pt(E[3], ze), pt(r1, zc)], [pt(E[3], ze), pt(E[0], ze), pt(r0, zc), pt(r1, zc)]):
        P = np.array(P); e = P[1] - P[0]; e /= np.linalg.norm(e); N = np.cross(P[1] - P[0], P[2] - P[0]); N /= np.linalg.norm(N); g = np.cross(N, e); M.tri(P, [[(p - P[0]) @ e, (p - P[0]) @ g] for p in P], COPPI, [0, 1, 2] if len(P) == 3 else [0, 1, 2, 0, 2, 3], N, w=77)
    M.piano(E, ze - .16, LEGNO, True); M.fascia(E, ze - .16, .16, .02, LEGNO); M.mensole(U, ze - .42, .24, 1.2, .55, LEGNO)
    p = np.array([-137.75, -368.55]); g = 48.5; M.tornio(*p, [(1.75, g - .2), (1.75, g + .14), (1.2, g + .14), (1.12, g + .3), (1.05, g + .86), (1.18, g + .98), (1.16, g + 1.05), (.1, g + 1.05)], 8, SERENA, 22.5, False); M.scan("porcellino", *p, g + 1.0, 1.32, 212, 1); BLOCCO.append(poligono(*p, 1.3, 8, 22.5)); return M
def colonna_c(M, c, an, z0, z1, r=.40):
    """colonna composita di pietra serena"""
    M.scatola(c, an, r * 2.7, r * 2.7, z0, z0 + .18, SERENA); M.tornio(*c, [(r * 1.28, z0 + .18), (r * 1.32, z0 + .30), (r * 1.10, z0 + .40), (r * 1.18, z0 + .50), (r, z0 + .60), (r * 1.0, z0 + 2.2), (r * .84, z1 - 1.0), (r * .95, z1 - .95), (r * .82, z1 - .90), (r * .92, z1 - .55), (r * 1.30, z1 - .16)], 16, SERENA)
    for k in range(8): a_ = R_(an + 45 * k); d = np.array([math.cos(a_), math.sin(a_)]); M.sfera(*(np.asarray(c) + d * r * (1.32 if k % 2 else 1.05)), z1 - (.22 if k % 2 else .55), .12, SERENA, 6)
    M.scatola(c, an, r * 2.9, r * 2.9, z1 - .14, z1 + .02, SERENA); BLOCCO.append(poligono(*c, .5, 8, 22.5))
@monumento
def orsanmichele():
    U = np.array([(-93.3, -284.3), (-58.8, -284.7), (-58.7, -260.9), (-93.1, -260.4)]); z = 50.1; M = Mo("orsanmichele", -76, -272.5, z, (160, 28)); M.w = 0
    for i in range(4):
        a, b = U[i], U[(i + 1) % 4]; L = lung(a, b); k = 3 if L > 30 else 2; t = (b - a) / L; nr = np.array([t[1], -t[0]]); q = L / k; F = [("arco", q * (j + .5), z + 1.0, q * .60, 10.4, VETRATA, 1.2, SERENA) for j in range(k)]
        for zz in (z + 16.4, z + 28.0): F += [("arco", q * (j + .5), zz, 3.6, 7.4, VETRATA, .8, SERENA) for j in range(k)]
        M.muro(a, b, z - 1, 89.2, CONCI, F); M.fascia([a, b], z - .2, 1.0, .35, SERENA, False)
        for zz in (z + 13.6, z + 15.6, z + 26.4): M.cornice([a, b], zz, .6, .45, SERENA, False)
        for f in F:
            c = a + t * f[1] - nr * .3; W = f[3]; n_ = 2 if W > 5 else 1
            for e in ([0] if n_ == 1 else [-W / 6, W / 6]): M.colonna(*(c + t * e), f[2], f[2] + f[4] - W * .5, .13, MARMO, 8)
            nl = n_ + 1; zt = f[2] + f[4] - W * .5; M.muro(c - t * W / 2, c + t * W / 2, zt - .2, zt + W * .28, SERENA, [("arco", W * (j + .5) / nl, zt - .19, W / nl * .78, W * .2, VETRATA, .1) for j in range(nl)], det=True)
        for j in range(k + 1):                       # tabernacoli con le statue delle Arti
            s = min(max(q * j, 1.5), L - 1.5); c = a + t * s + nr * .12; M.muro(c - t * 1.05, c + t * 1.05, z + .9, z + 7.2, MARMO, [("ogiva", 1.05, z + 1.9, 1.3, 4.2, SERENA, .55)], top=[(2.1, z + 7.2), (1.05, z + 9.4), (0, z + 7.2)]); M.scan(("profeta", "togato", "profeta", "dante_l", "profeta")[(i * 3 + j) % 5], *(c - nr * .12), z + 1.95, 2.45, math.degrees(math.atan2(nr[1], nr[0])), 1 if (i + j) % 3 == 0 else 0, sx=-1 if j % 2 else 1); M.scatola(c + nr * .1, math.degrees(math.atan2(t[1], t[0])), 2.2, .5, z + .7, z + 1.1, MARMO)
    M.mensole(U, 87.0, 1.6, 1.1, 1.5, SERENA, larg=.4); M.prisma(offset(U, 1.15), 88.6, 90.0, CONCI, LASTRE, CONCI); c = U.mean(0); r0, r1 = c + [-6.5, .1], c + [6.5, -.1]; A = offset(U, .3)
    M.quad([*A[0], 90], [*A[1], 90], [*r1, 93.2], [*r0, 93.2], COPPI); M.quad([*A[2], 90], [*A[3], 90], [*r0, 93.2], [*r1, 93.2], COPPI); M.tri([[*A[1], 90], [*A[2], 90], [*r1, 93.2]], [[0, 0], [24, 0], [12, 12]], COPPI, [0, 1, 2]); M.tri([[*A[3], 90], [*A[0], 90], [*r0, 93.2]], [[0, 0], [24, 0], [12, 12]], COPPI, [0, 1, 2]); BLOCCO.append(U); return M
@monumento
def bargello():
    M = Mo("bargello", 145, -283, 50, (150, 70)); S = rettangolo((160.0, -284.7), -17, 6.0, 6.0); M.w = 0
    for i in range(4): M.muro(S[i], S[(i + 1) % 4], 60, 103.0, CONCI, [("arco", 3, 94.5, 2.3, 5.8, BUIO, .7), ("rett", 3, 85, .5, 1.6, BUIO, .4), ("rett", 3, 74, .5, 1.6, BUIO, .4)])
    B = offset(S, .8); M.mensole(S, 101.6, 1.4, .8, 1.1, CONCI, det=False, larg=.4); M.prisma(B, 103, 104.2, CONCI, LASTRE, CONCI); M.merli(B, 104.2, 1.7, 1.1, .4, .85, CONCI)
    # il palazzo: pietraforte, due marcapiani, bifore, coronamento ad archetti con i merli; alto 27,5 m su via del Proconsolo e 24 dietro (LiDAR)
    z = 48.3; M.w = 104
    def bifora(W, AN, s, zb, w, h, prof=.55):
        c = W(s, -prof + .16); zi = zb + h - w / 2; M.colonna(*c, zb, zi - .1, .11, MARMO, 8); t_ = W(1) - W(0); M.muro(c - t_ * w / 2, c + t_ * w / 2, zi - .15, zi + w * .46, SERENA, [("arco", w * q_, zi - .14, w * .40, w * .22, None, .1) for q_ in (.25, .75)], det=True); anello(M, W, s, zi, w / 2, w / 2 + .42, .06, INTON, 14); M.scatola(W(s, .08), AN, w + .7, .28, zb - .28, zb, SERENA)
    def lato(a, b, zt, sporto, f1, f2, basse=(), porta=None):
        L, t, nr, AN, W = telaio(a, b); fo = [("arco", s, z + 9.9, 2.3, 4.5, VETRATA, .55) for s in f1] + [("arco", s, z + 18.3, 1.9, 3.5, VETRATA, .55) for s in f2 if zt > 73] + [("rett", s, z + 17.6, 1.2, 2.0, VETRATA, .4) for s in f2 if zt <= 73] + [("rett", s, z + 4.6, 1.0, 1.3, BUIO, .5) for s in basse]
        if porta: fo.append(("arco", porta, z + .05, 2.7, 4.9, LEGNO, .7)); anello(M, W, porta, z + .05 + 4.9 - 1.35, 1.35, 2.1, .08, SERENA, 16); M.scatola(W(porta, .1), AN, 4.4, .3, z + 5.9, z + 6.2, SERENA)
        M.muro(a, b, z - 1.2, zt, INTON, [f for f in fo if f[1] - f[3] / 2 > .6 and f[1] + f[3] / 2 < L - .6]); [bifora(W, AN, s, z + 9.9, 2.3, 4.5) for s in f1]; [bifora(W, AN, s, z + 18.3, 1.9, 3.5) for s in f2 if zt > 73]
        [M.scatola(W(s, .08), AN, 1.8, .26, z + 17.3, z + 17.6, SERENA) or M.scatola(W(s, .08), AN, 1.7, .22, z + 19.6, z + 19.85, SERENA) for s in f2 if zt <= 73]
        for zz in (z + 9.3, z + 17.0): M.cornice([W(0), W(L)], zz, .32, .26, SERENA, False)
        M.scatola(W(L / 2, .1), AN, L, .3, z - 1.2, z + .7, INTON); o = .75 if sporto else .12
        if sporto: M.mensole([W(0), W(L)], zt - 2.1, 1.5, .75, 1.25, SERENA, False, det=False, larg=.34)
        A, B = W(-(o if sporto else 0), o), W(L + (o if sporto else 0), o); zp = zt - .6 if sporto else zt - .1
        M.muro(A, B, zp, zt + 1.2, INTON); M.muro(B - nr * .5, A - nr * .5, zt - .8, zt + 1.2, INTON); M.quad([*A, zt + 1.2], [*B, zt + 1.2], [*(B - nr * .5), zt + 1.2], [*(A - nr * .5), zt + 1.2], SERENA); M.quad([*B, zp], [*A, zp], [*(A - nr * (o + .1)), zp], [*(B - nr * (o + .1)), zp], INTON); M.merli([A, B], zt + 1.2, 1.45, 1.15, .5, .95, INTON, False)
    ov, sv = (155.9, -287.3), (150.5, -319.5)
    lato((156.2, -280.7), ov, 76.2, True, (3.6,), (3.6,)); lato(ov, sv, 76.2, True, (3.6, 9.2, 15.0, 20.8, 26.6, 30.6)[:5], (3.6, 9.2, 15.0, 20.8, 26.6), (3.6, 9.2, 26.6), 17.9)
    lato(sv, (169.6, -322.1), 76.2, True, (4.4, 9.8, 15.2), (4.4, 9.8, 15.2), (4.4, 15.2)); lato((169.6, -322.1), (218.3, -322.0), 72.4, False, np.arange(4.5, 46, 6.6), np.arange(4.5, 46, 6.6), np.arange(4.5, 46, 6.6))
    lato((218.3, -322.0), (219.2, -285.9), 72.4, False, np.arange(4.2, 34, 6.9), np.arange(4.2, 34, 6.9), (4.2, 18.0, 31.8)); lato((219.2, -285.9), (177.4, -282.2), 72.4, False, np.arange(4.4, 40, 6.6), np.arange(4.4, 40, 6.6), np.arange(4.4, 40, 6.6), 21.0 - .1); lato((177.4, -282.2), (163.9, -281.0), 76.2, True, (3.4, 9.6), (3.4, 9.6), (3.4,)); M.w = 0
    # campanile della Badia Fiorentina, esagonale a cuspide
    x, n = 123.1, -281.0; M.tornio(x, n, [(3.15, 58), (3.15, 98.0)], 6, CONCI, 0, False); R = poligono(x, n, 2.8, 6, 0)
    for i in range(6): a, b = R[i], R[(i + 1) % 6]; l = lung(a, b); [M.muro(a, b, zz, zz + 5.6, SERENA, [("arco", l / 2, zz + .5, 1.5, 4.4, BUIO, .3, MARMO)]) for zz in (84.5, 91.8)]; M.muro(a, b, 98, 98.05, CONCI, top=[(l, 98), (l / 2, 101.4), (0, 98)])
    for zz in (83.6, 90.6, 97.6): M.cornice(R, zz, .6, .5, SERENA)
    M.tornio(x, n, [(3.0, 98.0), (.1, 114.6)], 6, MATTONE, 0, False); M.sfera(x, n, 114.8, .3, ORO); M.croce(x, n, 114.9, 1.5); return M
@monumento
def pitti():
    U = np.array(IMP["Pitti"][0]); a, b = U[9], U[7]; z = 56.5; L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); M = Mo("pitti", -468, -890, z, (150, 34)); M.bug = 1; W = lambda s, d=0: a + t * s + nr * d; o = .5; n = 23; q = L / n; c0, c1 = 5, 18; zz = [57.0, 70.4, 82.8, 96.0]
    zb = 56.75; F3 = lambda s, d=0.: W(s, d)          # il bugnato e' quello vero, a moduli di due campate; portone al centro
    for j in range(0, n, 2):
        s0, s1 = q * j, q * min(j + 2, n); M.ext = (0, 0, NB + FV["pitti"]["i"], 0); al = 39.25 if j >= c0 and j + 2 <= c1 else 27.0; G = box(s0, 0, s1, 27.0)
        for g0, g1 in ((max(s0, q * c0), min(s1, q * c1)),): G = G.union(box(g0, 26.9, g1, 39.25)) if g1 > g0 else G
        if s0 < q * 11.5 < s1: a_ = np.linspace(0, math.pi, 15); G = G.difference(Polygon([(q * 11.5 + 2.05, -1), (q * 11.5 + 2.05, 6.4)] + [(q * 11.5 + 2.05 * math.cos(g), 6.4 + 2.05 * math.sin(g)) for g in a_] + [(q * 11.5 - 2.05, -1)]))
        poli(M, W, nr, G, o, zb, BOTTEGA, s0)
    M.muro(W(0, o), W(L, o), 52.5, zb, CONCI); cx = q * 11.5; M.muro(W(cx - 2.05, o - 1.4), W(cx + 2.05, o - 1.4), zb - 1, zb + 9, LEGNO); [M.muro(*((W(cx - 2.05, o), W(cx - 2.05, o - 1.4)) if e < 0 else (W(cx + 2.05, o - 1.4), W(cx + 2.05, o)))[::-1 if False else 1], zb - 1, zb + 8.5, CONCI) for e in (-1, 1)]; anello(M, W, cx, zb + 6.4, 2.04, 2.4, o + .02, CONCI)
    for k, (s0, s1) in enumerate(((0, n), (c0, c1))): M.cornice([W(q * s0, o), W(q * s1, o)], zz[k + 1] - .5, .8, .9, SERENA, False); balaustra(M, [W(q * s0, o + .7), W(q * s1, o + .7)], zz[k + 1] + .35, 1.1, SERENA, passo=.5, piedi=q)
    M.cornice([W(q * c0, o), W(q * c1, o)], zz[3] - .6, 1.0, 1.1, SERENA, False); [M.cornice([W(q * s0, o), W(q * s1, o)], zz[2] - .4, .9, .9, SERENA, False) for s0, s1 in ((0, c0), (c1, n))]
    for s in (c0, c1): p, r = W(q * s, o), W(q * s, -9); M.muro(*((r, p) if s == c0 else (p, r)), zz[2], zz[3], CONCI)
    M.muro(W(0, -6), W(0, o), 53, zz[2], CONCI); M.muro(W(L, o), W(L, -6), 53, zz[2], CONCI); M.piano([W(0, o), W(0, -2), W(L, -2), W(L, o)], zz[2], LASTRE); M.piano([W(q * c0, o), W(q * c0, -2), W(q * c1, -2), W(q * c1, o)], zz[3] + .3, LASTRE); return M
@monumento
def torresanniccolo():
    c = np.array([735.4, -943.0]); an = -3.4; z = 48.8; M = Mo("torresanniccolo", *c, z, (200, 50)); S = rettangolo(c, an, 12.4, 15.4); l = 12.4
    Fn = [("arco", l / 2, z + .1, 4.8, 9.2, None, 1.6), ("arco", l / 2, z + 14, 5.4, 8.6, BUIO, 2.4), ("arco", l / 2, z + 26.5, 5.4, 8.6, BUIO, 2.4)]; Fs = [("arco", l / 2, z + .1, 4.8, 9.2, None, 1.6)] + [("rett", s, zz, .7, 1.7, BUIO, .5) for s in (3.4, 9) for zz in (z + 16, z + 28)]
    M.muro(S[0], S[1], z - 1, 91.4, PIETRA, Fs); M.muro(S[1], S[2], z - 1, 91.4, PIETRA, [("rett", 7.7, zz, .7, 1.7, BUIO, .5) for zz in (z + 14, z + 27)]); M.muro(S[2], S[3], z - 1, 91.4, PIETRA, Fn); M.muro(S[3], S[0], z - 1, 91.4, PIETRA, [("rett", 7.7, zz, .7, 1.7, BUIO, .5) for zz in (z + 14, z + 27)])
    u = np.array([math.cos(R_(an)), math.sin(R_(an))]); v = np.array([-u[1], u[0]]); [M.muro(p, q, z - 1, z + 6.9, PIETRA) for p, q in ((c - u * 2.4 + v * 7.6, c - u * 2.4 - v * 7.6), (c + u * 2.4 - v * 7.6, c + u * 2.4 + v * 7.6))]
    T = np.linspace(0, math.pi, 11); [M.quad([*(c + u * 2.4 * math.cos(T[i]) - v * 7.6), z + 6.8 + 2.4 * math.sin(T[i])], [*(c + u * 2.4 * math.cos(T[i]) + v * 7.6), z + 6.8 + 2.4 * math.sin(T[i])], [*(c + u * 2.4 * math.cos(T[i + 1]) + v * 7.6), z + 6.8 + 2.4 * math.sin(T[i + 1])], [*(c + u * 2.4 * math.cos(T[i + 1]) - v * 7.6), z + 6.8 + 2.4 * math.sin(T[i + 1])], PIETRA) for i in range(10)]
    M.fascia(S, z + 12.4, .5, .3, SERENA); M.fascia(S, z + 25, .5, .3, SERENA); B = offset(S, .7); M.mensole(S, 90.2, 1.2, .7, 1.2, PIETRA, det=False); M.prisma(B, 91.4, 92.2, PIETRA, LASTRE, PIETRA); M.merli(B, 92.2, 1.7, 1.5, .5, 1.2, PIETRA)
    BLOCCO.append(S); LIBERO.append((c, "varco", [c - u * 2.2 - v * 9, c + u * 2.2 - v * 9, c + u * 2.2 + v * 9, c - u * 2.2 + v * 9])); return M
@monumento
def sinagoga():
    x, n, z = 832.0, -26.7, 48.8; M = Mo("sinagoga", x, n, z, (150, 50)); M.pan = (8, 1.1); M.tornio(x, n, [(9.4, 70), (9.4, 84.6)], 16, CONCI); [M.sfera(x + 9.4 * math.cos(R_(k * 22.5)), n + 9.4 * math.sin(R_(k * 22.5)), 81.6, .9, VETRATA, 8) for k in range(16)]; M.tornio(x, n, [(9.9, 84.4), (9.9, 85.2)], 16, SERENA)
    M.tornio(x, n, [(9.4, 85.2), (9.6, 87), (8.9, 89.6), (7.2, 92.2), (5.0, 94.3), (2.6, 95.9), (1.2, 96.6)], 24, T5.RAME); lanterna(M, x, n, 96.2, .9, 5.4, MARMO, tetto=T5.RAME)
    for x_, n_ in ((806.5, -19.5), (815.0, -5.8)): M.tornio(x_, n_, [(2.6, 60), (2.6, 74.5), (2.9, 74.5), (2.9, 75.2), (2.6, 76.6), (1.6, 78.6), (.3, 79.6), (.05, 81)], 12, CONCI, mats=[CONCI, SERENA, SERENA, T5.RAME, T5.RAME, T5.RAME, ORO])
    return M
@monumento
def pazzi():
    x, n = 564.9, -561.0; M = Mo("pazzi", x, n, 46.8, (90, 25)); M.tornio(x, n, [(5.9, 60), (5.9, 66.4)], 20, INTON, w=6); M.tornio(x, n, [(6.3, 66.2), (6.3, 66.7), (1.3, 70.4)], 20, COPPI); lanterna(M, x, n, 70.0, .9, 4.0, MARMO); return M
# =============================================================================================== PIAZZALE
OCRA, ROSSO, CREMA, VERDEC, CELESTE, LEGNOS, MROSSO, SIENA = 96, 97, 98, 99, 100, 101, 102, 103
@monumento
def repubblica():
    """Arcone (1895) e portici di Piazza della Repubblica: fronte dalle foto vere, loggiato percorribile da Via Porta Rossa a Via del Campidoglio"""
    FV = json.load(open(f"{CACHE}/palazzi.json")); NB = len(json.load(open(f"{CACHE}/botteghe.json"))); z = 48.66; M = Mo("repubblica", -200, -220, z, (70, 24)); M.w = OCRA
    O = np.array([-198.2, -245.9]); t = np.array([-.01064, .99994]); nr = np.array([t[1], -t[0]]); W = lambda s, d=0.: O + t * s - nr * d; c = 57.6; H8 = 12.5; F = BOTTEGA; AN = math.degrees(math.atan2(t[1], t[0]))
    def strato(k): M.ext = (0, 0, NB + FV[k]["i"], 0)
    def foto(k, s0, sa, sb, d, z0, z1, fori=(), sp=.5):          # parete con la foto: s0 = dove comincia il riquadro della foto
        strato(k); M.muro(W(sa, d), W(sb, d), z + z0, z + z1, F, [(f[0], f[1] - sa, z + f[2], f[3], f[4], None, f[5] if len(f) > 5 else sp, INTON) for f in fori], u0=sa - s0)
    def corpo(k, s0, sa, sb, d0, d1, z0, z1, u=None):          # blocco sporgente: davanti la foto, intorno l'intonaco
        foto(k, s0, sa, sb, d0, z0, z1); a, b, e, f = W(sa, d0), W(sb, d0), W(sb, d1), W(sa, d1); M.muro(f, a, z + z0, z + z1, INTON); M.muro(b, e, z + z0, z + z1, INTON); M.piano([a, b, e, f], z + z1, INTON); M.piano([a, b, e, f], z + z0, INTON, True)
    def fusto(k, s0, sc, d, prof, n=10):          # colonna addossata: la foto e' proiettata di fronte, la forma e' tonda
        strato(k); A = np.linspace(-1.62, 1.62, n + 1)
        for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
            P, U, N, I = [], [], [], []
            for r, zz in ((r0, z0), (r1, z1)):
                for a in A: q = W(sc + math.sin(a) * r, d - math.cos(a) * r); P.append([*q, z + zz]); U.append([sc + math.sin(a) * r * .94 - s0, zz]); nn = t * math.sin(a) + nr * math.cos(a); N.append([*nn, (r0 - r1) / max(z1 - z0, .05)])
            for i in range(n): I += [i, i + 1, i + n + 2, i, i + n + 2, i + n + 1]
            N = np.array(N); N /= np.linalg.norm(N, axis=1, keepdims=True); M.tri(P, U, F, I, N)
    # ---------------------------------------------------------------- arcone
    R, ZI = 5.95, 12.55; arcoF = lambda s: ("arco", s, 0, 2 * R, ZI + R, 1.0)
    for k, s0, sa, sb, e in (("arco_sx", c - 12.75, c - H8, c, -1), ("arco_dx", c, c, c + H8, 1)):
        # meta' fronte: il grande arco e' tagliato a meta' sull'asse
        strato(k); q = np.linspace(0, math.pi / 2, 15); P = [(R * math.sin(a), ZI + R * math.cos(a)) for a in q] + [(R, 0)]; por = 9.6
        ring = [(0, 32.2), (0, ZI + R)] + P[1:] + [(H8, 0), (H8, 32.2)]; ring = [(c + e * u, v) for u, v in ring]; ring = ring if e < 0 else ring[::-1]
        G = Polygon(ring).buffer(0).difference(Polygon([(c + e * por - .9, -.1), (c + e * por + .9, -.1), (c + e * por + .9, 4.75), (c + e * por - .9, 4.75)])); G = orient(G); V = np.array(G.exterior.coords)[:-1]; I = earcut.triangulate_float64(V, np.array([len(V)], np.uint32))
        M.tri([[*W(u, -.9), z + v] for u, v in V], [[u - s0, v] for u, v in V], F, I, np.array([nr[0], nr[1], 0.]))
        for u0, u1, v0, v1 in ((-.9, -.9, 0, 4.75), (.9, .9, 0, 4.75)): a, b = W(c + e * por + u0, -.9), W(c + e * por + u1, 1.0); M.muro(*((b, a) if u0 > 0 else (a, b)), z, z + 4.75, INTON)
        M.piano([W(c + e * por - .9, -.9), W(c + e * por + .9, -.9), W(c + e * por + .9, 1.0), W(c + e * por - .9, 1.0)], z + 4.75, INTON, True)
        for sc in (7.78, 11.62):
            sc = c + e * sc; fusto(k, s0, sc, -1.0, [(.86, 0), (.86, .5), (.74, .62), (.66, .8), (.62, 8.1), (.80, 8.35), (.84, 8.8)]); fusto(k, s0, sc, -1.0, [(.78, 12.2), (.76, 12.7), (.62, 12.9), (.57, 19.6), (.66, 19.8), (.84, 21.05)])
        a, b = sorted((c + e * 6.5, c + e * 12.85)); corpo(k, s0, a, b, -2.05, -.9, 8.8, 10.35); corpo(k, s0, max(a - .25, c - 12.75), min(b + .25, c + 12.75), -2.45, -.9, 10.35, 10.95); a1, b1 = sorted((c + e * 6.8, c + e * 12.6)); corpo(k, s0, a1, b1, -1.95, -.9, 10.95, 12.2)
        corpo(k, s0, a1, b1, -1.95, -.9, 21.05, 23.9); corpo(k, s0, *sorted((c + e * 6.2, c + e * 12.75)), -2.9, -.9, 23.9, 25.9)
        corpo(k, s0, *sorted((c, c + e * 6.2)), -1.75, -.9, 23.7, 25.2); corpo(k, s0, *sorted((c, c + e * 12.75)), -1.8, -.9, 30.7, 32.2)
        corpo(k, s0, *sorted((c, c + e * H8)), -1.05, -.65, 32.2, 34.0)
        for sc in (7.78, 11.62): sc = c + e * sc; corpo(k, s0, sc - .62, sc + .62, -1.95, -.9, 25.9, 27.9); p = W(sc, -1.42); M.scatola(p, AN, .95, .85, z + 27.9, z + 28.2, STATUA); M.w = 0; M.scan("matrona_b" if int(sc) % 2 else "togato", p[0], p[1], z + 28.2, 3.15, math.degrees(math.atan2(*(W(0, 1) - W(0, 0))[::-1])), 0); M.w = OCRA
        # fianchi e retro dell'attico
        q0, q1 = W(c + e * H8, -.9), W(c + e * H8, 3.4); M.muro(*((q0, q1) if e > 0 else (q1, q0)), z + 25, z + 32.2, INTON); q1 = W(c + e * H8, .1); M.muro(*((q0, q1) if e > 0 else (q1, q0)), z, z + 26, INTON)
    a, b = W(c - H8, 3.4), W(c + H8, 3.4); M.muro(b, a, z + 25, z + 32.2, INTON); M.piano([W(c - H8, -.9), W(c + H8, -.9), b, a], z + 32.2, PIOMBO); M.muro(W(c + H8, -.65), W(c - H8, -.65), z + 32.2, z + 34, INTON)
    # volta a cassettoni sopra Via degli Strozzi
    D0, D1, nA, nD = -.9, 12.5, 15, 9; TH = np.linspace(0, math.pi, nA + 1); DD = np.linspace(D0 + .5, D1 - .3, nD + 1); pt = lambda th, d, r=R: [*W(c - r * math.cos(th), d), z + ZI + r * math.sin(th)]
    def spicchio(t0, t1, d0, d1, r, w=OCRA): A, B, C, E = pt(t0, d0, r), pt(t1, d0, r), pt(t1, d1, r), pt(t0, d1, r); M.quad(A, B, C, E, INTON, [[0, 0], [r * (t1 - t0), 0], [r * (t1 - t0), d1 - d0], [0, d1 - d0]], w=w)
    for i in range(nA):
        spicchio(TH[i], TH[i + 1], D0, DD[0], R); spicchio(TH[i], TH[i + 1], DD[-1], D1, R)
        for j in range(nD):
            t0, t1, d0, d1 = TH[i], TH[i + 1], DD[j], DD[j + 1]; et, ed = (t1 - t0) * .17, (d1 - d0) * .15; T0, T1, E0, E1 = t0 + et, t1 - et, d0 + ed, d1 - ed; r2 = R + .30
            spicchio(t0, t1, d0, E0, R); spicchio(t0, t1, E1, d1, R); spicchio(t0, T0, E0, E1, R); spicchio(T1, t1, E0, E1, R); spicchio(T0 + et * .5, T1 - et * .5, E0 + ed * .5, E1 - ed * .5, r2, LEGNOS if False else OCRA)
            for (p, q), (g, h) in (((T0, E0), (T1, E0)), ((T1, E0), (T1, E1)), ((T1, E1), (T0, E1)), ((T0, E1), (T0, E0))):
                mz = lambda a_, b_: (a_ + (T0 + T1 - 2 * a_) * .13, b_ + (E0 + E1 - 2 * b_) * .10); (p2, q2), (g2, h2) = mz(p, q), mz(g, h); M.quad(pt(p, q), pt(g, h), pt(g2, h2, r2), pt(p2, q2, r2), INTON, [[0, 0], [1, 0], [1, .3], [0, .3]])
    DP, HP = 6.4, 7.5          # profondita' del loggiato, altezza degli archi
    for e in (-1, 1):          # piedritti della volta, con l'arco del loggiato che la attraversa
        a, b = W(c + e * R, -.9), W(c + e * R, D1); L = D1 + .9; f = [("arco", 3.7 + .9 if e < 0 else L - 4.6, z, 4.6, HP, None, .8)]; M.muro(*((a, b) if e < 0 else (b, a)), z - .4, z + ZI, INTON, f)
        a, b = W(c + e * (R - .0), -.9), W(c + e * R, D1); M.cornice([a, b] if e < 0 else [b, a], z + ZI - .75, .7, .35, INTON, False); M.fascia([a, b] if e < 0 else [b, a], z + 8.6, .35, .15, INTON, False)
        M.muro(*((W(c + e * (R + .8), DP), W(c + e * (R + .8), 1.0)) if e < 0 else (W(c + e * (R + .8), 1.0), W(c + e * (R + .8), DP))), z, z + 8.9, INTON, [("arco", (DP - 3.7 if e < 0 else 2.7), z, 4.6, HP, None, .01)])
    a, b = W(c + 5.35, D1), W(c - 5.35, D1); M.muro(b * 0 + W(c + 7, D1), W(c - 7, D1), z + 0, z + 27.6, INTON, [("arco", 7., z, 10.3, ZI + 5.4, None, .5)]); M.cornice([W(c + 7, D1), W(c - 7, D1)], z + 26.6, .9, .7, INTON, False)
    # ---------------------------------------------------------------- ali e loggiato
    camp = []          # (inizio, fine, inizio dello strato, larghezza e centro dell'arco)
    p1, p2 = (c - H8 - 14.1) / 5, (112.8 - 11.5 - c - H8) / 5
    for j in range(5): camp.append((14.1 + p1 * j, 14.1 + p1 * (j + 1), j % 2)); camp.append((c + H8 + p2 * j, c + H8 + p2 * (j + 1), j % 2))
    colonne = [14.1 + p1 * j for j in range(5)] + [c + H8 + p2 * j for j in range(1, 6)]
    for sa, sb, j in camp:
        s0 = sa - 6.2 * j; sc = (sa + sb) / 2 + (.22 if j == 0 else .17); foto("ala", s0, sa, sb, 0, 0, 23.9, [("arco", sc, 0, 4.42, HP + .12, 1.0)]); corpo("ala", s0, sa, sb, -1.0, .3, 23.9, 25.0); corpo("ala", s0, sa, sb, -.42, 0, 19.2, 19.75); corpo("ala", s0, sa, sb, -.38, 0, 8.6, 10.2); corpo("ala", s0, sa, sb, -.55, 0, 10.2, 11.25); corpo("ala", s0, sa, sb, -.15, .35, 25.0, 26.45)
        M.muro(W(sb, 1.0), W(sa, 1.0), z, z + 8.9, INTON, [("arco", sb - sc, z, 4.42, HP + .12, None, .01)])
    # testate: campata d'angolo piu' larga, sul passaggio di Via degli Anselmi e verso Via del Campidoglio
    for sa, sb, sc, la in ((0., 14.1, 6.0, 5.0), (101.3, 112.8, 107.0, 4.4)):
        for x0, x1, u0 in ((sa, sc - 3.1, None), (sc - 3.1, sc + 3.1, 0.), (sc + 3.1, sb, 0.)):
            s0 = x1 - 6.2 + 1.0 if u0 is None else x0 - u0; fo = [("arco", sc, 0, la, HP, 1.0)] if x0 < sc < x1 else []; foto("ala", s0, x0, x1, -.25, 0, 23.9, fo)
            for q in ((-1.25, .3, 23.9, 25.0), (-.67, 0, 19.2, 19.75), (-.63, 0, 8.6, 10.2), (-.8, 0, 10.2, 11.25), (-.4, .35, 25.0, 26.45)): corpo("ala", s0, x0, x1, *q)
        M.muro(W(sb, 1.0), W(sa, 1.0), z, z + 8.9, INTON, [("arco", sb - sc, z, la, HP, None, .01)]); [M.muro(W(q, 0 if (q - sa) * i > 0 else -.25), W(q, -.25 if (q - sa) * i > 0 else 0), z, z + 25, INTON) for q, i in ((sa, 1), (sb, 1))]
    for q in colonne: j = 0; s0 = q; fusto("ala", s0 - 6.2, q, 0, [(.86, 0), (.86, .5), (.70, .65), (.66, .8), (.60, 7.7), (.74, 7.95), (.80, 8.6)]) ; fusto("ala", s0 - 6.2, q, 0, [(.60, 11.25), (.60, 11.8), (.50, 12.0), (.46, 18.2), (.62, 18.9), (.62, 19.2)])
    M.muro(W(112.8, 0), W(112.8, .4), z + 8, z + 26.45, INTON); M.muro(W(0, .4), W(0, 0), z + 8, z + 26.45, INTON); M.piano([W(0, -.1), W(112.8, -.1), W(112.8, 1.2), W(0, 1.2)], z + 25.0, PIOMBO); M.muro(W(112.8, .35), W(0, .35), z + 24.4, z + 26.45, INTON)
    # interno: pavimento di marmi a losanghe, soffitto a cassettoni, lampade, vetrine
    neg = [(5, 1, "22"), (4, 1, "26"), (2, 0, "36"), (11, 0, "28"), (9, 1, "14"), (0, 0, "34")]; lay = open(f"{RAD}/src/shader/facciate.ts").read(); num = lambda k: [float(x) for x in re.search(k + r"\[\d+\]=float\[\d+\]\(([^)]*)\)", lay).group(1).split(",")]; uF, vF = num("uFac"), num("vFac"); NG = [tuple(map(int, x)) for x in re.findall(r"ivec2\((\d+),(\d+)\)", re.search(r"lNeg\[\d+\]=ivec2\[\d+\]\((.*?)\);", lay).group(1))]
    def loggia(sa, sb, W, z, nb, DP=DP, zs=8.9, w=OCRA, colp=INTON, k0=0):
        q = (sb - sa) / nb; M.w = w; M.piano([W(sa, 1), W(sb, 1), W(sb, DP), W(sa, DP)], z + zs, INTON, True); pav = max(g_(*W(s_, d_)) for s_ in np.arange(sa, sb, 1.) for d_ in (.2, 1.5, 3, 4.5, 6)) + .05
        M.muro(W(sa, -.05), W(sb, -.05), z - .4, pav, PIETRA)
        for j in range(nb):
            a, b, m = sa + q * j, sa + q * (j + 1), sa + q * (j + .5); y = pav; A = 2.05; B = q / 2 - .15; dm = (1.0 + DP) / 2; ro = lambda k: [W(m - B * k, dm), W(m, dm - A * k), W(m + B * k, dm), W(m, dm + A * k)]
            M.piano([W(a, -.05), W(b, -.05), W(b, DP), W(a, DP)], y, INTON, w=CREMA, buchi=[ro(1.)]); M.piano(ro(1.), y, INTON, w=MROSSO, buchi=[ro(.72)]); M.piano(ro(.72), y, INTON, w=VERDEC, buchi=[ro(.36)]); M.piano(ro(.36), y, INTON, w=MROSSO)
            for s_ in (a,): M.scatola(W(s_, dm), AN, .7, DP - 1.0, z + zs - .75, z + zs, INTON, sotto=INTON); M.scatola(W(s_, DP - .12), AN, .85, .3, z, z + zs, colp)
            for f_ in (1 / 3, 2 / 3): M.scatola(W(a + q * f_, dm), AN, .26, DP - 1.0, z + zs - .32, z + zs, INTON, sotto=INTON); M.scatola(W(m, 1.0 + (DP - 1.0) * f_), AN, q, .26, z + zs - .30, z + zs, INTON, sotto=INTON)
            M.scatola(W(m, dm), AN, .025, .025, z + 5.2, z + zs, PIOMBO); p = W(m, dm); M.sfera(p[0], p[1], z + 5.0, .23, OROLOGIO, 10, w=1); LUMI.append((p[0], p[1], z + 5.0))
            # vetrina fotografata dentro un arco di legno
            L_, bn = NG[(j * 7 + k0) % len(NG)]; u0, u1 = uF[L_ * 6 + bn] + .12, uF[L_ * 6 + bn + 1] - .12; h = min(vF[L_ * 6 + 1] - .1, 5.4); lw = u1 - u0; M.muro(W(a, DP), W(b, DP), z, z + zs, INTON, [("rett", q / 2, z + .1, lw, h, None, .3)]); A_, B_ = W(m - lw / 2, DP + .3), W(m + lw / 2, DP + .3); N = np.array([nr[0], nr[1], 0.])
            M.ext = (0, 0, L_, 1); M.tri([[*A_, z + .1], [*B_, z + .1], [*B_, z + .1 + h], [*A_, z + .1 + h]], [[u0, .05], [u1, .05], [u1, .05 + h], [u0, .05 + h]], BOTTEGA, [0, 1, 2, 0, 2, 3], N)
            if j: BLOCCO.append([W(a - .45, DP - .3), W(a + .45, DP - .3), W(a + .45, DP), W(a - .45, DP)])
        M.scatola(W(sb, DP - .12), AN, .85, .3, z, z + zs, colp); M.scatola(W(sb, (1 + DP) / 2), AN, .7, DP - 1.0, z + zs - .75, z + zs, INTON, sotto=INTON)
        LIBERO.append([W(sa, -1.2), W(sb, -1.2), W(sb, DP - .35), W(sa, DP - .35)]); IMPALCATI.append((np.array([W(sa, .1), W(sb, .1), W(sb, DP), W(sa, DP)]), pav))
    loggia(9.0, c - R - .8, W, z, 6, k0=3); loggia(c + R + .8, 112.8, W, z, 8, k0=1)
    M.muro(W(8.6, DP), W(9.0, DP), z, z + 8.9, INTON); M.piano([W(3, .6), W(9, .6), W(9, 11), W(3, 11)], z + 8.9, INTON, True)          # volta di Via degli Anselmi
    for s_, e in ((3.4, 1), (8.6, -1)): M.muro(*((W(s_, 11), W(s_, 0)) if e < 0 else (W(s_, 0), W(s_, 11))), z - .3, z + 8.9, INTON, [("arco", (7.3 if e < 0 else 3.7), z, 4.4, HP, None, .5)])
    M.muro(W(14, 11), W(-.3, 11), z - .3, z + 27, INTON, [("arco", 8, z, 5.0, HP, None, .5)])
    LIBERO.append([W(c - R + .4, -4), W(c + R - .4, -4), W(c + R - .6, 14), W(c - R + .6, 14)]); LIBERO.append([W(3.6, -4), W(8.4, -4), W(8.4, 13), W(3.6, 13)]); LIBERO.append([W(c - R - 1.2, 1.6), W(c + R + 1.2, 1.6), W(c + R + 1.2, 5.8), W(c - R - 1.2, 5.8)])
    BLOCCO.extend([[W(q - 1.0, -.7), W(q + 1.0, -.7), W(q + 1.0, 1.0), W(q - 1.0, 1.0)] for q in colonne]); BLOCCO.extend([[W(c + e * u0, -1.9), W(c + e * u1, -1.9), W(c + e * u1, 1.0), W(c + e * u0, 1.0)] for e in (-1, 1) for u0, u1 in ((6.0, 8.6), (10.6, 12.6))])
    BLOCCO.extend([[W(a, -.4), W(b, -.4), W(b, 1.0), W(a, 1.0)] for a, b in ((0, 3.3), (8.7, 15.0), (100.4, 104.6), (109.4, 112.8))])
    # ---------------------------------------------------------------- Palazzo delle Poste: stesso loggiato, in pietra bugnata; e il corpo verso Via del Campidoglio
    for A_, B_, nb, zs, w in ((np.array([-197.4, -327.7]), np.array([-198.2, -245.9]), 13, 8.9, OCRA), (np.array([-199.4, -133.1]), np.array([-199.5, -114.9]), 3, 7.6, OCRA)):
        L = lung(A_, B_); tt = (B_ - A_) / L; n2 = np.array([tt[1], -tt[0]]); W2 = lambda s, d=0.: A_ + tt * s - n2 * d; q = L / nb; ha = zs - 1.4; mm = CONCI if nb > 3 else INTON; M.w = w; M.bug = 0; zt = z + (.05 if nb > 3 else 0)
        fo = [("arco", q * (j + .5), zt, 4.3, ha, None, 1.0) for j in range(nb)]; M.muro2(W2(0), W2(L), zt - .5, zt + zs + .72, mm, fo, 1.0); M.cornice([W2(0), W2(L)], zt + zs + .1, .75, .55, mm, False)
        for j in range(nb):
            cc = W2(q * (j + .5)); a_ = np.linspace(0, math.pi, 13)
            for g0, g1 in zip(a_[:-1], a_[1:]):          # ghiera a conci
                r0, r1 = 2.15, 2.75; zi = zt + ha - 2.15; Pq = [[*(W2(q * (j + .5) - r * math.cos(g), -.14)), zi + r * math.sin(g)] for r, g in ((r0, g0), (r1, g0), (r1, g1), (r0, g1))]; M.quad(*[Pq[i] for i in (3, 2, 1, 0)], mm)
            for e in (-1, 1): p = W2(q * (j + .5) + e * 2.62, .4); M.scatola(p, AN, .95, 1.1, zt + ha - 2.4, zt + ha - 2.1, mm)
        for j in range(nb + 1): p = W2(min(max(q * j, .5), L - .5), -.12); M.scatola(p, AN, 1.0, .3, zt - .4, zt + zs + .1, mm); BLOCCO.append(rettangolo(W2(min(max(q * j, .9), L - .9), .5), AN, q - 4.4, 1.1))
        loggia(0, L, W2, zt, nb, zs=zs, w=w, colp=mm, k0=nb)
    M.w = 0
    # ---------------------------------------------------------------- Colonna dell'Abbondanza
    x, n = -126.0, -178.9; g = float(ter(x, n)); M.w = 0; M.prisma(poligono(x, n, 1.9, 4, 45), g - .3, g + .35, PIETRA, PIETRA); M.prisma(poligono(x, n, 1.45, 4, 45), g + .35, g + .7, PIETRA, PIETRA); M.prisma(poligono(x, n, .95, 4, 45), g + .7, g + 2.4, PIETRA, PIETRA); M.cornice(poligono(x, n, .95, 4, 45), g + 2.15, .25, .15, PIETRA)
    M.tornio(x, n, [(.82, g + 2.4), (.84, g + 2.6), (.70, g + 2.75), (.74, g + 2.9), (.62, g + 3.05), (.60, g + 5), (.52, g + 9.3), (.58, g + 9.4), (.55, g + 9.5), (.62, g + 9.95)], 20, PIETRA)
    for a_ in range(4): p = np.array([x, n]) + .62 * np.array([math.cos(R_(45 + 90 * a_)), math.sin(R_(45 + 90 * a_))]); M.sfera(p[0], p[1], g + 10.0, .22, PIETRA, 8)
    M.prisma(poligono(x, n, .72, 4, 45), g + 10.1, g + 10.7, PIETRA, PIETRA, PIETRA); M.prisma(poligono(x, n, 1.0, 4, 45), g + 10.7, g + 11.2, PIETRA, PIETRA, PIETRA); M.scan("matrona_a", x, n, g + 11.2, 2.8, 250, 2); BLOCCO.append(poligono(x, n, 1.5, 4, 45))
    giostra(M, -147.0, -184.5, float(ter(-147, -184.5)))
    return M
def giostra(M, x, n, g):
    """l'antica giostra: pedana, dodici montanti dorati, cavalli bianchi, fascione dipinto e telone chiaro a punta"""
    R = 4.9; K = 12; P = lambda a, r: np.array([x + r * math.cos(R_(a)), n + r * math.sin(R_(a))]); M.tornio(x, n, [(R + .35, g), (R + .35, g + .12), (R + .1, g + .14), (R + .1, g + .34), (.1, g + .36)], 24, INTON, liscio=False, w=ROSSO)
    M.tornio(x, n, [(1.25, g + .36), (1.25, g + 3.6)], 12, INTON, liscio=False, w=CREMA); M.tornio(x, n, [(1.3, g + .36), (1.35, g + .9), (1.27, g + .95)], 12, ORO, liscio=False); M.tornio(x, n, [(R + .15, g + 3.55), (.1, g + 3.55)][::-1], 24, INTON, liscio=False, w=CREMA)
    M.tornio(x, n, [(R + .1, g + 3.2), (R + .25, g + 3.3), (R + .2, g + 3.55)], 24, INTON, liscio=False, w=ROSSO); M.tornio(x, n, [(R + .2, g + 3.55), (R + .35, g + 3.65), (R + .25, g + 3.75)], 24, ORO, liscio=False); M.tornio(x, n, [(R + .25, g + 3.75), (R + .4, g + 4.55)], 24, INTON, liscio=False, w=CELESTE); M.tornio(x, n, [(R + .4, g + 4.55), (R + .55, g + 4.62), (R + .45, g + 4.75)], 24, ORO, liscio=False)
    M.tornio(x, n, [(R + .45, g + 4.75), (2.6, g + 5.9), (.75, g + 7.3), (.25, g + 7.9)], 24, INTON, liscio=False, w=CREMA); M.sfera(x, n, g + 8.15, .3, ORO, 10); M.tornio(x, n, [(.1, g + 8.4), (.02, g + 8.9)], 6, ORO)
    for k in range(K):
        a = 360 / K * k; p = P(a, R - .1); M.tornio(p[0], p[1], [(.05, g + .36), (.05, g + 3.55)], 6, ORO); p = P(a, R + .38); M.sfera(p[0], p[1], g + 4.6, .3, ORO, 6); p = P(a + 15, R + .30); M.sfera(p[0], p[1], g + 3.55, .07, OROLOGIO, 6, w=1)
        for r, dz in ((3.9, .25 if k % 2 else -.05), (2.5, -.05 if k % 2 else .2)):
            c = P(a + (8 if r < 3 else 0), r); h = g + 1.15 + dz; tg = np.array([-math.sin(R_(a)), math.cos(R_(a))]); W_ = ROSSO if k % 3 == 0 else (VERDEC if k % 3 == 1 else CELESTE); M.tornio(c[0], c[1], [(.022, g + .36), (.022, g + 3.55)], 5, ORO)
            tubo3(M, [*(c - tg * .45), h], [*(c + tg * .40), h + .03], .21, .19, STATUA); tubo3(M, [*(c + tg * .38), h + .05], [*(c + tg * .72), h + .55], .14, .085, STATUA); tubo3(M, [*(c + tg * .70), h + .56], [*(c + tg * 1.0), h + .38], .095, .05, STATUA); tubo3(M, [*(c - tg * .55), h + .08], [*(c - tg * .85), h - .3], .05, .02, ORO)
            M.scatola(c, math.degrees(math.atan2(tg[1], tg[0])), .34, .44, h + .12, h + .25, INTON, w=W_)
            for u, v, f in ((.33, .1, .25), (.33, -.1, .45), (-.4, .1, -.3), (-.4, -.1, -.1)): q = c + tg * u + np.array([tg[1], -tg[0]]) * v; tubo3(M, [*q, h - .08], [*(q + tg * f * .6), h - .42], .06, .04, STATUA); tubo3(M, [*(q + tg * f * .6), h - .42], [*(q + tg * f * .35), h - .72], .038, .03, STATUA)
    BLOCCO.append(poligono(x, n, R + .2, 12)); [LUMI.append((*P(a, 3.6), g + 3.4)) for a in (0, 90, 180, 270)]
def tubo3(M, a, b, r0, r1, m, k=7, w=0):
    a, b = np.array(a, float), np.array(b, float); v = b - a; l = np.linalg.norm(v); e = v / l; h1 = np.cross(e, [.31, .22, .93]); h1 /= np.linalg.norm(h1); h2 = np.cross(e, h1); V, N, I = [], [], []; R = [(-r0 * .7, .02), (-r0 * .35, r0 * .8), (0, r0), (l * .5, (r0 + r1) / 2 * 1.05), (l, r1), (l + r1 * .5, r1 * .75), (l + r1 * .8, .01)]
    for u, r in R:
        for j in range(k + 1): t = j / k * 2 * math.pi; nn = h1 * math.cos(t) + h2 * math.sin(t); V.append(a + e * u + nn * r); N.append(nn + e * (-.8 if u < 0 else (.8 if u > l else 0)))
    for i in range(len(R) - 1):
        for j in range(k): g = i * (k + 1) + j; I += [g, g + k + 2, g + 1, g, g + k + 1, g + k + 2]
    N = np.array(N); N /= np.linalg.norm(N, axis=1, keepdims=True); M.tri(V, np.zeros((len(V), 2)), m, I, N, w)
@monumento
def piazzale():
    z = 103.0; M = Mo("piazzale", 745, -1110, z, (110, 12)); N1_, N2_ = [(677.4, -1077.6), (742.0, -1090.0)], [(742.3, -1083.6), (771.9, -1089.4)]; N3_ = [(771.4, -1097.0), (834.2, -1109.4)]; O1 = [(677.4, -1077.6), (669.6, -1106.8)]; O2 = [(665.6, -1120.4), (658.6, -1144.2), (678.3, -1167.0)]
    for L in (N1_, N2_, N3_, O1[::-1], O2[::-1], [(742.0, -1090.0), (742.3, -1083.6)], [(771.9, -1089.4), (771.4, -1097.0)]):
        for a, b in zip(L[:-1], L[1:]):
            a, b = np.array(a), np.array(b); balaustra(M, [a, b], 103.12, 1.0, PIETRA); BLOCCO.append(np.array(LineString([a, b]).buffer(.22, cap_style=2).exterior.coords)[:-1])
    # pedana: porta il piano della terrazza fino alla balaustra, dove il rilievo LiDAR scende gia' verso valle
    for L in ([(669.6, -1106.8), (677.4, -1077.6), (742.0, -1090.0)], [(742.3, -1090.0), (742.3, -1083.6), (771.9, -1089.4), (771.4, -1097.0)], [(771.4, -1097.0), (834.2, -1109.4)], [(678.3, -1167.0), (658.6, -1144.2), (665.6, -1120.4)]):
        ln = LineString(L); P = ln.buffer(7.5, single_sided=True, join_style=2, cap_style=2) if ln.buffer(-7.5, single_sided=True, join_style=2).centroid.distance(Point(740, -1140)) > ln.buffer(7.5, single_sided=True, join_style=2).centroid.distance(Point(740, -1140)) else ln.buffer(-7.5, single_sided=True, join_style=2, cap_style=2)
        for q in getattr(P, "geoms", [P]):
            for x in np.arange(math.floor(q.bounds[0] / 3) * 3, q.bounds[2], 3):
                for y in np.arange(math.floor(q.bounds[1] / 3) * 3, q.bounds[3], 3):
                    c = q.intersection(box(x, y, x + 3, y + 3))
                    for e in getattr(c, "geoms", [c]):
                        if e.geom_type != "Polygon" or e.area < .01: continue
                        V = np.array(orient(e).exterior.coords)[:-1]; d = np.array([ln.distance(Point(*v)) for v in V]); k = np.clip((d - 4.5) / 3, 0, 1); z = 103.12 * (1 - k) + (np.array([g_(*v) for v in V]) - .12) * k; M.tri(np.c_[V, z], V - [740, -1130], LASTRE, earcut.triangulate_float64(V, np.array([len(V)], np.uint32)), np.array([0, 0, 1.]))
            IMPALCATI.append((np.array(orient(q.intersection(ln.buffer(4.6))).exterior.coords)[:-1] if q.intersection(ln.buffer(4.6)).geom_type == "Polygon" else np.array(q.exterior.coords)[:-1], 103.12)); LIBERO.append(np.array(q.exterior.coords)[:-1])
    # parapetti e muraglione sotto la terrazza centrale: archi della loggia bassa
    for (a, b), zb in ((N1_, 97.5), (N2_, 95.0), (N3_, 97.0)):
        a, b = np.array(b, float), np.array(a, float); L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); k = int(L / 5.5); M.muro(a + nr * .1, b + nr * .1, zb - 3, 103.0, PIETRA, [("arco", L * (j + .5) / k, zb + .6, 3.2, 4.6, INTON, .35, SERENA) for j in range(k)]); M.cornice([a + nr * .1, b + nr * .1], 102.7, .45, .3, SERENA, False)
    # monumento con la copia del David in bronzo
    p = np.array([752.0, -1126.6]); g = 103.45; an = 118
    for k in range(4): M.tornio(*p, [(9.6 - k * .45, g - .6), (9.6 - k * .45, g + .17 * (k + 1)), (.1, g + .17 * (k + 1))], 8, LASTRE, 22.5, False)
    y = g + .68; M.scatola(p, an, 4.6, 4.6, y, y + 1.0, MARMO); M.scatola(p, an, 3.2, 3.2, y + 1.0, y + 4.6, MARMO); M.scatola(p, an, 3.8, 3.8, y + 4.6, y + 5.1, MARMO); M.scan("david", *p, y + 5.1, 5.17, an, 1)
    for i in range(4):
        d = np.array([math.cos(R_(an + i * 90)), math.sin(R_(an + i * 90))]); e = np.array([-d[1], d[0]]); c = p + d * 2.9; M.scatola(c, an + i * 90, 1.6, 3.0, y, y + 1.7, MARMO)
        M.scan("allegoria", *(c + d * .05), y + 1.7, 0.88, an + i * 90, 1, sx=-1 if i % 2 else 1)          # le quattro Allegorie delle Cappelle Medicee, in bronzo
    BLOCCO.append(rettangolo(p, an, 8, 8)); IMPALCATI.append((poligono(*p, 7.8, 8, 22.5), g + .6)); return M

PIANI = json.load(open(f"{DATI}/monumenti_foto.json")) if os.path.exists(f"{DATI}/monumenti_foto.json") else []
def fotografa(nome, a, M):
    """le facce che guardano come il piano della foto e gli stanno vicino prendono il materiale fotografico di quel piano"""
    I = a["i"].reshape(-1, 3); P = np.c_[a["p"][:, 0] * M.k + M.cx, a["p"][:, 2] * -M.k + M.cn, a["p"][:, 1] * M.k]; C = P[I].mean(1); Nq = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); Nq /= np.maximum(np.linalg.norm(Nq, axis=1, keepdims=True), 1e-9); tot = 0
    for j, p in enumerate(PIANI):
        if p["m"] != nome or p.get("mano"): continue
        o, b = np.array(p["a"]), np.array(p["b"]); L = lung(o, b); t = (b - o) / L; nr = np.array([t[1], -t[0]]); d = C[:, :2] - o; s = d @ t; q = d @ nr
        ok = (Nq[:, :2] @ nr > p.get("cos", .5)) & (s > p.get("s0", -.4)) & (s < p.get("s1", L + .4)) & (C[:, 2] > p.get("da", p["y0"] - 1.2)) & (C[:, 2] < p.get("fino", p["y1"])) & (q > -p.get("dentro", 1.2)) & (q < p.get("fuori", 2.5)); ok &= P[I][:, :, 2].max(1) < p.get("zmax", 1e9); ok &= ~np.isin(a["a"][I[:, 0], 0], p.get("tieni", [STATUA, ORO])); v = I[ok].ravel(); a["a"][v, 0] = 60 + j; tot += ok.sum()
    if tot: print("  foto su", tot, "facce")
def raster(P, x0, n1, w, h):
    from rasterio import features; from rasterio.transform import from_origin
    return features.rasterize([(Polygon(P), 1)], (h, w), transform=from_origin(x0, n1, 1, 1), all_touched=True).astype(bool)
if __name__ == "__main__":
    t0 = time.time(); q = sys.argv[1:] or list(FATTI); tot = 0; idx = {}; fidx = f"{CACHE}/monumenti.json"
    firma = lambda: [[p["foto"], p["m"], *map(float, (*p["a"], *p["b"], p["y0"], p["y1"]))] for p in PIANI]
    ff = f"{CACHE}/monumenti_piani.json"; FR = json.load(open(ff)) if os.path.exists(ff) else {}
    for k in q:
        FR[k] = firma(); M = FATTI[k](); a = M.array(); fotografa(k, a, M); y = a["p"][:, 1] * M.k; f = f"m_{k}.fz"; b = scrivi(f"{PUB}/{f}", {x: (a[x], "ds" if x in "pui" else "d") for x in a}, {"c": [M.cx, M.cn], "k": M.k, "b": M.base}); idx[k] = (k, M.cx, M.cn, round(float(y.min()), 1), round(float(y.max()), 1), b); tot += b
        print(f"{k:18s} {M.n:7d} vertici {len(a['i']) // 3:7d} triangoli {b / 1e3:7.0f} kB  {time.time() - t0:.1f} s")
    if len(q) == len(FATTI):
        from rasterio import features; from rasterio.transform import from_origin
        DK = np.zeros((VH, VW), np.float32)          # impalcati e pedane a 1 m: quota calpestabile sopra il terreno
        for P, q in IMPALCATI:
            m = features.rasterize([(Polygon(P).buffer(.35), 1)], (VH, VW), transform=from_origin(VX0, VN1, 1, 1), all_touched=False).astype(bool); r, c = np.nonzero(m)
            if isinstance(q, tuple): a, t, S, Z = q; v = np.interp((c + .5 + VX0 - a[0]) * t[0] + (VN1 - r - .5 - a[1]) * t[1], S, Z)
            else: v = np.full(len(r), q)
            DK[r, c] = np.maximum(DK[r, c], v)
        np.savez_compressed(f"{CACHE}/alti.npz", h=DK); json.dump(list(idx.values()), open(fidx, "w")); pickle.dump(dict(libero=LIBERO, blocco=BLOCCO, impalcati=IMPALCATI, lumi=LUMI), open(f"{CACHE}/collisioni_extra.pkl", "wb"))
    json.dump(FR, open(ff, "w")); print("totale", round(tot / 1e6, 2), "MB")
