"""Terreno come viene disegnato: vicino ai muri la rampa di traverso, larga tre o quattro metri nel rilievo a maglie di un metro, diventa uno scalino"""
import os, pickle, heapq, numpy as np, numba as nb
from scipy import ndimage as ndi
from comune import cache, CACHE, VW, VH, VX0, VN1
def spallette(t, acqua):
    """parapetti dell'Arno: muri sottili con la strada da una parte e il salto dall'altra. Da' indice, poligono"""
    from shapely.geometry import Polygon
    pix = lambda A, V: A[np.clip((VN1 - V[:, 1]).astype(int), 0, VH - 1), np.clip((V[:, 0] - VX0).astype(int), 0, VW - 1)]; dac = ndi.distance_transform_edt(~acqua.astype(bool)); mn = ndi.minimum_filter(t, 9); R = {}
    for q, (L, top, bot, tipo, fori) in enumerate(pickle.load(open(f"{CACHE}/muri.pkl", "rb"))["muri"]):
        L = np.asarray(L, float); c = L.mean(0)
        if len(L) < 4 or not (VX0 + 9 < c[0] < VX0 + VW - 9 and VN1 - VH + 9 < c[1] < VN1 - 9): continue
        P = Polygon(L)
        if P.length > 12 and 2 * P.area / P.length < 1.6 and pix(dac, L).min() < 30 and np.median(np.asarray(top, float) - pix(mn, L)) > 3: R[q] = P
    return R, dac
def terreno_netto():
    c = cache("terreno"); t = c["dtm"].astype(np.float32).copy(); mur = np.load(f"{CACHE}/suolo_tmp.npz")["murm"].reshape(VH, 2, VW, 2).any((1, 3)); vic = ndi.binary_dilation(mur, iterations=3)
    sel = vic & (ndi.maximum_filter(t, 5) - ndi.minimum_filter(t, 5) > .8)
    for _ in range(3): a, b = ndi.minimum_filter(t, 3), ndi.maximum_filter(t, 3); t = np.where(sel, np.where(t < (a + b) / 2, a, b), t)
    # lungarni: la strada resta piana fino al parapetto, il salto sta tutto sotto il muro
    from rasterio import features; from rasterio.transform import from_origin
    S, dac = spallette(t, c["acqua"]); tr = from_origin(VX0, VN1, 1, 1); m = features.rasterize([(P.buffer(.22), 1) for P in S.values()], (VH, VW), transform=tr).astype(bool)          # solo le celle davvero sotto il muro: ne basta una fila
    d, (i, j) = ndi.distance_transform_edt(~m, return_indices=True); str_ = ndi.percentile_filter(t, 85, 9); terra = (d > 0) & (d <= 4.5) & (dac > dac[i, j] + .3) & (str_ - t > .05) & (str_ - t < 9); r_, c_ = np.nonzero((d > 0) & (d <= 4.5) & (str_ - t > .05) & (str_ - t < 9)); w_ = np.c_[i[r_, c_], j[r_, c_]]; u_ = np.c_[r_, c_] - w_; u_ = u_ / np.hypot(*u_.T)[:, None]          # il lato della strada e' quello che, cinque metri piu' in la', e' piu' alto
    q_ = lambda k: t[np.clip(np.round(w_[:, 0] + u_[:, 0] * k).astype(int), 0, VH - 1), np.clip(np.round(w_[:, 1] + u_[:, 1] * k).astype(int), 0, VW - 1)]; alto = np.maximum(q_(5), q_(6.5)) > np.maximum(q_(-5), q_(-6.5)) + 1.5; terra[r_[alto], c_[alto]] = True
    # le celle coperte solo dal margine del muro, dalla parte della strada, seguono la strada: altrimenti nelle svolte resta una buca accanto al parapetto
    dentro_ = features.rasterize([(P, 1) for P in S.values()], (VH, VW), transform=tr).astype(bool); orlo = m & ~dentro_ & (str_ - t > .05) & (str_ - t < 9); k_ = ndi.convolve(terra.astype(np.int16), np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], np.int16)); orlo &= k_ >= 1; terra |= orlo
    t = np.where(terra, str_, t).astype(np.float32); te = testate(t)
    f_ = f"{CACHE}/collisioni_prima.npy"
    if os.path.exists(f_): t = buche_aperte(t, np.load(f_), cache("terreno")["acqua"])[0]
    return t, sel | terra | te
