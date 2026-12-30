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
@monumento
def duomo():
    M = Mo("duomo", 40, 0, Z0, (150, 45)); M.pan = (2.6, 4.6); w, e = -36.0, 47.0; nn, ns, c0 = 21.55, -22.85, -1.25; hn, hs = 10.1, -12.4
    # navate laterali e centrale
    for a, b in (((e, nn), (w + 1.5, nn)), ((w + 1.5, ns), (e, ns))):
        L = lung(a, b); F = [("ogiva", L * (k + .5) / 4, Z0 + 9.5, 3.0, 14.5, VETRATA, .9) for k in range(4)]; M.muro(a, b, Z0 - 1, 78, POLI, F)
        n = 1 if a[1] > 0 else -1
        for k in range(5): c = lungo(a, b, L * k / 4); M.scatola((c[0], c[1] + n * .45), 0, 2.4, 1.1, Z0 - 1, 78.4, POLI)
        for f in F:                                # ghimberghe sopra i finestroni
            c = lungo(a, b, f[1]); M.muro(lungo(a, b, f[1] - 3.1) + [0, n * .35], lungo(a, b, f[1] + 3.1) + [0, n * .35], 69, 69.1, MARMO, top=[(6.2, 69), (3.1, 75.8), (0, 69)]); M.pinnacolo(c[0], c[1] + n * .3, 75.5, 2.6, .3, MARMO)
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
    # ---- facciata
    M.luce = (185, 60); a, b = (w, nn + .3), (w, ns - .3); L = lung(a, b); C = L / 2 + .15; M.pan = (1.55, 3.1)
    F = [("ogiva", C, Z0 + .6, 5.0, 11.2, STATUA, 2.0, MARMO), ("ogiva", 5.9, Z0 + .6, 3.7, 8.8, STATUA, 1.6, MARMO), ("ogiva", L - 5.9, Z0 + .6, 3.7, 8.8, STATUA, 1.6, MARMO), ("tondo", C, 80.6, 7.2, 0, VETRATA, 1.4, MARMO), ("tondo", 6.1, 68.8, 4.0, 0, VETRATA, .9, MARMO), ("tondo", L - 6.1, 68.8, 4.0, 0, VETRATA, .9, MARMO)]
    M.w = 1; M.w = 0
    M.muro(a, b, Z0 - 1, 80.0, POLI, F[:3] + F[4:], top=[(L, 80), (L - 10.6, 80), (L - 10.6, 95.6), (C, 98.8), (10.8, 95.6), (10.8, 80), (0, 80)][:0] or [(L, 80.0), (0, 80.0)])
    M.muro((w, nn + .3 - 10.8), (w, ns - .3 + 10.6), 80.0, 95.6, POLI, [("tondo", C - 10.8, 82.0, 7.2, 0, VETRATA, 1.4, MARMO)], top=[(L - 21.4, 95.6), (C - 10.8, 98.8), (0, 95.6)])
    M.muro((w + 2.2, ns - .3), (w + 2.2, nn + .3), 78, 80.0, MARMO); M.muro((w + 2.2, ns + 10.3), (w + 2.2, nn - 10.5), 80, 95.6, MARMO, top=[(L - 21.4, 95.6), ((L - 21.4) / 2, 98.8), (0, 95.6)])
    for n0, n1 in ((nn + .3, nn + .3), (ns - .3, ns - .3)): M.muro((w + 2.2, n0) if n0 > 0 else (w, n0), (w, n0) if n0 > 0 else (w + 2.2, n0), Z0 - 1, 80, POLI)
    for n0, s in ((nn - 10.5, 1), (ns + 10.3, -1)): M.muro((w + 2.2, n0) if s > 0 else (w, n0), (w, n0) if s > 0 else (w + 2.2, n0), 80, 95.7, POLI)
    for s_, z1 in ((0.0, 82.5), (11.2, 98.2), (L - 11.0, 98.2), (L, 82.5)):
        n = a[1] - s_; M.pan = (1.2, 2.6); M.scatola((w - .75, n), 0, 1.6, 2.6, Z0 - 1, z1 - 2, POLI); M.tornio(w - .75, n, [(1.35, z1 - 2), (1.35, z1 - .4), (.08, z1 + 3.4)], 4, MARMO, 45, False)
        for z in (Z0 + 14.6, Z0 + 22, 84, 90):
            if z + 4 < z1: M.muro((w - 1.57, n + .8), (w - 1.57, n - .8), z, z + 3.6, MARMO, [("arco", .8, z + .3, 1.1, 2.9, SERENA, .12)]); M.statua(w - 1.75, n, z + .3, 2.0)
        for z in (Z0 + .9, Z0 + 13.6, Z0 + 21, 79.4): M.fascia(rettangolo((w - .75, n), 0, 1.6, 2.6), z, .5, .22, MARMO, det=True)
    ln = [(w, nn), (w, ns)]
    for z, h, sp in ((Z0 - .2, 1.2, .55), (Z0 + 14.0, .7, .5), (Z0 + 18.3, .8, .7), (79.3, 1.0, .8)): M.fascia(ln, z, h, sp, MARMO, False)
    # galleria degli apostoli
    for k in range(13):
        s_ = 12.6 + (L - 25.0) * k / 12; n = a[1] - s_; M.muro((w - .06, n + .75), (w - .06, n - .75), Z0 + 14.7, Z0 + 18.3, MARMO, [("arco", .75, Z0 + 14.9, 1.15, 3.0, SERENA, .5)]); M.statua(w - .3, n, Z0 + 14.9, 2.3)
    M.fascia([(w, nn - 10.5), (w, ns + 10.3)], 91.4, .7, .6, MARMO, False); M.mensole([(w, nn - 10.5), (w, ns + 10.3)], 94.2, .9, .6, 1.0, MARMO, False)
    for (p, q, z0, z1) in ((nn - 10.2, c0, 95.6, 98.9), (c0, ns + 10.0, 98.9, 95.6)): M.quad([w - .7, p, z0 + .1], [w - .7, q, z1 + .1], [w + 2.4, q, z1 + .1], [w + 2.4, p, z0 + .1], MARMO); M.quad([w - .7, p, z0 - .7], [w - .7, q, z1 - .7], [w - .7, q, z1 + .1], [w - .7, p, z0 + .1], MARMO)
    for f, hh in ((F[0], 8.6), (F[1], 6.0), (F[2], 6.0)):           # ghimberghe dei portali, con mosaico
        n = a[1] - f[1]; W = f[3] + 2.6; z = Z0 + .6 + f[4] - 3.2; M.muro((w - .9, n + W / 2), (w - .9, n - W / 2), z, z + .1, MARMO, top=[(W, z), (W / 2, z + hh), (0, z)]); M.pinnacolo(w - .9, n, z + hh - .3, 2.2, .35, MARMO)
        M.w = 1; M.muro((w - .95, n + W * .22), (w - .95, n - W * .22), z + 2.7, z + 2.8, ORO, top=[(W * .44, z + 2.7), (W * .22, z + hh * .74), (0, z + 2.7)], det=True); M.w = 0
        for sg in (-1, 1):
            for j in range(3): M.colonna(w - .35 - .35 * j + .3, n + sg * (f[3] / 2 + .25 + .38 * j), Z0 + .6, Z0 + .6 + f[4] - f[3] * .87, .16, MARMO)
        for sg in (-1, 1): M.scatola((w - .75, n + sg * (W / 2 + .1)), 0, .8, .8, Z0, z + 1.2, POLI); M.pinnacolo(w - .75, n + sg * (W / 2 + .1), z + 1.2, 2.6, .42, MARMO)
        M.w = 1; M.muro((w + .9 + f[6] - 2.0 + 1.0, n + f[3] / 2 - .5), (w + .9 + f[6] - 2.0 + 1.0, n - f[3] / 2 + .5), Z0 + .6, Z0 + f[4] * .62, STATUA); M.w = 0
    for s_, r, z in ((C, 3.6, 84.2), (C, 3.6, 85.6)): pass
    for f, zc, r in ((C, 85.6, 3.6), (6.1, 70.8, 2.0), (L - 6.1, 70.8, 2.0)):       # rosoni
        n = a[1] - f
        for k in range(12): t = R_(k * 30); M.quad([w + .6, n + math.sin(t + .05) * .5, zc + math.cos(t + .05) * .5], [w + .6, n + math.sin(t - .05) * .5, zc + math.cos(t - .05) * .5], [w + .6, n + math.sin(t - .03) * r, zc + math.cos(t - .03) * r], [w + .6, n + math.sin(t + .03) * r, zc + math.cos(t + .03) * r], MARMO, det=True)
    M.prisma([(w - 2.4, ns - 1), (w, ns - 1), (w, nn + 1), (w - 2.4, nn + 1)], Z0 - 1, Z0 + .28, LASTRE, LASTRE); M.prisma([(w - 1.6, ns), (w, ns), (w, nn), (w - 1.6, nn)], Z0 - 1, Z0 + .55, LASTRE, LASTRE)
    return M
