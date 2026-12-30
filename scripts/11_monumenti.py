"""Monumenti modellati a mano, via codice, sulle misure del LiDAR e delle piante OpenStreetMap.
Uso: 11_monumenti.py [nome ...]   Scrive public/d/m_<nome>.fz e in cache monumenti.json, ponti.json, alti.npz, collisioni_extra.pkl"""
import sys, json, pickle, os, time
from comune import *
from modello import *
from pacco import scrivi
from shapely.geometry import LineString, Point, box
ter = T5.Terreno(); IMP = json.load(open(f"{CACHE}/impronte.json"))
g_ = lambda x, n: float(ter(x, n))
LIBERO, BLOCCO, IMPALCATI = [], [], []           # correzioni alle collisioni e superfici calpestabili sopra il terreno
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
        p = lungo(PVA, PVB, s) + [-2.6, .5]; M.scatola(p, ang, 1.9, 1.9, zp, zp + zb, MARMO); M.scatola(p, ang, 2.2, 2.2, zp, zp + .3, MARMO); david(M, p, zp + zb, h, ang - 90) if s < 35 else ercole(M, p, zp + zb, h, ang - 90); BLOCCO.append(rettangolo(p, ang, 2.2, 2.2))
    p = np.array([2.7, -411.2]) + [-1.6, 0]; M.scatola(p, ang, 1.3, 1.3, zp, zp + 2.6, MARMO); M.statua(*p, zp + 2.6, 2.3, w=1, ang=-100); p = np.array([1.0, -408.0]); M.scatola(p, ang, 1.2, 1.2, zp, zp + 1.7, SERENA); M.scatola(p, ang, .8, .7, zp + 1.7, zp + 2.6, STATUA); M.sfera(p[0] - .3, p[1], zp + 2.9, .42, STATUA)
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
def ercole(M, p, z, h, ang):
    david(M, p, z, h, ang); o = np.asarray(p, float); M.statua(o[0] - .4, o[1] - .7, z, h * .55, STATUA); 
@monumento
def signoria():
    z = 50.0; M = Mo("signoria", 0, -400, z, (150, 14))
    # fontana del Nettuno
    p = np.array([-2.0, -396.0]); g = g_(*p); M.tornio(*p, [(5.6, g - .5), (5.6, g + .18), (5.2, g + .18), (5.2, g + .34), (4.7, g + .34), (4.5, g + 1.25), (4.85, g + 1.4), (4.6, g + 1.42), (4.2, g + .75), (.1, g + .75)], 8, MARMO, 22.5, False); M.tornio(*p, [(4.25, g + 1.12), (.1, g + 1.12)], 8, VETRATA, 22.5, False)
    M.scatola(p, 35, 2.0, 2.0, g + .6, g + 2.7, MARMO); M.scatola(p, 35, 2.4, 2.4, g + 2.6, g + 3.0, MARMO); david(M, p, g + 3.0, 5.6, -120); 
    for k in range(8): t = R_(22.5 + k * 45); M.statua(p[0] + math.cos(t) * 4.9, p[1] + math.sin(t) * 4.9, g + 1.35, 1.7, w=1, ang=k * 45)
    BLOCCO.append(poligono(*p, 5.2, 8, 22.5)); cavallo(M, np.array([8.6, -371.0]), g_(8.6, -371), -120, 4.4, 4.4)
    # Marzocco e lapide di Savonarola
    q = np.array([-13.0, -392.0]); M.tornio(*q, [(1.0, g_(*q) + .03), (.01, g_(*q) + .035)], 20, SERENA); return M
def cavallo(M, p, z, ang, zb, h):
    """monumento equestre in bronzo su basamento di marmo"""
    M.scatola(p, ang, 5.2, 2.7, z - .3, z + .5, MARMO); M.scatola(p, ang, 4.4, 2.0, z + .5, z + zb - .4, MARMO); M.scatola(p, ang, 4.9, 2.4, z + zb - .4, z + zb, MARMO); f = np.array([math.cos(R_(ang)), math.sin(R_(ang))]); d = np.array([-f[1], f[0]]); p = np.asarray(p, float); z = z + zb; BLOCCO.append(rettangolo(p, ang, 5.2, 2.7)); W = dict(w=1, det=False)
    for a, b in ((1.05, .38), (1.25, -.38), (-1.0, .38), (-1.15, -.38)): M.scatola(p + f * a + d * b, ang, .28, .24, z, z + 1.6, STATUA, **W)
    M.scatola(p, ang, 2.9, .95, z + 1.45, z + 2.5, STATUA, **W); M.scatola(p + f * 1.45, ang, .8, .55, z + 2.1, z + 3.3, STATUA, **W); M.scatola(p + f * 1.95, ang, 1.0, .42, z + 2.9, z + 3.4, STATUA, **W); M.scatola(p - f * 1.6, ang, .35, .3, z + 1.0, z + 2.4, STATUA, **W); M.statua(*(p - f * .1), z + 2.0, 2.6, w=1, ang=ang + 90, det=False)