def testate(t):
    """imbocchi dei ponti: nel rilievo il terreno crolla qualche metro prima che cominci il ponte, e li' si apriva una fossa. La strada arriva fin sotto l'impalcato. Cambia t sul posto"""
    f = f"{CACHE}/collisioni_extra.pkl"; tot = np.zeros(t.shape, bool)
    if not os.path.exists(f): return tot
    r, c = np.mgrid[0:VH, 0:VW]; X, N = c + .5 + VX0, VN1 - r - .5
    for P, q in pickle.load(open(f, "rb"))["impalcati"]:
        if not isinstance(q, tuple): continue
        a, u, S, Z = q; L = S[-1]; P = np.asarray(P, float); hw = np.hypot(*(P[0] - P[3])) / 2; nr = np.array([u[1], -u[0]]); m = (abs(X - a[0] - u[0] * L / 2) < L / 2 + 30) & (abs(N - a[1] - u[1] * L / 2) < L / 2 + 30); i = np.nonzero(m); x, n = X[i], N[i]
        for verso in (0, 1):
            s = (x - a[0]) * u[0] + (n - a[1]) * u[1]; d = (x - a[0]) * nr[0] + (n - a[1]) * nr[1]; s = L - s if verso else s; k = (s > -6) & (s < 2.6) & (abs(d) <= hw + .4)
            o = (a + u * L if verso else a)[:, None] + (u if verso else -u)[:, None] * 6 + nr[:, None] * np.clip(d[k], -hw + .5, hw - .5)[None]; z0 = np.median([t[np.clip((VN1 - o[1] - e * (u[1] if verso else -u[1])).astype(int), 0, VH - 1), np.clip((o[0] + e * (u[0] if verso else -u[0]) - VX0).astype(int), 0, VW - 1)] for e in (0, 1, 2)], 0)          # quota della strada sei metri prima
            zp = np.interp(np.clip(L - s[k] if verso else s[k], 0, L), S, Z) - .05; w = np.clip((s[k] + 6) / 4.4, 0, 1); z = z0 + (zp - z0) * w; j = (i[0][k], i[1][k]); su = t[j] < z - .02; t[j] = np.where(su | (s[k] > -.6), np.where(s[k] > -.6, z, np.maximum(t[j], z)), t[j]); tot[j] = True
    return tot
@nb.njit(cache=True)
def riempi(t):
    H, W = t.shape; f = t.copy(); v = np.zeros((H, W), np.uint8); h = [(np.float32(0.), 0, 0)]; h.pop()
    for i in range(H):
        for j in range(W):
            if (i == 0 or j == 0 or i == H - 1 or j == W - 1): heapq.heappush(h, (t[i, j], i, j)); v[i, j] = 1
    while h:
        q, i, j = heapq.heappop(h)
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r, c = i + a, j + b
            if 0 <= r < H and 0 <= c < W and not v[r, c]: v[r, c] = 1; f[r, c] = max(q, t[r, c]); heapq.heappush(h, (f[r, c], r, c))
    return f
def buche_aperte(t, o, acqua):
    """buche del rilievo in mezzo a piazze e strade (scale di sottopassi, bocche di garage): nella realta' sono coperte o recintate, qui sarebbero voragini. Si chiudono alla quota del bordo.
    Non si toccano cortili e giardini chiusi dalle case, strade che scendono davvero e rive"""
    f = riempi(t.astype(np.float32)); d = f - t; L, n = ndi.label(d > .5); O = o.reshape(VH, 2, VW, 2); lib = (O != 1).any((1, 3)); car = (O == 3).any((1, 3)); dac = ndi.distance_transform_edt(~acqua.astype(bool)); R = []; u = t.copy()
    for k, s in enumerate(ndi.find_objects(L), 1):
        y0, y1, x0, x1 = max(0, s[0].start - 3), s[0].stop + 3, max(0, s[1].start - 3), s[1].stop + 3; q = (slice(y0, y1), slice(x0, x1)); m = L[q] == k; a = int(m.sum())
        if a > 1200 or a < 3 or d[q][m].max() < 1. or dac[q][m].min() < 45 or car[q][m].mean() > .25: continue
        b = ndi.binary_dilation(m, iterations=3) & ~ndi.binary_dilation(m, iterations=1); g = float(lib[q][b].mean())
        if g < .72: continue
        w = np.clip(ndi.gaussian_filter(ndi.binary_dilation(m, iterations=1).astype(np.float32), .6) * 1.6, 0, 1); u[q] = np.where(d[q] > 0, t[q] + d[q] * np.maximum(w, m), u[q]); R.append((round((x0 + x1) / 2 + VX0), round((y0 + y1) / 2 - VN1), a, round(float(d[q][m].max()), 1), round(g, 2)))
    return u, R