@monumento
def campanile():
    x, n, L, z = -27.9, -33.9, 13.0, 48.1; M = Mo("campanile", x, n, z, (190, 60)); h = L / 2; Q = rettangolo((x, n), 0, L, L)
    LV = [(z - 1, 59.2, 0), (59.2, 69.6, 1), (69.6, 85.4, 2), (85.4, 101.2, 2), (101.2, 126.6, 3)]
    for i in range(4):
        a, b = Q[i], Q[(i + 1) % 4]; t = (b - a) / L; nr = np.array([t[1], -t[0]])
        for z0, z1, k in LV:
            M.pan = (2.05, 2.6) if k == 0 else (1.9, 3.4) if k == 1 else (1.5, 2.9); F = []
            if k == 1: F = [("arco", L * (j + .5) / 4 * .86 + L * .07, z0 + 1.6, 1.35, 4.6, SERENA, .55, MARMO) for j in range(4)]
            if k == 2: F = [("ogiva", L * q, z0 + 3.6, 2.3, 9.2, BUIO, 1.1, MARMO) for q in (.30, .70)]
            if k == 3: F = [("ogiva", L / 2, z0 + 4.4, 6.0, 17.2, BUIO, 1.6, MARMO)]
            M.muro(a, b, z0, z1, POLI, F)
            for f in F:
                c = a + t * f[1]
                if k == 1: M.statua(*(c - nr * .3), z0 + 1.7, 3.0)
                else:
                    W, H = f[3], f[4]; cols = [0] if k == 2 else [-W / 6, W / 6]; zb = f[2]
                    for q in cols: M.colonna(*(c + t * q - nr * .35), zb, zb + H - W * .72, .16 if k == 2 else .2, MARMO, 8)
                    lu = len(cols) + 1; M.muro2(c - t * W / 2 - nr * .2, c + t * W / 2 - nr * .2, zb + H - W * .72 - (.3 if k == 2 else 1), zb + H - W * .5, MARMO, [("ogiva", W * (j + .5) / lu, zb + H - W * .72 - (.3 if k == 2 else 1) + .02, W / lu * .8, W * .19, None, .2) for j in range(lu)], .25)
                    M.muro(c - t * (W / 2 + .9) + nr * .25, c + t * (W / 2 + .9) + nr * .25, zb + H - W * .45, zb + H - W * .45 + .05, MARMO, top=[(W + 1.8, zb + H - W * .45), (W / 2 + .9, zb + H + W * .55), (0, zb + H - W * .45)], fori=[("ogiva", W / 2 + .9, zb + H - W * .44, W, W * .43, None, .2)] if False else ())
            if k == 0:                              # formelle esagonali
                for j in range(6):
                    for zz in (52.6, 56.2): c = a + t * (L * (j + .5) / 6 * .84 + L * .08); M.tornio(*(c + nr * .02), [(.62, zz), (.62, zz + .02)], 6, MARMO, det=True); M.muro(c - t * .55 + nr * .08, c + t * .55 + nr * .08, zz - .55, zz + .55, SERENA, det=True)
    for c in Q:                                      # speroni ottagonali
        M.pan = (1.15, 2.6); M.tornio(c[0], c[1], [(1.55, z - 1), (1.55, 127.0)], 8, POLI, 22.5, False)
        for zz in (59.0, 69.3, 85.0, 100.8): M.tornio(c[0], c[1], [(1.6, zz), (1.95, zz + .2), (1.95, zz + .7), (1.6, zz + .9)], 8, MARMO, 22.5, False)
    for zz in (49.2, 59.0, 63.8, 69.3, 85.0, 100.8): M.fascia(Q, zz, .8, .32, MARMO)
    O = offset(Q, 1.5); O2 = offset(Q, 2.9); M.mensole(offset(Q, 1.2), 126.4, 3.0, 1.7, 1.45, MARMO, larg=.6); M.prisma(O2, 129.4, 130.6, MARMO, MARMO, MARMO); M.pan = (1.4, 1.6)
    for r in (O2,): M.profilo(r, [(0, 130.6), (0, 132.9)], POLI); M.profilo(r[::-1], [(-.35, 130.6), (-.35, 132.9)][::1], MARMO) if False else None; M.fascia(r, 132.7, .5, .15, MARMO)
    M.piano(O2, 131.0, LASTRE); M.tornio(x, n, [(9.2, 131.3), (.05, 134.8)], 4, COPPI, 45, False); BLOCCO.append(offset(Q, 1.7)); return M