@monumento
def lanzi():
    a, b, c, d = [np.array(q) for q in ((-44.2, -426.8), (-7.8, -440.9), (-11.9, -452.4), (-48.7, -439.8))]; z = 49.7; M = Mo("lanzi", -28, -440, z, (175, 22)); zp = z + 1.0
    R = [a, d, c, b]; L = lung(b, a); P = 1.7; W = (L - 4 * P) / 3; H = 13.1; M.bug = 0
    f3 = [("arco", P + W / 2 + k * (W + P), zp + .01, W, H, None, P) for k in range(3)]; M.muro2(b, a, zp - 1.5, 69.2, PIETRA if False else SERENA if False else CONCI, f3, P); l2 = lung(c, b); M.muro2(c, b, zp - 1.5, 69.2, CONCI, [("arco", l2 / 2 - .6, zp + .01, min(W, l2 - 3.2), H, None, P)], P)
    M.muro(a, d, z - 1, 69.2, CONCI); M.w = 14; M.muro(d, c, z - 1, 69.2, INTON); t = (b - a) / L; nr = np.array([-t[1], t[0]]); nr = nr if nr[1] > 0 else -nr
    M.muro(lungo(c, d, 1) + nr * 1.0, lungo(c, d, lung(c, d) - .5) + nr * 1.0, zp, 68, INTON); M.muro(d + t * 1.0, a + t * 1.0, zp, 68, INTON); M.w = 0
    M.piano([d, c, b, a], zp, LASTRE); M.piano([d, c, b, a], 67.6, T5.VOLTA, True)
    for k in range(4):                                # pilastri a fascio
        p = b + (a - b) * ((P / 2 + k * (W + P)) / L) - nr * P / 2; M.tornio(*p, [(1.42, zp), (1.42, zp + .5), (1.12, zp + .8), (1.05, zp + H - W / 2 - 1.2), (1.45, zp + H - W / 2 - .1), (1.45, zp + H - W / 2 + .3)], 8, CONCI, 22.5, False); BLOCCO.append(poligono(*p, 1.2, 8, 22.5))
    Q = [c, b, a, d]; M.mensole([c, b, a], 68.6, .9, .9, 1.0, SERENA, False); M.fascia([c, b, a], 69.4, .7, 1.0, SERENA, False); M.w = 12
    M.muro(c + nr * 0, b, 69.9, 72.4, CONCI, [("tondo", l2 * (j + .5) / 4, 70.3, 1.1, 0, None, .2) for j in range(4)]); M.muro(b, a, 69.9, 72.4, CONCI, [("tondo", L * (j + .5) / 14, 70.3, 1.1, 0, None, .2) for j in range(14)]); M.w = 0; M.fascia([c, b, a], 72.2, .4, .3, SERENA, False); M.piano([d, c, b, a], 71.2, LASTRE)
    # gradini e leoni
    m = (a + b) / 2 + nr * .1
    for k in range(6): r = np.array([m - t * 5 + nr * (2.2 - k * .36), m + t * 5 + nr * (2.2 - k * .36), m + t * 5 - nr * .2, m - t * 5 - nr * .2]); M.prisma(r, z - .4, z + .17 * (k + 1), LASTRE, LASTRE)
    IMPALCATI.append((np.array([d, c, b, a]), zp)); IMPALCATI.append((np.array([m - t * 5 - nr * .2, m + t * 5 - nr * .2, m + t * 5 + nr * 1.1, m - t * 5 + nr * 1.1]), z + .6))
    LIBERO.append([d + nr * 1.8 + t, c + nr * 1.8 - t * .4, b, a + t]); LIBERO.append([m - t * 5 - nr * 2, m + t * 5 - nr * 2, m + t * 5 + nr * 3, m - t * 5 + nr * 3])
    for s in (-1, 1): p = m + t * 6.1 * s + nr * .6; M.scatola(p, math.degrees(math.atan2(nr[1], nr[0])), 2.2, 1.1, z, z + 1.5, MARMO); an = math.degrees(math.atan2(nr[1], nr[0])); M.scatola(p, an, 1.7, .6, z + 1.95, z + 2.6, STATUA); M.sfera(*(p + nr * .95), z + 2.7, .42, STATUA); BLOCCO.append(rettangolo(p, an, 2.2, 1.1)); [M.scatola(p + nr * q + t * e, an, .22, .2, z + 1.5, z + 2.1, STATUA) for q in (-.65, .65) for e in (-.2, .2)]
    for x, n, h, zb, br in ((-15, -441.6, 3.2, 2.4, 1), (-38, -432.5, 4.1, 1.6, 0), (-42, -435.5, 2.9, 1.5, 0), (-30, -441, 2.6, 1.4, 0), (-15, -447, 2.9, 1.6, 0), (-20, -447.5, 2.2, 1.1, 0), (-34, -443, 2.2, 1.1, 0), (-39, -441, 2.2, 1.1, 0), (-26, -434.5, 2.8, 1.5, 0)):
        M.scatola((x, n), -21, 1.2, 1.2, zp, zp + zb, MARMO); BLOCCO.append(rettangolo((x, n), -21, 1.3, 1.3)); david(M, (x, n), zp + zb, h, 70, w=br)
        if x == -38: M.statua(x + .3, n, zp + zb + h * .4, h * .55); M.statua(x - .3, n - .3, zp + zb, h * .45)
        if br: M.sfera(x + .7, n + .6, zp + zb + h * .92, .2, STATUA, w=1)
    return M
