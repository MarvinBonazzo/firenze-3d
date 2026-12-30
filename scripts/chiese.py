"""Pezzi comuni per chiese e loggiati: fronte con la foto vera, portico brunelleschiano percorribile, avelli, aiuole.
Convenzione: W(s, d) = punto a s metri da sinistra (guardando il fronte) e d metri VERSO l'esterno."""
import json, math, numpy as np, mapbox_earcut as earcut
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from modello import *
from comune import CACHE
OCRA, ROSSO, CREMA, VERDEC, CELESTE, LEGNOS, MROSSO, SIENA = 96, 97, 98, 99, 100, 101, 102, 103
FV = json.load(open(f"{CACHE}/palazzi.json")); NB = len(json.load(open(f"{CACHE}/botteghe.json")))
def telaio(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); L = math.hypot(*(b - a)); t = (b - a) / L; nr = np.array([t[1], -t[0]]); return L, t, nr, math.degrees(math.atan2(t[1], t[0])), (lambda s, d=0.: a + t * s + nr * d)
def poli(M, W, nr, G, d, z, m, u0=0., verso=1, w=None):
    """un poligono (s, v) steso sul piano a distanza d dal fronte"""
    for g in getattr(G, "geoms", [G]):
        if g.geom_type != "Polygon" or g.area < 1e-3: continue
        g = orient(g); R = [np.array(g.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in g.interiors]; V = np.concatenate(R); I = earcut.triangulate_float64(V, np.cumsum([len(r) for r in R]).astype(np.uint32)); I = I if verso > 0 else np.asarray(I)[::-1]
        M.tri([[*W(s, d), z + v] for s, v in V], [[s - u0, v] for s, v in V], m, I, np.array([nr[0] * verso, nr[1] * verso, 0.]), w)
def fronte(M, pezzi, a, b, z, prof, o=.4, dietro=.8, mt=COPPI, mf=PIETRA, cornici=(), gronda=0., w=None):
    """facciata: pezzi = [(foto, inizio del riquadro della foto, da, a)], prof = sagoma (s, v) in senso orario da sinistra in basso"""
    L, t, nr, AN, W = telaio(a, b); G = Polygon(prof).buffer(0)
    for k, s0, sa, sb in pezzi: M.ext = (0, 0, NB + FV[k]["i"], 0); poli(M, W, nr, G.intersection(box(sa, -5, sb, 99)), o, z, BOTTEGA, s0)
    poli(M, W, nr, G, -dietro, z, mf, verso=-1, w=w); R = np.array(orient(G).exterior.coords)[::-1]
    for (s0, v0), (s1, v1) in zip(R[:-1], R[1:]):          # spessore: spioventi col tetto, fianchi di muro
        if max(v0, v1) < .2: continue
        su = abs(s1 - s0) > .25; e = gronda if su else 0.
        P = [[*W(s0, o + e), z + v0], [*W(s1, o + e), z + v1], [*W(s1, -dietro), z + v1], [*W(s0, -dietro), z + v0]]; M.quad(*P, mt if su else mf, w=None if su else w)
        if su and e: M.quad([*W(s0, o + e), z + v0 - .28], [*W(s1, o + e), z + v1 - .28], [*W(s1, o + e), z + v1], [*W(s0, o + e), z + v0], mf, w=w); M.quad([*W(s0, o), z + v0 - .28], [*W(s1, o), z + v1 - .28], [*W(s1, o + e), z + v1 - .28], [*W(s0, o + e), z + v0 - .28], mf, w=w)
    for c in cornici:          # cornicioni: sporgono davvero, con davanti la loro foto
        s0, s1, v0, v1, sp = c[:5]; m_, w_ = c[5:] if len(c) > 5 else (mf, w)
        for k, u0, sa, sb in pezzi:
            x0, x1 = max(s0, sa), min(s1, sb)
            if x1 - x0 > .05: M.ext = (0, 0, NB + FV[k]["i"], 0); poli(M, W, nr, box(x0, v0, x1, v1), o + sp, z, BOTTEGA, u0)
        A, B, C, D = W(s0, o + sp), W(s1, o + sp), W(s1, o), W(s0, o); M.muro(D, A, z + v0, z + v1, m_, w=w_); M.muro(B, C, z + v0, z + v1, m_, w=w_); M.piano([A, B, C, D], z + v1, m_, w=w_); M.piano([A, B, C, D], z + v0, m_, True, w=w_)
    return W
def anello(M, W, s, z, r0, r1, d, m, n=14, w=None, a0=0., a1=math.pi, alt=None):
    """ghiera d'arco vista di fronte; alt = secondo materiale alternato a conci"""
    A = np.linspace(a0, a1, n + 1); P = lambda r, g: [*W(s - r * math.cos(g), d), z + r * math.sin(g)]
    for i, (g0, g1) in enumerate(zip(A[:-1], A[1:])): mm, ww = (alt if alt and i % 2 else (m, w)); M.quad(P(r0, g1), P(r1, g1), P(r1, g0), P(r0, g0), mm, w=ww)
    for g0, g1 in zip(A[:-1], A[1:]): M.quad(P(r0, g0)[:2] + [P(r0, g0)[2]], P(r0, g1), [*W(s - r0 * math.cos(g1), d - .12), z + r0 * math.sin(g1)], [*W(s - r0 * math.cos(g0), d - .12), z + r0 * math.sin(g0)], m, w=w)
def disco(M, W, nr, s, z, r, d, m, w=None, n=18):
    A = np.linspace(0, 2 * math.pi, n, endpoint=False); poli(M, W, nr, Polygon([(s + r * math.cos(g), r * math.sin(g)) for g in A]), d, z, m, w=w)
def finestra(M, W, AN, s, z, w, h, m=SERENA, timp=True, d=0.):
    """mostra in pietra: stipiti, davanzale, architrave, timpano"""
    for e in (-1, 1): M.scatola(W(s + e * (w / 2 + .13), d + .05), AN, .26, .14, z - .05, z + h, m)
    M.scatola(W(s, d + .1), AN, w + .8, .3, z - .3, z - .05, m); M.scatola(W(s, d + .07), AN, w + .55, .2, z + h, z + h + .3, m); M.scatola(W(s, d + .13), AN, w + .9, .34, z + h + .3, z + h + .44, m)
    if timp:
        k = w / 2 + .42; T = [W(s - k, d + .22), W(s + k, d + .22), W(s, d + .22)]; h0 = z + h + .44; M.tri([[*T[0], h0], [*T[1], h0], [*T[2], h0 + k * .42]], [[0, 0], [1, 0], [.5, .5]], m, [0, 1, 2], np.array([*(W(0, 1) - W(0, 0)), 0.]))
        for e in (-1, 1): p, q = W(s + e * k, d + .22), W(s, d + .22); p2, q2 = W(s + e * k, d), W(s, d); P = [[*p, h0], [*q, h0 + k * .42], [*q2, h0 + k * .42], [*p2, h0]]; M.quad(*(P if e < 0 else P[::-1]), m)
def loggiato(M, a, b, n, z, zg, eave, LIB, IMP, BLO, LUM, marg=1.1, hs=5.0, DP=6.0, tondi=True, piano2=True, wm=None, gradini=True, porte=(), lato=(True, True), fregio=False, terra=None, persiane=False):
    """portico alla Brunelleschi scavato nel palazzo: n archi su colonne, volte a vela, tondi robbiani, piano nobile con finestre a timpano.
    z = pavimento del portico, zg = terreno davanti, eave = gronda (tutte quote assolute)"""
    L, t, nr, AN, W = telaio(a, b); q = (L - 2 * marg) / n; R = q / 2 - .27; zi = z + hs; zc = zi + R; w = CREMA if wm is None else wm; M.w = w; c = [marg + q * (j + .5) for j in range(n)]
    fo = [("arco", s, zi, 2 * R, R, None, .55) for s in c]; M.muro2(W(0), W(L), zi, zc + 1.6, INTON, fo, .55); f2 = []
    zf = zc + 1.55; hf = min(2.15, (eave - zf - 1.4) * .62)
    if piano2: f2 = [("rett", s, zf + 1.0, 1.25, hf, VETRATA, .28, SERENA) for s in c]
    M.muro(W(0), W(L), zc + 1.6, eave, INTON, f2); M.w = 0
    for s in c:
        anello(M, W, s, zi, R - .02, R + .40, .07, SERENA); anello(M, W, s, zi, R + .30, R + .42, .13, SERENA); anello(M, lambda x, d: W(L - x, -.55 - d), L - s, zi, R - .02, R + .30, .04, SERENA)
        if piano2: finestra(M, W, AN, s, zf + 1.0, 1.25, hf)
    if fregio:          # Annunziata: paraste giganti, fregio scuro con l'iscrizione, cornicione, attico chiaro, baldacchino sull'arco di mezzo
        y = eave - 4.0; M.fascia([W(0), W(L)], y, .42, .16, SERENA, False); poli(M, W, nr, box(0, y + .42, L, eave - 2.0), .1, 0, SERENA); M.cornice([W(0), W(L)], eave - 2.05, .95, .95, SERENA, False)
        for s in (.85, L - .85): M.scatola(W(s, .12), AN, 1.55, .5, z, y, SERENA); M.scatola(W(s, .16), AN, 1.8, .65, z, z + .5, SERENA); M.scatola(W(s, .16), AN, 1.85, .7, y - .95, y - .02, SERENA); [M.scatola(W(s + e * .38, .38), AN, .1, .06, z + 1.2, y - 1.3, PIETRA) for e in (-1, 0, 1)]
        for s in c: M.scatola(W(s, .1), AN, .34, .34, zc - .05, zc + .75, SERENA)
        m_ = c[n // 2]; A = np.linspace(0, math.pi, 15); r1, r2 = R + .5, R + .95; anello(M, W, m_, zi + .35, r1, r2, 1.3, INTON, 14, w=OCRA)
        for g0, g1 in zip(A[:-1], A[1:]): q_ = lambda r, g, d: [*W(m_ - r * math.cos(g), d), zi + .35 + r * math.sin(g)]; M.quad(q_(r2, g0, 1.4), q_(r2, g1, 1.4), q_(r2, g1, 0), q_(r2, g0, 0), PIOMBO); M.quad(q_(r1, g0, 0), q_(r1, g1, 0), q_(r1, g1, 1.3), q_(r1, g0, 1.3), INTON, w=OCRA)
    else: M.fascia([W(0), W(L)], zc + .62, .55, .10, SERENA, False); M.cornice([W(0), W(L)], zc + 1.17, .42, .34, SERENA, False)
    if persiane and piano2:
        for s in c: [M.scatola(W(s + e * .98, .06), AN, .62, .07, zf + 1.0, zf + 1.0 + hf, PIOMBO) for e in (-1, 1)]
    if tondi:
        for j in range(n + 1): s = min(max(marg + q * j, .75), L - .75); disco(M, W, nr, s, zi + R * .80, .60, .06, INTON, w=CREMA); disco(M, W, nr, s, zi + R * .80, .52, .09, INTON, w=CELESTE if terra is None else terra); p = W(s, .12); None if terra is not None else (M.sfera(p[0], p[1], zi + R * .80 + .17, .11, STATUA, 6), M.scatola(p, AN, .2, .1, zi + R * .80 - .32, zi + R * .80 + .1, STATUA))
    col = [marg + q * j for j in range(1, n)]
    for s in col:
        p = W(s, -.28); M.scatola(p, AN, .74, .74, z, z + .16, SERENA); M.tornio(p[0], p[1], [(.36, z + .16), (.37, z + .26), (.31, z + .34), (.30, z + .42), (.285, z + hs * .5), (.25, zi - 1.05), (.28, zi - 1.0), (.25, zi - .96), (.30, zi - .62), (.42, zi - .42)], 14, SERENA); M.scatola(p, AN, .80, .80, zi - .42, zi - .34, SERENA); M.scatola(p, AN, .66, .60, zi - .34, zi - .08, SERENA); M.scatola(p, AN, .78, .70, zi - .08, zi + .02, SERENA)
        BLO.append(rettangolo(p, AN, .75, .75))
    for i, (s0, s1) in enumerate(((0., marg - .02 + .27), (L - marg - .27 + .02, L))):          # pilastri d'angolo con lesena
        c0 = (s0 + s1) / 2; M.w = w; M.prisma([W(s0, 0), W(s1, 0), W(s1, -.55), W(s0, -.55)], z - 1.5, zi + .02, INTON); M.w = 0; M.scatola(W(c0, .05), AN, .74, .14, z, zi + R * .1, SERENA); M.scatola(W(c0, .09), AN, .92, .2, zi - .5, zi, SERENA); BLO.append([W(s0, .1), W(s1, .1), W(s1, -.7), W(s0, -.7)])
    # volte a vela, archi trasversali, peducci, parete di fondo
    k = 8; g = np.linspace(-1, 1, k + 1); Ri = R; D0, D1 = -.55, -DP
    for j, s in enumerate(c):
        V, U, N, I = [], [], [], []; ha = q / 2
        for v in g:
            for u in g: h = math.sqrt(max(2 - u * u - v * v, 0.)); V.append([*W(s + u * ha, (D0 + D1) / 2 - v * (D0 - D1) / 2), zi - .02 + Ri * h * .985]); U.append([u * 2, v * 2]); m_ = t * u * .9 - nr * v * .9; N.append([-m_[0], -m_[1], -h - .25])
        for i in range(k):
            for e in range(k): a0 = i * (k + 1) + e; I += [a0, a0 + 1, a0 + k + 2, a0, a0 + k + 2, a0 + k + 1]
        N = np.array(N); N /= np.linalg.norm(N, axis=1, keepdims=True); V = np.array(V); T = np.array(I).reshape(-1, 3); nv = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); T = T if nv[:, 2].sum() < 0 else T[:, ::-1]; M.tri(V, U, INTON, T.ravel(), N, w)
        LUM.append((*W(s, -DP / 2), z + 4.2)); p = W(s, -DP / 2); M.sfera(p[0], p[1], z + 4.6, .16, OROLOGIO, 8, w=1); M.scatola(p, AN, .02, .02, z + 4.7, zi + R * 1.3, PIOMBO)
    dw = {j: 1 for j in porte}; f = []
    for j, s in enumerate(c):
        if j in dw: f.append(("rett", L - s, z + .02, 2.0, 3.7, LEGNO, .3, SERENA)); finestra(M, lambda x, d=0.: W(x, -DP + d), AN, s, z + .02, 2.0, 3.7)
        elif j % 2 == 0: f.append(("rett", L - s, z + 1.9, 1.1, 1.7, VETRATA, .3, SERENA)); finestra(M, lambda x, d=0.: W(x, -DP + d), AN, s, z + 1.9, 1.1, 1.7, timp=False)
    f = [(x[0], L - x[1]) + x[2:] for x in f]; M.muro(W(0, -DP), W(L, -DP), z - .5, zi + R * 1.02, INTON, f, w=w)
    for s in [marg * .5] + col + [L - marg * .5]:
        p = W(s, -DP + .12); M.scatola(p, AN, .62, .26, zi - .55, zi - .05, SERENA); anello(M, lambda x, d: W(s - d, x), -(DP + .55) / 2, zi, (DP - .55) / 2 - .02, (DP - .55) / 2 + .26, 0., SERENA) if False else None
    for e, s in ((0, 0.), (1, L)):          # testate del portico
        if lato[e]: p0, p1 = W(s, -.5), W(s, -DP); M.muro(*((p1, p0) if e else (p0, p1))[::-1], z - .5, zi + R * 1.02, INTON, w=w)
    pv = [W(0, 0), W(L, 0), W(L, -DP), W(0, -DP)]; M.piano(pv, z, LASTRE); M.muro(W(0, 0), W(L, 0), min(zg, z) - .6, z, SERENA)
    ng = max(0, int(round((z - zg) / .155))) if gradini else 0
    for i in range(ng): zz = z - .155 * (i + 1); d = .36 * (i + 1); Pn = [W(0, d - .36), W(L, d - .36), W(L, d), W(0, d)]; M.muro(W(0, d), W(L, d), zz - .5, zz, SERENA); M.piano(Pn, zz, SERENA); [M.muro(*x, zz - .5, zz, SERENA) for x in ((W(0, d - .36), W(0, d)), (W(L, d), W(L, d - .36)))]; IMP.append((np.array([W(.0, d - .36), W(L, d - .36), W(L, d), W(0, d)]), zz))
    IMP.append((np.array([W(.1, 0), W(L - .1, 0), W(L - .1, -DP + .1), W(.1, -DP + .1)]), z)); LIB.append([W(marg + .3, 1.0), W(L - marg - .3, 1.0), W(L - marg - .3, -DP + .35), W(marg + .3, -DP + .35)]); LIB.append([W(.5, -.9), W(L - .5, -.9), W(L - .5, -DP + .35), W(.5, -DP + .35)])
    return W
def parete(M, a, b, z0, z1, fin=(), w=CREMA, lesene=(), fasce=()):
    """muro intonacato con finestre incorniciate: fin = (s, quota, larghezza, altezza, timpano, fondo)"""
    L, t, nr, AN, W = telaio(a, b); M.muro(W(0), W(L), z0, z1, INTON, [("rett", s, zz, l, h, f, .28, SERENA) for s, zz, l, h, tp, f in fin], w=w); [finestra(M, W, AN, s, zz, l, h, timp=tp) for s, zz, l, h, tp, f in fin]
    for s in lesene: M.scatola(W(s, .06), AN, .9, .16, z0, z1 - .4, SERENA)
    for zz in fasce: M.cornice([W(0), W(L)], zz, .42, .3, SERENA, False)
    return W
def aiuola(M, ring, ter, alt=.42):
    """prato vero con siepe bassa e archetti di ferro intorno"""
    P = orient(Polygon(ring)); I = P.buffer(-.75, join_style=2); R = np.array(P.exterior.segmentize(2.5).coords)[:-1]; h = lambda p: float(ter(p[0], p[1]))
    Q = np.array(I.segmentize(3.).exterior.coords)[:-1]; T = np.asarray(earcut.triangulate_float64(Q, np.array([len(Q)], np.uint32))); M.tri([[*p, h(p) + .13] for p in Q], Q - np.floor(Q.min(0) / 200) * 200, PRATO, T, np.array([0, 0, 1.]))
    k = len(R); e = P.buffer(-.12, join_style=2); E = lambda p, d: np.array(p)
    N = np.roll(R, -1, 0) - np.roll(R, 1, 0); N = np.c_[-N[:, 1], N[:, 0]] / np.maximum(np.hypot(*N.T), 1e-6)[:, None]          # verso l'interno
    for i in range(k):
        j = (i + 1) % k; a, b = R[i], R[j]; l = math.hypot(*(b - a)); ha, hb = h(a), h(b)
        if l < .05: continue
        M.quad([*a, ha - .1], [*b, hb - .1], [*b, hb + .12], [*a, ha + .12], SERENA); a1, b1 = a + N[i] * .14, b + N[j] * .14; M.quad([*a, ha + .12], [*b, hb + .12], [*b1, hb + .12], [*a1, ha + .12], SERENA)
        a2, b2 = a + N[i] * .72, b + N[j] * .72; am, bm = a + N[i] * .24, b + N[j] * .24; ax, bx = a + N[i] * .62, b + N[j] * .62
        M.quad([*a1, ha + .1], [*b1, hb + .1], [*bm, hb + alt], [*am, ha + alt], PRATO, w=1); M.quad([*am, ha + alt], [*bm, hb + alt], [*bx, hb + alt], [*ax, ha + alt], PRATO, w=1); M.quad([*ax, ha + alt], [*bx, hb + alt], [*b2, hb + .1], [*a2, ha + .1], PRATO, w=1)
        m = max(1, int(round(l / .62))); tt = (b - a) / l
        for q in range(m):          # archetti intrecciati
            c = a + tt * (l * (q + .5) / m); zc = h(c) + .1; r = l / m * .72; A = np.linspace(0, math.pi, 7); nn = np.array([tt[1], -tt[0]]); p = [(c + tt * r * math.cos(g_) - nn * .05, zc + .52 * math.sin(g_)) for g_ in A]
            for (u, zu), (v, zv) in zip(p[:-1], p[1:]): M.quad([*u, zu - .014], [*v, zv - .014], [*v, zv + .014], [*u, zu + .014], PIOMBO, det=True); M.quad([*v, zv - .014], [*u, zu - .014], [*u, zu + .014], [*v, zv + .014], PIOMBO, det=True)
def obelisco(M, x, n, g, BLO, ang=4.):
    """obelischi del palio dei cocchi (1608): marmo mischio su quattro tartarughe di bronzo, giglio in cima"""
    Q = lambda r, z0, z1, m, r1=None: M.scatola((x, n), ang, r * 2, r * 2, z0, z1, m)
    Q(2.0, g - .3, g + .16, SERENA); Q(1.6, g - .3, g + .34, SERENA); Q(1.12, g + .34, g + .62, SERENA); Q(.98, g + .62, g + .8, SERENA); Q(.86, g + .8, g + 2.35, SERENA); [M.scatola(np.array([x, n]) + .87 * np.array([math.cos(R_(ang + 90 * k)), math.sin(R_(ang + 90 * k))]), ang + 90 * k, .05, 1.2, g + 1.0, g + 2.15, SERENA) for k in range(4)]; Q(.98, g + 2.35, g + 2.5, SERENA); Q(1.1, g + 2.5, g + 2.68, SERENA)
    for i in (-1, 1):
        for j in (-1, 1):
            c = np.array([x, n]) + np.array([math.cos(R_(ang)) * i - math.sin(R_(ang)) * j, math.sin(R_(ang)) * i + math.cos(R_(ang)) * j]) * .60; M.tornio(c[0], c[1], [(.30, g + 2.68), (.31, g + 2.78), (.24, g + 2.92), (.10, g + 3.02), (.02, g + 3.04)], 9, PIOMBO); o_ = (c - [x, n]); o_ /= np.linalg.norm(o_); p = c + o_ * .33; M.sfera(p[0], p[1], g + 2.80, .085, PIOMBO, 6)
    M.tornio(x, n, [(1.02, g + 3.0), (1.02, g + 3.12), (.98, g + 3.14), (.42, g + 10.2), (.02, g + 10.75)], 4, MARMO, 45 + ang, False); M.tornio(x, n, [(.07, g + 10.6), (.06, g + 10.95), (.14, g + 11.0), (.05, g + 11.05)], 7, PIOMBO); p = np.array([math.cos(R_(ang)), math.sin(R_(ang))])
    M.tornio(x, n, [(.03, g + 11.05), (.12, g + 11.3), (.02, g + 11.65)], 6, PIOMBO)
    for e in (-1, 1):
        for (r0, z0), (r1, z1) in zip(((.04, 11.08), (.20, 11.28), (.32, 11.26)), ((.20, 11.28), (.32, 11.26), (.30, 11.12))): a_, b_ = np.array([x, n]) + p * e * r0, np.array([x, n]) + p * e * r1; m_ = (a_ + b_) / 2; M.scatola(m_, ang, abs(r1 - r0) + .07, .07, g + min(z0, z1) - .04, g + max(z0, z1) + .04, PIOMBO)
    BLO.append(rettangolo((x, n), ang, 2.3, 2.3))
def avelli(M, a, b, z, BLO, alt=5.0, passo=2.95):
    """muro del cimitero vecchio: arcosoli gotici a conci bianchi e verdi, ognuno con la sua tomba"""
    L, t, nr, AN, W = telaio(a, b); n = max(1, int(round(L / passo))); q = L / n; r = q / 2 - .42; zi = z + 2.0; c = [q * (j + .5) for j in range(n)]
    M.muro(W(0), W(L), z - .8, z + alt, MARMO, [("arco", s, z + 1.05, 2 * r, .95 + r, None, .75) for s in c]); M.w = SIENA; M.muro(W(0, -.75), W(L, -.75), z, z + alt, INTON, w=CREMA); M.w = 0
    for s in c:
        anello(M, W, s, zi, r, r + .40, .02, MARMO, 13, alt=(INTON, VERDEC)); p = W(s, -.28); M.scatola(p, AN, 2 * r + .1, .95, z + .2, z + 1.05, MARMO); poli(M, W, nr, box(s - r * .8, .35, s + r * .8, .88), .205, z, INTON, w=VERDEC); disco(M, W, nr, s, z + .62, .24, .215, MARMO)
        for e in (-1, 1): poli(M, W, nr, box(s + e * (r + .2) - .13, 1.1, s + e * (r + .2) + .13, 2.0), .02, z, INTON, w=VERDEC)
    for j in range(n + 1): s = min(max(q * j, .1), L - .1); disco(M, W, nr, min(max(s, .3), L - .3), zi + r + .15, .2, .02, INTON, w=VERDEC)
    for v, h in ((.98, .1), (alt - 1.05, .12), (alt - .42, .12)): poli(M, W, nr, box(0, v, L, v + h), .02, z, INTON, w=VERDEC)
    M.cornice([W(0), W(L)], z + alt - .28, .3, .26, MARMO, False); M.muro(W(L, -1.1), W(0, -1.1), z - .8, z + alt, PIETRA); M.piano([W(0, .1), W(L, .1), W(L, -1.1), W(0, -1.1)], z + alt + .03, SERENA)
    M.scatola(W(L / 2, .5), AN, L, .5, z - .4, z + .4, SERENA); BLO.append([W(0, .7), W(L, .7), W(L, -1.1), W(0, -1.1)])

def palazzo(M, a, b, z, eave, n, piani, m=INTON, w=CREMA, porta=None, bugne=0., o=.35, dietro=.5, marg=1.2, cantoni=True, alt_corn=.9):
    """fronte di palazzo a mano davanti al muro esistente: piani = [(quota finestra, larghezza, altezza, timpano, marcapiano)] da terra"""
    L, t, nr, AN, W = telaio(a, b); q = (L - 2 * marg) / n; c = [marg + q * (j + .5) for j in range(n)]; f = []
    for i, (v, l, h, tp, mk) in enumerate(piani):
        for j, s in enumerate(c):
            if i == 0 and porta is not None and j == porta: f.append(("arco", s, z + .05, 2.5, 4.6, LEGNO, .3, SERENA)); continue
            f.append(("rett", s, z + v, l, h, VETRATA, .28, SERENA)); finestra(M, W, AN, s, z + v, l, h, timp=tp, d=o)
        if mk: M.cornice([W(0, o), W(L, o)], z + mk, .4, .28, SERENA, False)
    M.muro(W(0, o), W(L, o), z - .8, eave, m, f, w=w); M.muro(W(L, o), W(L, -dietro), z - .8, eave, m, w=w); M.muro(W(0, -dietro), W(0, o), z - .8, eave, m, w=w)
    if porta is not None: s = c[porta]; anello(M, W, s, z + 3.4, 1.22, 1.75, o + .08, SERENA); [M.scatola(W(s + e * 1.5, o + .05), AN, .52, .2, z, z + 3.45, SERENA) for e in (-1, 1)]
    if cantoni:
        k = int((eave - z) / .55)
        for i in range(k):
            for e, s in ((1, 0.), (-1, L)): l = 1.15 if i % 2 else .8; M.scatola(W(s + e * l / 2, o + .04), AN, l, .14, z + i * .55 + .03, z + (i + 1) * .55 - .03, SERENA)
    M.cornice([W(0, o), W(L, o)], eave - alt_corn, alt_corn, .85, SERENA, False); M.piano([W(0, o + .85), W(L, o + .85), W(L, -dietro), W(0, -dietro)], eave + .05, COPPI)
    return W