@monumento
def battistero():
    x, n, z, ap = -80.55, -2.2, 47.95, 16.9; M = Mo("battistero", x, n, z, (165, 30)); O = poligono(x, n, ap, 8, 22.5)
    for i in range(8):
        a, b = O[i], O[(i + 1) % 8]; l = lung(a, b); t = (b - a) / l; nr = np.array([t[1], -t[0]]); am = (45 + i * 45) % 360; porta = am in (0, 90, 270); M.pan = (l / 6, 3.6)
        if am != 180:
            M.w = 1; M.muro(a, b, z - 1, 60.2, POLI, [("rett", l / 2, z + .35, 3.3, 5.9, ORO if am != 270 else STATUA, .5, MARMO)] if porta else []); M.w = 0
            if porta:
                M.fascia([a + t * (l / 2 - 2.5), a + t * (l / 2 + 2.5)], z + 6.3, .7, .5, MARMO, False)
                for q in (-1, 1): M.colonna(*(a + t * (l / 2 + q * 2.15) + nr * .3), z + .2, z + 6.3, .3, MARMO)
                for j in range(5):
                    for q in (-1, 1): M.fascia([a + t * (l / 2 + q * .82 - .62) - nr * .42, a + t * (l / 2 + q * .82 + .62) - nr * .42], z + .6 + j * 1.1, .12, .08, ORO, False, det=True)
                for q in (-1.3, 0, 1.3): M.statua(*(a + t * (l / 2 + q) + nr * .25), z + 7.0, 2.2)
        else: M.muro(a, b, z - 1, 60.2, POLI)
        M.pan = (l / 9, 3.0); M.muro(a, b, 60.2, 67.2, POLI, [("arco", l * q, 62.2, 1.5, 3.2, VETRATA, .4, MARMO) for q in (1 / 6, .5, 5 / 6)])
        for q in (0, 1 / 3, 2 / 3, 1): c = a + t * (l * min(max(q, .05), .95)); M.scatola(c + nr * .15, am + 90, .8, .55, z - 1, 60, MARMO); M.scatola(c + nr * .12, am + 90, .6, .4, 61, 65, MARMO)
        for j in range(3):                          # arcate cieche
            c = l * (j + .5) / 3; r = l / 6 - .5; k = 10; T = np.linspace(0, math.pi, k + 1)
            for e in range(k): p, q = T[e], T[e + 1]; pt = lambda R0, th: [*(a + t * (c + math.cos(th) * R0) + nr * .16), 64.6 + math.sin(th) * R0]; M.quad(pt(r, p), pt(r + .35, p), pt(r + .35, q), pt(r, q), MARMO, det=True)
        M.pan = (l / 7, 3.0); M.muro(a, b, 67.2, 70.6, POLI)
        M.scatola(a, am - 22.5, 2.0, 1.7, z - 1, 70.6, POLI)
    M.fascia(O, z - .3, 1.0, .5, MARMO); M.cornice(O, 59.6, 1.0, .7, MARMO); M.cornice(O, 66.6, .9, .6, MARMO); M.cornice(O, 70.2, .9, .9, MARMO)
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
        if i == 0: F = [f for f in F if not (abs(f[1] - L * .53) < 2.5 and f[2] < 60)] + [("rett", L * .53, 50.6, 2.7, 5.4, LEGNO, .9, SERENA)]
        M.muro(a, b, z - 1, zs, CONCI, F); t = (b - a) / L; nr = np.array([t[1], -t[0]])
        for f in F:
            if f[0] == "arco":
                c = a + t * f[1]; M.colonna(*(c - nr * .2), f[2], f[2] + 2.9, .11, MARMO, 6, det=True); M.muro(c - t * 1.25 - nr * .22, c + t * 1.25 - nr * .22, f[2] + 2.9, f[2] + 3.3, SERENA, top=[(2.5, f[2] + 2.95), (2.2, f[2] + 3.9), (1.25, f[2] + 4.45), (.3, f[2] + 3.9), (0, f[2] + 2.95)], fori=[("tondo", 1.25, f[2] + 3.35, .6, 0, VETRATA, .1)], det=True)
                n_ = 9; T = np.linspace(0, math.pi, n_ + 1); zc = f[2] + 4.5 - 1.25
                for e in range(n_): pt = lambda r, th: [*(a + t * (f[1] + math.cos(th) * r) + nr * .07), zc + math.sin(th) * r]; M.quad(pt(1.28, T[e]), pt(1.95, T[e]), pt(1.95, T[e + 1]), pt(1.28, T[e + 1]), SERENA, det=True)
        for zz in (62.4, 73.8): M.fascia([a, b], zz, .45, .28, SERENA, False)
    M.w = 9; c = lungo(PVA, PVB, lung(PVA, PVB) * .53); M.muro(lungo(PVA, PVB, lung(PVA, PVB) * .53 - 1.9) + [-.3, .05], lungo(PVA, PVB, lung(PVA, PVB) * .53 + 1.9) + [-.3, .05], 56.4, 58.6, ORO, top=[(3.8, 58.6), (1.9, 60.0), (0, 58.6)]); M.w = 0
    # ballatoio su beccatelli
    B = offset(R, 2.05); M.mensole(R, 82.9, 3.0, 2.05, 1.95, CONCI, det=False, larg=.55)
    for i in range(4):                               # archetti e stemmi fra i beccatelli
        a, b = B[i], B[(i + 1) % 4]; L = lung(a, b); k = int(round(lung(R[i], R[(i + 1) % 4]) / 1.95)); M.muro(a, b, 85.0, 90.4, CONCI, [("arco", L * (j + .5) / k, 85.02, L / k * .72, 1.0, INTON, .7) for j in range(k)] + [("arco", L * (j + .5) / (k // 3), 87.3, .8, 1.5, VETRATA, .4) for j in range(k // 3)])
        t = (b - a) / L; nr = np.array([t[1], -t[0]])
        for j in range(k):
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
    for s, h, zb, w_ in ((20.4, 5.17, 1.9, 0), (28.2, 5.05, 2.0, 0)):
        p = lungo(PVA, PVB, s) + [-2.6, .5]; M.scatola(p, ang, 1.9, 1.9, zp, zp + zb, MARMO); M.scatola(p, ang, 2.2, 2.2, zp, zp + .3, MARMO); david(M, p, zp + zb, h, ang - 90) if s < 25 else ercole(M, p, zp + zb, h, ang - 90); BLOCCO.append(rettangolo(p, ang, 2.2, 2.2))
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
    arto((.05, .1, 4.45), (.09, .12, 5.12), .24, .22, 9); arto((-.5, -.25, .0), (-.42, -.2, 1.2), .28, .2)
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
    rng = np.random.default_rng(5); hv = 4.6; IMPALCATI.pop(); IMPALCATI.append((np.array([W(-1, 9), W(L + 1, 9), W(L + 1, -9), W(-1, -9)]), (a, t, S, Z))); LIBERO.pop(); LIBERO.append([W(-3, hv - .15), W(L + 3, hv - .15), W(L + 3, -hv + .15), W(-3, -hv + .15)]); c0, c1 = L * .40, L * .565; LIBERO.append([W(c0 + .3, 8.1), W(c1 - .3, 8.1), W(c1 - .3, 4), W(c0 + .3, 4)])
    def bottega(s0, s1, d, zt, est, profondo):
        """d = +1 lato ovest, -1 lato est. Fronte sulla via, retro a sbalzo sul fiume su mensole."""
        z = top((s0 + s1) / 2); w = [5, 4, 0, 7, 11, 2, 13, 8, 9][int(rng.integers(9))]; M.w = w; f, r = hv * d, (hv + profondo) * d; A, B = (W(s0, f), W(s1, f)) if d < 0 else (W(s1, f), W(s0, f)); l = s1 - s0
        nv = max(1, int(round(l / 2.9))); F = [("arco" if rng.random() < .35 else "rett", l * (j + .5) / nv, z + .55, l / nv * .82, 2.35, ACCESA, .35, LEGNO) for j in range(nv)]
        A_, B_ = A, B; M.muro(A_, B_, z - .5, zt, INTON, F + ([("rett", l * (j + .5) / nv, z + 4.0, .95, 1.25, VETRATA, .2, SERENA) for j in range(nv)] if zt - z > 6 else []))
        for j in range(nv): q0 = lungo(A_, B_, l * (j + .5) / nv - l / nv * .43); q1 = lungo(A_, B_, l * (j + .5) / nv + l / nv * .43); e = (q0 - W((s0 + s1) / 2, r)); e = nr * -d; M.quad([*q0, z + 3.05], [*q1, z + 3.05], [*(q1 + e * .75), z + 2.75], [*(q0 + e * .75), z + 2.75], LEGNO); M.fascia([q0, q1], z + .4, .16, .12, LEGNO, False)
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
    p = W((c0 + c1) / 2, 6.6); M.scatola(p, 25, 1.5, 1.5, z, z + 1.0, MARMO); M.scatola(p, 25, 1.0, 1.0, z + 1, z + 2.6, MARMO); M.scatola(p, 25, .9, .5, z + 2.6, z + 3.1, STATUA, w=1); M.sfera(*p, z + 3.4, .34, STATUA, w=1); BLOCCO.append(rettangolo(p, 25, 1.7, 1.7)); M.tornio(*p, [(1.6, z), (1.6, z + .9), (1.55, z + .9)], 12, STATUA, w=1, det=True)
    # Corridoio Vasariano sopra le botteghe a monte
    M.w = 6; d0, d1 = -hv + .15, -hv - 4.4; s0, s1 = 1.5, L - 1; zc0, zc1 = 56.8, 60.6; nf = int((s1 - s0) / 4.6); fin = lambda k, r: [("tondo" if abs(j - nf / 2) > 1.6 or r else "rett", (s1 - s0) * (j + .5) / nf, 58.0 if abs(j - nf / 2) > 1.6 or r else 57.7, 1.0 if abs(j - nf / 2) > 1.6 or r else 2.6, 1.9, VETRATA, .25, SERENA) for j in range(nf)]
    M.muro(W(s0, d0), W(s1, d0), zc0, zc1, INTON, fin(0, True)); M.muro(W(s1, d1), W(s0, d1), zc0, zc1, INTON, fin(0, False)); M.muro(W(s0, d1), W(s0, d0), zc0, zc1, INTON); M.muro(W(s1, d0), W(s1, d1), zc0, zc1, INTON); M.piano([W(s0, d0), W(s0, d1), W(s1, d1), W(s1, d0)], zc0, INTON, True); M.fascia([W(s0, d0), W(s1, d0)], zc0 - .1, .3, .2, SERENA, False)
    M.capanna(W(s0 - .3, (d0 + d1) / 2), W(s1 + .3, (d0 + d1) / 2), 2.3, 60.6, 61.9, COPPI, .5, INTON); M.w = 0
    # tetti bassi dietro il corridoio
    M.quad([*W(s1, -13.6), 56.4], [*W(c1 + 1, -13.6), 56.4], [*W(c1 + 1, d1), 57.8], [*W(s1, d1), 57.8], COPPI); M.quad([*W(c0 - .4, -13.6), 56.4], [*W(s0, -13.6), 56.4], [*W(s0, d1), 57.8], [*W(c0 - .4, d1), 57.8], COPPI); return M

# =============================================================================================== CHIESE
@monumento
def santacroce():
    U = np.array(IMP["SCroce"][0]); a, b = np.array([520.4, -468.1]), np.array([500.9, -505.0]); z = 48.4; L = lung(a, b); t = (b - a) / L; nr = np.array([t[1], -t[0]]); M = Mo("santacroce", 560, -515, z, (175, 32)); M.pan = (1.7, 3.0); W = lambda s, d=0: a + t * s + nr * d; o = 1.0
    c = L / 2; p = [(0, 0), (12.2, 12.4)]; zl, zc = 72.6, 84.6; F = [("ogiva", c, z + 1.4, 4.6, 10.2, LEGNO, 1.4, MARMO), ("ogiva", 6.6, z + 1.4, 3.2, 7.6, LEGNO, 1.1, MARMO), ("ogiva", L - 6.6, z + 1.4, 3.2, 7.6, LEGNO, 1.1, MARMO), ("ogiva", 6.6, z + 12.5, 2.2, 8.0, VETRATA, .8, MARMO), ("ogiva", L - 6.6, z + 12.5, 2.2, 8.0, VETRATA, .8, MARMO), ("tondo", c, z + 18.6, 6.6, 0, VETRATA, 1.0, MARMO)]
    M.muro(W(0, o), W(L, o), z - 1, zl, POLI, F, top=[(L, zl - 1), (L - 6.6, zl + 5.6), (L - 13, zl + .2), (L - 13, zc), (c, zc + 6.8), (13, zc), (13, zl + .2), (6.6, zl + 5.6), (0, zl - 1)]); M.muro(W(L, -1), W(0, -1), z, zl, MARMO, top=[(L, zl - 1), (L - 6.6, zl + 5.6), (L - 13, zl + .2), (L - 13, zc), (c, zc + 6.8), (13, zc), (13, zl + .2), (6.6, zl + 5.6), (0, zl - 1)])
    M.muro(W(0, -1), W(0, o), z - 1, zl - 1, POLI); M.muro(W(L, o), W(L, -1), z - 1, zl - 1, POLI); an = math.degrees(math.atan2(t[1], t[0]))
    for q, zt in ((0, 74), (13, 86.5), (L - 13, 86.5), (L, 74)): M.scatola(W(q, o), an, 1.9, 1.6, z - 1, zt, POLI); M.pinnacolo(*W(q, o), zt, 6.5, 1.0, MARMO, det=False)
    M.pinnacolo(*W(c, o), zc + 6.2, 3.6, .5, MARMO, det=False); M.pinnacolo(*W(6.6, o), zl + 5.2, 2.6, .4, MARMO); M.pinnacolo(*W(L - 6.6, o), zl + 5.2, 2.6, .4, MARMO)
    for f, h in ((F[0], 7.6), (F[1], 5.4), (F[2], 5.4)): w = f[3] + 2.4; zz = f[2] + f[4] - 3.0; M.muro(W(f[1] - w / 2, o + .5), W(f[1] + w / 2, o + .5), zz, zz + .1, MARMO, top=[(w, zz), (w / 2, zz + h), (0, zz)]); [M.colonna(*W(f[1] + g * (f[3] / 2 + .4 * j + .2), o + .15 * j), z + 1.3, f[2] + f[4] - f[3] * .87, .15, MARMO) for g in (-1, 1) for j in range(2)]
    for s0, z0, s1, z1 in ((13, zc, c, zc + 6.8), (c, zc + 6.8, L - 13, zc), (0, zl - 1, 6.6, zl + 5.6), (6.6, zl + 5.6, 13, zl), (L - 13, zl, L - 6.6, zl + 5.6), (L - 6.6, zl + 5.6, L, zl - 1)): M.quad([*W(s0, o + .5), z0 - .5], [*W(s1, o + .5), z1 - .5], [*W(s1, o + .5), z1 + .3], [*W(s0, o + .5), z0 + .3], MARMO); M.quad([*W(s0, o + .5), z0 + .3], [*W(s1, o + .5), z1 + .3], [*W(s1, -1.1), z1 + .3], [*W(s0, -1.1), z0 + .3], MARMO)
    for zz, h, sp in ((z + 11.4, .6, .45), (z + 17.8, .7, .5), (zc - 9.5 + 9, .6, .4)): M.fascia([W(0 if zz < zl else 13, o), W(L if zz < zl else L - 13, o)], zz, h, sp, MARMO, False)
    for k in range(7): r = [W(-1.2, 4.6 - k * .4 + .6), W(L + 1.2, 4.6 - k * .4 + .6), W(L + 1.2, 0), W(-1.2, 0)]; M.prisma(r[::-1] if Polygon(r).exterior.is_ccw is False else r, z - .8, z + .18 * (k + 1), LASTRE, LASTRE)
    IMPALCATI.append((np.array([W(-1.2, 2.9), W(L + 1.2, 2.9), W(L + 1.2, 0), W(-1.2, 0)]), z + 1.26)); IMPALCATI.append((np.array([W(-1.2, 4.1), W(L + 1.2, 4.1), W(L + 1.2, 2.9), W(-1.2, 2.9)]), z + .65)); M.w = 1; M.scatola(W(c, o + .5), an, 1.6, .15, zc + 1.8, zc + 3.4, VETRATA); M.w = 0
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
    F = [("arco", c, z + .5, 4.4, 9.4, LEGNO, 1.6, MARMO)] + [("arco", s, z + .9, 2.2, 5.4, SERENA, .7, MARMO) for s in (3.2, 6.7, 10.2, L - 10.2, L - 6.7, L - 3.2)]; M.muro(W(0, o), W(L, o), z - 1, z1, POLI, F)
    for s in (3.2, 6.7, 10.2, L - 10.2, L - 6.7, L - 3.2):
        for r in (1.35, 1.75): T = np.linspace(0, math.pi, 11); [M.quad(*[[*W(s + math.cos(h) * q, o + .05), z + 7.6 + math.sin(h) * q] for h, q in ((T[e], r - .2), (T[e], r), (T[e + 1], r), (T[e + 1], r - .2))], VETRATA if r > 1.5 else MARMO, det=True) for e in range(10)]
    for s in (.7, c - 4.0, c + 4.0, L - .7): M.colonna(*W(s, o + .35), z, z1, .52, SERENA, 12, MARMO)
    M.cornice([W(0, o), W(L, o)], z1, 1.1, .9, MARMO, False); M.pan = (1.75, 1.75); M.muro(W(0, o), W(L, o), z1 + .6, z2, POLI); M.cornice([W(0, o), W(L, o)], z2, .7, .6, MARMO, False); M.pan = (1.5, 2.4); q = 8.4
    M.muro(W(c - q, o), W(c + q, o), z2 + .5, z3, POLI, [("tondo", q, z2 + 1.4, 5.6, 0, VETRATA, .9, MARMO)]); M.cornice([W(c - q, o), W(c + q, o)], z3, .9, .7, MARMO, False)
    for s in (-q + .5, -q / 2 + .1, q / 2 - .1, q - .5): M.scatola(W(c + s, o + .12), 0, 1.0, .4, z2 + .6, z3, MARMO)
    M.muro(W(c - q - .6, o), W(c + q + .6, o), z3 + .8, z3 + .85, POLI, top=[(2 * q + 1.2, z3 + .8), (q + .6, z3 + 5.9), (0, z3 + .8)]); M.w = 1; T = np.linspace(0, 2 * math.pi, 20, endpoint=False); M.tri([[*W(c + math.cos(h) * 1.15, o + .06), z3 + 2.6 + math.sin(h) * 1.15] for h in T], np.c_[np.cos(T), np.sin(T)], ORO, earcut.triangulate_float64(np.c_[np.cos(T), np.sin(T)], np.array([20], np.uint32))); M.w = 0
    for s0, zz0, s1, zz1 in ((c - q - .8, z3 + .8, c, z3 + 6.1), (c, z3 + 6.1, c + q + .8, z3 + .8)): M.quad([*W(s0, o + .5), zz0 - .3], [*W(s1, o + .5), zz1 - .3], [*W(s1, o + .5), zz1 + .35], [*W(s0, o + .5), zz0 + .35], MARMO); M.quad([*W(s0, o + .5), zz0 + .35], [*W(s1, o + .5), zz1 + .35], [*W(s1, -.8), zz1 + .35], [*W(s0, -.8), zz0 + .35], MARMO)
    for sg in (-1, 1):                                # volute
        e = c + sg * (q + .1); far = c + sg * (L / 2 - .3); pr = [(e, z2 + .6), (far, z2 + .6), (far, z2 + 2.6), (far - sg * 1.2, z2 + 4.4), (far - sg * 3.4, z2 + 5.2), (far - sg * 5.0, z2 + 6.6), (far - sg * 6.2, z2 + 8.8), (e, z2 + 10.6)]; P = np.array([[*W(s, o), y] for s, y in pr]); I = earcut.triangulate_float64(np.array(pr), np.array([len(pr)], np.uint32)); M.tri(P, np.array(pr) - [0, z], POLI, I, np.array([*nr, 0])); M.tri(P - np.array([*(nr * 1.0), 0]), np.array(pr) - [0, z], MARMO, I, np.array([*-nr, 0])); [M.quad(P[i], P[i + 1], P[i + 1] - [*(nr * 1.0), 0], P[i] - [*(nr * 1.0), 0], MARMO) for i in range(1, 7)]
        cc = W(far - sg * 2.9, o + .08); T = np.linspace(0, 2 * math.pi, 18, endpoint=False); [M.tri([[*(cc + t * math.cos(h) * r + nr * .02 * k), z2 + 2.9 + math.sin(h) * r] for h in T], np.c_[np.cos(T), np.sin(T)], mm, earcut.triangulate_float64(np.c_[np.cos(T), np.sin(T)], np.array([18], np.uint32)), det=True) for k, (r, mm) in enumerate(((1.75, MARMO), (1.35, VETRATA), (.9, MARMO), (.45, VETRATA)))]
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
    F = [("rett", c + (k - 2) * L / 5.15, z + .3, 1.7, 3.7, LEGNO, .35, MARMO) for k in (0, 2, 4)]; M.muro(W(0, .3), W(L, .3), z - 1, z1, POLI, F)
    for k in range(6): M.colonna(*W(.45 + k * (L - .9) / 5, .55), z, z + 4.9, .24, VETRATA if False else SERENA, 10, MARMO)
    for k in range(5): s = .45 + (k + .5) * (L - .9) / 5; T = np.linspace(0, math.pi, 13); [M.quad(*[[*W(s + math.cos(h) * r, .5), z + 5.0 + math.sin(h) * r] for h, r in ((T[e], 1.55), (T[e], 2.0), (T[e + 1], 2.0), (T[e + 1], 1.55))], MARMO) for e in range(12)]
    M.cornice([W(0, .3), W(L, .3)], z1, .7, .5, MARMO, False); q = 5.6; M.pan = (1.1, 2.0); M.muro(W(c - q, .3), W(c + q, .3), z1 + .5, z2, POLI, [("rett", q, z1 + 1.6, 1.3, 2.4, VETRATA, .3, MARMO)]); M.w = 1; M.muro(W(c - 1.5, .36), W(c + 1.5, .36), z1 + 5.2, z1 + 8.2, ORO); M.w = 0
    for s in (-q + .3, -q / 3, q / 3, q - .3): M.scatola(W(c + s, .4), math.degrees(math.atan2(t[1], t[0])), .5, .3, z1 + .6, z2, MARMO)
    M.cornice([W(c - q, .3), W(c + q, .3)], z2, .6, .5, MARMO, False); M.pan = (.9, 1.2); M.muro(W(c - q, .3), W(c + q, .3), z2 + .5, z2 + .55, POLI, top=[(2 * q, z2 + .5), (q, z2 + 4.6), (0, z2 + .5)])
    for sg in (-1, 1): p0, p1 = c + sg * (L / 2), c + sg * q; pr = [(p0, z1 + .5), (p1, z1 + .5), (p1, z1 + 5.6)]; P = [[*W(s, .3), y] for s, y in pr]; M.tri(P, [[s, y - z] for s, y in pr], POLI, [0, 1, 2] if sg < 0 else [1, 0, 2]); M.tri([[*W(s, -.6), y] for s, y in pr], [[s, y - z] for s, y in pr], PIETRA, [1, 0, 2] if sg < 0 else [0, 1, 2]); M.quad([*W(p0, .7), z1 + .6], [*W(p1, .7), z1 + 5.8], [*W(p1, -.7), z1 + 5.8], [*W(p0, -.7), z1 + .6], MARMO)
    for s0, y0, s1, y1 in ((c - q - .3, z2 + .5, c, z2 + 4.9), (c, z2 + 4.9, c + q + .3, z2 + .5)): M.quad([*W(s0, .7), y0 - .1], [*W(s1, .7), y1 - .1], [*W(s1, .7), y1 + .3], [*W(s0, .7), y0 + .3], MARMO); M.quad([*W(s0, .7), y0 + .3], [*W(s1, .7), y1 + .3], [*W(s1, -.8), y1 + .3], [*W(s0, -.8), y0 + .3], MARMO)
    M.muro(W(c + q, -.6), W(c - q, -.6), z1, z2 + .5, PIETRA, top=[(2 * q, z2 + .5), (q, z2 + 4.6), (0, z2 + .5)]); M.scatola(W(c, 0), 0, .5, .5, z2 + 4.8, z2 + 5.6, ORO); M.sfera(*W(c, 0), z2 + 5.9, .4, ORO)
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

def raster(P, x0, n1, w, h):
    from rasterio import features; from rasterio.transform import from_origin
    return features.rasterize([(Polygon(P), 1)], (h, w), transform=from_origin(x0, n1, 1, 1), all_touched=True).astype(bool)
if __name__ == "__main__":
    t0 = time.time(); q = sys.argv[1:] or list(FATTI); tot = 0; idx = {}; fidx = f"{CACHE}/monumenti.json"
    for k in q:
        M = FATTI[k](); a = M.array(); y = a["p"][:, 1] * M.k; f = f"m_{k}.fz"; b = scrivi(f"{PUB}/{f}", {x: (a[x], "ds" if x in "pui" else "d") for x in a}, {"c": [M.cx, M.cn], "k": M.k, "b": M.base}); idx[k] = (k, M.cx, M.cn, round(float(y.min()), 1), round(float(y.max()), 1), b); tot += b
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
    print("totale", round(tot / 1e6, 2), "MB")