@monumento
def uffizi():
    U = np.array(IMP["Uffizi"][0]); z = 49.4; M = Mo("uffizi", -25, -525, z, (150, 26)); INTC = 14
    lati = [(U[22], U[24], 0), (U[19] + (U[18] - U[19]) * 0, U[20], 1), (U[20], U[22], 2)]
    def lato(a, b, testa=False):
        a, b = np.asarray(a, float), np.asarray(b, float); L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); k = max(1, int(round(L / 10.6))); q = L / k; D = 5.4; W = lambda s, d=0: a + t * s - nr * d
        zc, ga = z + 6.1, z + .25
        # portico
        M.piano([W(0, D), W(0), W(L), W(L, D)], ga, LASTRE); M.muro(a, b, z - 1, ga, SERENA); M.piano([W(0, D), W(0), W(L), W(L, D)], zc, T5.VOLTA, True); M.w = INTC
        M.muro(W(0, D), W(L, D), ga, zc + .1, INTON, [("arco", q * (j + .5) + e * q / 3, ga, 1.9, 4.2, LEGNO if (j + e) % 2 else VETRATA, .5, SERENA) for j in range(k) for e in (-1, 0, 1)]); M.w = 0
        IMPALCATI.append((np.array([W(0, D), W(0), W(L), W(L, D)]), ga)); LIBERO.append([W(0, D - .4), W(0, -1), W(L, -1), W(L, D - .4)])
        for j in range(k + 1):
            c = W(min(max(j * q, .8), L - .8), .8); an = math.degrees(math.atan2(t[1], t[0])); M.scatola(c, an, 1.6, 1.6, z - .5, zc, SERENA); BLOCCO.append(rettangolo(c, an, 1.6, 1.6)); p = c + nr * .82; M.muro(p - t * .62, p + t * .62, ga + .4, ga + 4.6, SERENA, [("arco", .62, ga + 1.3, .95, 3.0, INTON, .1)], det=True); M.scatola(p - nr * .1, an, .8, .5, ga, ga + 1.25, MARMO, det=True); M.statua(*(p + nr * .02), ga + 1.25, 2.3, ang=an)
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
    # testata verso l'Arno: serliana aperta
    a, b = U[20], U[22]; L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); D = 15.2; f = [("arco", L / 2, z + .1, 5.4, 12.0, None, 1.0), ("rett", L * .15, z + .1, 2.2, 6.0, None, 1.0), ("rett", L * .85, z + .1, 2.2, 6.0, None, 1.0)]
    f2 = [("rett", L * (j + .5) / 5, z + 19.8, 2.0, 3.6, VETRATA, .5) for j in range(5)]; M.muro(a, b, z - 1, 75.6, SERENA, [(*q[:6], 1.0) for q in f] + f2)
    a2, b2 = b - nr * D, a - nr * D; M.muro(a2, b2, z - 6, 75.6, SERENA, [("arco", L / 2, z + .1, 5.4, 12.0, None, 1.0)] + [("rett", L * j, z + .1, 2.2, 6.0, None, 1.0) for j in (.15, .85)] + [("rett", L * (j + .5) / 5, z + 19.8, 2.0, 3.6, VETRATA, .5) for j in range(5)])
    LIBERO.append([a + nr * 1 + t * 1.0, b + nr * 1 - t * 1.0, b - nr * (D + 3) - t * 1.0, a - nr * (D + 3) + t * 1.0]); M.w = INTC
    for q, s in ((a, 1), (b, -1)): M.muro(*((q, q - nr * D) if s < 0 else (q - nr * D, q)), z - 1, z + 12.1, INTON)
    M.w = 0; M.piano([a, b, b - nr * D, a - nr * D], z + 12.1, T5.VOLTA, True); [M.cornice([p, q], zz, .5, .45, SERENA, False) for p, q in ((a, b), (a2, b2)) for zz in (z + 18.7, z + 24)]; return M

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
        for sg in (-1, 1): p = a + t * s + nr * sg * 5.9; z = np.interp(s, S, Z); M.scatola(p, math.degrees(math.atan2(t[1], t[0])), 1.6, 1.6, z - 3, z + 2.1, MARMO); M.statua(*p, z + 2.1, 2.9, MARMO, det=False)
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
    a, b = np.array([-194.4, -528.0]), np.array([-245.2, -632.0]); L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]])    # nr guarda a ovest (valle)
    S = np.linspace(0, L, 61); Z = np.interp(S / L, [0, .12, .3, .5, .7, .88, 1], [48.5, 48.9, 49.9, 50.35, 49.9, 48.7, 48.1]); M, *_ = ponte("pontevecchio", a, b, 17.0, 3, 6.6, CONCI, 1.3, (165, 18), forma="arco", S_Z=(S, Z, t, nr), alto=.02); top = lambda s: float(np.interp(s, S, Z)); W = lambda s, d: a + t * s + nr * d
    rng = np.random.default_rng(5); hv = 4.6; VETR = json.load(open(f"{CACHE}/botteghe.json")) if os.path.exists(f"{CACHE}/botteghe.json") else []; VETR = VETR or [["", 3.6]]; uso = [0] * len(VETR)
    def fronte(A, B, z, zt):
        """fronte sulla via: una bottega fotografata dopo l'altra, poi intonaco fino alla gronda"""
        l = lung(A, B); n = max(1, round(l / 4.0)); w = l / n; hh = min(5.3, zt - z); t_ = (B - A) / l; o = np.array([t_[1], -t_[0]])
        for j in range(n):
            c = [(abs(math.log(v[1] / w)) + .30 * uso[i] + .15 * rng.random(), i) for i, v in enumerate(VETR)]; i = min(c)[1]; uso[i] += 1; P, Q = A + t_ * w * j, A + t_ * w * (j + 1); N = np.array([o[0], o[1], 0.])
            M.tri([[*P, z], [*Q, z], [*Q, z + hh], [*P, z + hh]], [[0, 0], [w, 0], [w, hh], [0, hh]], BOTTEGA, [0, 1, 2, 0, 2, 3], N, extra=(int(w * 20), 106, i))
        M.muro(A, B, z - .6, z + .02, PIETRA)
        if zt - z > 5.35: M.muro(A, B, z + 5.3, zt, INTON, [("rett", w * (j + .5), z + 5.75, .95, min(1.25, zt - z - 6.1), VETRATA, .2, SERENA) for j in range(n)] if zt - z > 6.9 else ())
        # tettoia di legno e coppi sopra le vetrine
        zz = z + min(hh, 5.3) - .12; e = o * .62; M.quad([*(A + e), zz - .16], [*(B + e), zz - .16], [*B, zz + .14], [*A, zz + .14], COPPI); M.quad([*A, zz + .06], [*B, zz + .06], [*(B + e), zz - .2], [*(A + e), zz - .2], LEGNO); M.quad([*(A + e), zz - .22], [*(B + e), zz - .22], [*(B + e), zz - .14], [*(A + e), zz - .14], LEGNO)
    IMPALCATI.pop(); IMPALCATI.append((np.array([W(-1, 9), W(L + 1, 9), W(L + 1, -9), W(-1, -9)]), (a, t, S, Z))); LIBERO.pop(); LIBERO.append([W(-3, hv - .15), W(L + 3, hv - .15), W(L + 3, -hv + .15), W(-3, -hv + .15)]); c0, c1 = L * .40, L * .565; LIBERO.append([W(c0 + .3, 8.1), W(c1 - .3, 8.1), W(c1 - .3, 4), W(c0 + .3, 4)])
    def bottega(s0, s1, d, zt, est, profondo):
        """d = +1 lato ovest, -1 lato est. Fronte sulla via, retro a sbalzo sul fiume su mensole."""
        z = top((s0 + s1) / 2); w = [5, 4, 0, 7, 11, 2, 13, 8, 9][int(rng.integers(9))]; M.w = w; f, r = hv * d, (hv + profondo) * d; A, B = (W(s0, f), W(s1, f)) if d < 0 else (W(s1, f), W(s0, f)); l = s1 - s0
        nv = max(1, int(round(l / 2.9))); F = [("arco" if rng.random() < .35 else "rett", l * (j + .5) / nv, z + .55, l / nv * .82, 2.35, ACCESA, .35, LEGNO) for j in range(nv)]
        A_, B_ = A, B; fronte(A, B, top((s0 + s1) / 2), zt if d > 0 else min(zt, z + 6.6))
        C, D = (W(s0, r), W(s1, r)); zb = z - .9; C, D = (C, D) if d > 0 else (D, C); nf = max(1, int(l / 2.6)); rows = [z + .9] + ([z + 3.9] if zt - z > 6 else []); M.muro(C, D, zb, zt if d > 0 else 57.6, INTON, [("rett", l * (j + .5) / nf, zz, .95, 1.25, VETRATA, .18, LEGNO) for j in range(nf) for zz in rows if rng.random() < .85])
        M.w = 0
        for s, k in ((s0, -1), (s1, 1)): p, q = (W(s, f), W(s, r)); M.w = w; M.muro(*((p, q) if (k > 0) == (d < 0) == True or (k < 0) == (d > 0) == True and False else (q, p)), zb, zt, INTON, [("rett", profondo * u_, z + zz_, .95, 1.35, VETRATA, .16, SERENA) for u_ in (.3, .7) for zz_ in ((1.3, 4.0) if zt - z > 6 else (1.3,))] if s in (c0, c1) else ()); M.w = 0
        M.piano([W(s0, 8.5 * d), W(s0, r), W(s1, r), W(s1, 8.5 * d)], zb, LEGNO, True)
        for j in range(int(l / 1.3)): s = s0 + (j + .5) * l / int(l / 1.3); M.tri([[*W(s, 8.45 * d), zb - 1.9], [*W(s, r - .2 * d), zb], [*W(s, 8.45 * d), zb]], [[0, 0], [1, 1], [0, 1]], LEGNO, [0, 1, 2], None); p = W(s, 8.45 * d); o = t * .16; M.quad([*(p - o), zb - 1.9], [*(p + o), zb - 1.9], [*(W(s, r - .2 * d) + o), zb], [*(W(s, r - .2 * d) - o), zb], LEGNO)
        zi = zt + (0 if est else abs(profondo) * .3)
        if d > 0: M.quad([*W(s1, f - .6), zt - .1], [*W(s0, f - .6), zt - .1], [*W(s0, (f + r) / 2), zt + 1.5], [*W(s1, (f + r) / 2), zt + 1.5], COPPI); M.quad([*W(s0, r + .5), zt - .1], [*W(s1, r + .5), zt - .1], [*W(s1, (f + r) / 2), zt + 1.5], [*W(s0, (f + r) / 2), zt + 1.5], COPPI)
        if d > 0:
            for s in (s0, s1): M.w = w; M.tri([[*W(s, f), zt], [*W(s, r), zt], [*W(s, (f + r) / 2), zt + 1.45]], [[0, 7], [profondo, 7], [profondo / 2, 8.5]], INTON, [0, 1, 2]); M.w = 0
    def fila(s0, s1, d):
        s = s0
        while s < s1 - 1.5:
            l = float(rng.uniform(4.6, 8.2)); l = s1 - s if s1 - s - l < 3.5 else l; est = d < 0; bottega(s, s + l, d, 55.0 + float(rng.uniform(0, 3.4)) if not est else 56.9, est, float(rng.uniform(4.2, 8.4))); s += l
    fila(4, c0, 1); fila(c1, L - 16, 1); fila(3, c0 - .4, -1); fila(c1 + 1, L - 8.5, -1)
    # belvedere centrale: tre archi del corridoio, parapetto, busto di Cellini
    q = c1 - c0 + 1.4; z = top(L / 2); f = [("arco", q * (j + .5) / 3, z, 3.5, 5.6, None, .8) for j in range(3)]
    for d in (-hv - .1, -8.6): M.w = 0; M.muro2(W(c0 - .4, d), W(c1 + 1, d), z - .6, 57.0, CONCI, [(*k[:6], .8) for k in f], .8)
    LIBERO.append([W(c0 + .4, -4), W(c1, -4), W(c1, -7.9), W(c0 + .4, -7.9)]); [BLOCCO.append([W(c0 - .4 + q * j / 3 - .8, d), W(c0 - .4 + q * j / 3 + .8, d), W(c0 - .4 + q * j / 3 + .8, d - .8), W(c0 - .4 + q * j / 3 - .8, d - .8)]) for j in (1, 2) for d in (-hv - .1, -8.0)]
    for d, sg in ((8.4, 1), (-8.5, -1)): balaustra(M, [W(c0, d), W(c1, d)], z - .1, 1.05, PIETRA, passo=99); M.muro(*((W(c0, d), W(c1, d)) if sg > 0 else (W(c1, d), W(c0, d))), z - .5, z + .95, PIETRA); M.muro(*((W(c1, d - .2 * sg), W(c0, d - .2 * sg)) if sg > 0 else (W(c0, d - .2 * sg), W(c1, d - .2 * sg))), z - .5, z + .95, PIETRA)
    p = W((c0 + c1) / 2, 6.6); M.tornio(*p, [(1.25, z), (1.25, z + .16), (1.0, z + .18), (1.0, z + .5), (.82, z + .62)], 8, MARMO, 22.5, False); M.scatola(p, 25, .98, .98, z + .6, z + .8, MARMO); M.scatola(p, 25, .80, .80, z + .8, z + 2.2, MARMO); M.cornice(rettangolo(p, 25, .80, .80), z + 2.2, .22, .14, MARMO); M.scatola(p, 25, .62, .62, z + 2.42, z + 2.55, MARMO)
    M.tornio(*p, [(.16, z + 2.55), (.14, z + 2.68), (.30, z + 2.80), (.36, z + 3.02), (.30, z + 3.16), (.12, z + 3.24), (.11, z + 3.32)], 10, STATUA, w=1); M.sfera(*p, z + 3.47, .19, STATUA, 8, w=1); BLOCCO.append(rettangolo(p, 25, 1.7, 1.7)); inferriata(M, poligono(*p, 1.75, 10), z, 1.15)
    # Corridoio Vasariano sopra le botteghe a monte
    M.w = 1; d0, d1 = -hv + .15, -hv - 4.4; s0, s1 = 1.2, L - 7.2; zc0, zc1 = 56.8, 60.6; nf = int((s1 - s0) / 4.6); fin = lambda k, r: [("tondo" if abs(j - nf / 2) > 1.6 or r else "rett", (s1 - s0) * (j + .5) / nf, 58.0 if abs(j - nf / 2) > 1.6 or r else 57.7, 1.0 if abs(j - nf / 2) > 1.6 or r else 2.6, 1.9, VETRATA, .25, SERENA) for j in range(nf)]
    M.muro(W(s0, d0), W(s1, d0), zc0, zc1, INTON, fin(0, True)); M.muro(W(s1, d1), W(s0, d1), zc0, zc1, INTON, fin(0, False)); M.muro(W(s0, d1), W(s0, d0), zc0, zc1, INTON); M.muro(W(s1, d0), W(s1, d1), zc0, zc1, INTON); M.piano([W(s0, d0), W(s0, d1), W(s1, d1), W(s1, d0)], zc0, INTON, True); M.fascia([W(s0, d0), W(s1, d0)], zc0 - .1, .3, .2, SERENA, False)
    M.capanna(W(s0 - .3, (d0 + d1) / 2), W(s1 + .3, (d0 + d1) / 2), 2.3, 60.6, 61.9, COPPI, .5, INTON); M.w = 0
    # tetti bassi dietro il corridoio
    M.quad([*W(s1, -13.6), 56.4], [*W(c1 + 1, -13.6), 56.4], [*W(c1 + 1, d1), 57.8], [*W(s1, d1), 57.8], COPPI); M.quad([*W(c0 - .4, -13.6), 56.4], [*W(s0, -13.6), 56.4], [*W(s0, d1), 57.8], [*W(c0 - .4, d1), 57.8], COPPI); return M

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
    d = np.array([522.5, -455.0]); M.scatola((521.5, -459.8), -28, 3.0, 3.0, z, z + 3.4, MARMO); M.scatola((521.5, -459.8), -28, 2.2, 2.2, z + 3.4, z + 4.6, MARMO); M.statua(521.5, -459.8, z + 4.6, 5.6, MARMO, det=False); BLOCCO.append(rettangolo((521.5, -459.8), -28, 3.2, 3.2)); return M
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
    for x_, n_ in ((-500, 26), (-556, 13)): g = g_(x_, n_); M.scatola((x_, n_), 45, 1.8, 1.8, g, g + .5, MARMO); [M.sfera(x_ + i, n_ + j, g + .68, .2, STATUA, 6, w=1) for i in (-.5, .5) for j in (-.5, .5)]; M.tornio(x_, n_, [(.72, g + .85), (.5, g + 5.6), (.05, g + 6.4)], 4, MARMO, 0, False); BLOCCO.append(rettangolo((x_, n_), 45, 1.9, 1.9))
    return M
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
    for s, w, h in ((7.5, 2.6, 5.2), (16.2, 3.4, 7.2), (25, 2.6, 5.2)): M.muro(W(s - w / 2 - .5, .25), W(s + w / 2 + .5, .25), 48, 49 + h + 1.0, SERENA, [("arco", w / 2 + .5, 49.2, w, h, LEGNO, .22)])
    for k in range(6): r = [W(1, 4.2 - k * .45), W(31, 4.2 - k * .45), W(31, 0), W(1, 0)]; M.prisma(r if Polygon(r).exterior.is_ccw else r[::-1], 47, 48.15 + .17 * (k + 1), LASTRE, LASTRE)
    IMPALCATI.append((np.array([W(1, 2.4), W(31, 2.4), W(31, 0), W(1, 0)]), 49.15)); return M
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
            s = min(max(q * j, 1.5), L - 1.5); c = a + t * s + nr * .12; M.muro(c - t * 1.05, c + t * 1.05, z + .9, z + 7.2, MARMO, [("ogiva", 1.05, z + 1.9, 1.3, 4.2, SERENA, .55)], top=[(2.1, z + 7.2), (1.05, z + 9.4), (0, z + 7.2)]); M.statua(*(c - nr * .15), z + 1.95, 2.6, w=1 if (i + j) % 3 == 0 else 0); M.scatola(c + nr * .1, math.degrees(math.atan2(t[1], t[0])), 2.2, .5, z + .7, z + 1.1, MARMO)
    M.mensole(U, 87.0, 1.6, 1.1, 1.5, SERENA, larg=.4); M.prisma(offset(U, 1.15), 88.6, 90.0, CONCI, LASTRE, CONCI); c = U.mean(0); r0, r1 = c + [-6.5, .1], c + [6.5, -.1]; A = offset(U, .3)
    M.quad([*A[0], 90], [*A[1], 90], [*r1, 93.2], [*r0, 93.2], COPPI); M.quad([*A[2], 90], [*A[3], 90], [*r0, 93.2], [*r1, 93.2], COPPI); M.tri([[*A[1], 90], [*A[2], 90], [*r1, 93.2]], [[0, 0], [24, 0], [12, 12]], COPPI, [0, 1, 2]); M.tri([[*A[3], 90], [*A[0], 90], [*r0, 93.2]], [[0, 0], [24, 0], [12, 12]], COPPI, [0, 1, 2]); BLOCCO.append(U); return M
@monumento
def bargello():
    M = Mo("bargello", 145, -283, 50, (150, 70)); S = rettangolo((160.0, -284.7), -17, 6.0, 6.0); M.w = 0
    for i in range(4): M.muro(S[i], S[(i + 1) % 4], 60, 103.0, CONCI, [("arco", 3, 94.5, 2.3, 5.8, BUIO, .7), ("rett", 3, 85, .5, 1.6, BUIO, .4), ("rett", 3, 74, .5, 1.6, BUIO, .4)])
    B = offset(S, .8); M.mensole(S, 101.6, 1.4, .8, 1.1, CONCI, det=False, larg=.4); M.prisma(B, 103, 104.2, CONCI, LASTRE, CONCI); M.merli(B, 104.2, 1.7, 1.1, .4, .85, CONCI)
    # campanile della Badia Fiorentina, esagonale a cuspide
    x, n = 123.1, -281.0; M.tornio(x, n, [(3.15, 58), (3.15, 98.0)], 6, CONCI, 0, False); R = poligono(x, n, 2.8, 6, 0)
    for i in range(6): a, b = R[i], R[(i + 1) % 6]; l = lung(a, b); [M.muro(a, b, zz, zz + 5.6, SERENA, [("arco", l / 2, zz + .5, 1.5, 4.4, BUIO, .3, MARMO)]) for zz in (84.5, 91.8)]; M.muro(a, b, 98, 98.05, CONCI, top=[(l, 98), (l / 2, 101.4), (0, 98)])
    for zz in (83.6, 90.6, 97.6): M.cornice(R, zz, .6, .5, SERENA)
    M.tornio(x, n, [(3.0, 98.0), (.1, 114.6)], 6, MATTONE, 0, False); M.sfera(x, n, 114.8, .3, ORO); M.croce(x, n, 114.9, 1.5); return M
@monumento
def pitti():
    U = np.array(IMP["Pitti"][0]); a, b = U[9], U[7]; z = 56.5; L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); M = Mo("pitti", -468, -890, z, (150, 34)); M.bug = 1; W = lambda s, d=0: a + t * s + nr * d; o = .5; n = 23; q = L / n; c0, c1 = 5, 18; zz = [57.0, 70.4, 82.8, 96.0]
    gr = lambda s: g_(*W(s, 2)); F = [("arco", q * (j + .5), max(gr(q * (j + .5)) + (.2 if j % 4 == 3 else 2.4), 56.0), 3.7, 8.2 - (0 if j % 4 == 3 else 2), LEGNO if j % 4 == 3 else VETRATA, .9, CONCI) for j in range(n)]; M.muro(W(0, o), W(L, o), 53, zz[1], CONCI, F)
    for k, (s0, s1, zt) in enumerate(((0, n, 1), (c0, c1, 2))): j0, j1 = s0, s1; M.muro(W(q * s0, o), W(q * s1, o), zz[k + 1], zz[k + 2], CONCI, [("arco", q * (j - s0 + .5), zz[k + 1] + 1.6, 3.5, 7.6, VETRATA, .9, CONCI) for j in range(s0, s1)]); M.cornice([W(q * s0, o), W(q * s1, o)], zz[k + 1] - .5, .8, .9, SERENA, False); balaustra(M, [W(q * s0, o + .7), W(q * s1, o + .7)], zz[k + 1] + .35, 1.1, SERENA, passo=.5, piedi=q)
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
    y = g + .68; M.scatola(p, an, 4.6, 4.6, y, y + 1.0, MARMO); M.scatola(p, an, 3.2, 3.2, y + 1.0, y + 4.6, MARMO); M.scatola(p, an, 3.8, 3.8, y + 4.6, y + 5.1, MARMO); M.w = 1; david(M, p, y + 5.1, 5.17, an, w=1); M.w = 0
    for i in range(4):
        d = np.array([math.cos(R_(an + i * 90)), math.sin(R_(an + i * 90))]); e = np.array([-d[1], d[0]]); c = p + d * 2.9; M.scatola(c, an + i * 90, 1.6, 3.0, y, y + 1.7, MARMO)
        M.scatola(c, an + i * 90, .7, 2.2, y + 1.7, y + 2.2, STATUA, w=1); M.scatola(c + e * .7, an + i * 90, .75, .6, y + 2.1, y + 3.0, STATUA, w=1); M.sfera(*(c + e * .95), y + 3.3, .3, STATUA, w=1); M.scatola(c - e * .6, an + i * 90, .45, 1.2, y + 2.1, y + 2.55, STATUA, w=1)
    BLOCCO.append(rettangolo(p, an, 8, 8)); IMPALCATI.append((poligono(*p, 7.8, 8, 22.5), g + .6)); return M

PIANI = json.load(open(f"{DATI}/monumenti_foto.json")) if os.path.exists(f"{DATI}/monumenti_foto.json") else []
def fotografa(nome, a, M):
    """le facce che guardano come il piano della foto e gli stanno vicino prendono il materiale fotografico di quel piano"""
    I = a["i"].reshape(-1, 3); P = np.c_[a["p"][:, 0] * M.k + M.cx, a["p"][:, 2] * -M.k + M.cn, a["p"][:, 1] * M.k]; C = P[I].mean(1); Nq = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); Nq /= np.maximum(np.linalg.norm(Nq, axis=1, keepdims=True), 1e-9); tot = 0
    for j, p in enumerate(PIANI):
        if p["m"] != nome: continue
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
        np.savez_compressed(f"{CACHE}/alti.npz", h=DK); json.dump(list(idx.values()), open(fidx, "w")); pickle.dump(dict(libero=LIBERO, blocco=BLOCCO, impalcati=IMPALCATI), open(f"{CACHE}/collisioni_extra.pkl", "wb"))
    json.dump(FR, open(ff, "w")); print("totale", round(tot / 1e6, 2), "MB")
