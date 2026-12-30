"""Dove si puo' stare davvero: si parte dai triangoli disegnati (case, monumenti, muri) e dalla quota su cui si cammina.
Una cella di mezzo metro e' occupata se qualcosa la attraversa tra 35 cm e 1,75 m da terra. Poi si tiene solo cio' che si raggiunge a piedi dal Duomo senza salti:
cosi' non si entra nei muri, non si finisce dentro le case e non si cade dai parapetti. Usato da 12_esporta.py; da solo stampa le zone cambiate."""
import sys, os, json, glob, numpy as np, numba as nb
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "strumenti"))
from comune import cache, CACHE, PUB, VX0, VN1, VW, VH
from leggi_fz import leggi
from scipy import ndimage as ndi
W2, H2, B = VW * 2, VH * 2, 16
def quota(t, alti):
    """quota calpestabile al centro delle celle da mezzo metro, calcolata come nel gioco: prima ponti e pedane, poi il terreno"""
    q = ndi.map_coordinates(t, np.mgrid[0:H2, 0:W2].astype(np.float32) * .5 - .25, order=1, mode="nearest"); D = np.kron(alti, np.ones((2, 2), np.float32)); return np.where(D > 0, D, q).astype(np.float32)
@nb.njit(cache=True)
def tocca(P, I, Q, Lo, Hi, occ, pav):
    """P vertici (x, n, quota) in celle; segna dove passa un triangolo ad altezza d'uomo e il pavimento disegnato"""
    H, W = Q.shape
    for k in range(I.shape[0]):
        a, b, c = P[I[k, 0]], P[I[k, 1]], P[I[k, 2]]; x0 = min(a[0], b[0], c[0]); x1 = max(a[0], b[0], c[0]); y0 = min(a[1], b[1], c[1]); y1 = max(a[1], b[1], c[1]); z0 = min(a[2], b[2], c[2]); z1 = max(a[2], b[2], c[2])
        if x1 < 1 or y1 < 1 or x0 > W - 2 or y0 > H - 2: continue
        lo = 1e9; hi = -1e9
        for i in range(max(0, int(y0) // 16), min(Lo.shape[0] - 1, int(y1) // 16) + 1):
            for j in range(max(0, int(x0) // 16), min(Lo.shape[1] - 1, int(x1) // 16) + 1): lo = min(lo, Lo[i, j]); hi = max(hi, Hi[i, j])
        if z0 > hi + 1.75 or z1 < lo - .5: continue
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz * 2 - uz * vy * 2, uz * vx * 2 - ux * vz * 2, ux * vy - uy * vx; nn = (nx * nx * .0625 * 4 + ny * ny * .0625 * 4 + nz * nz * .0625) ** .5 + 1e-12; su = abs(nz) * .25 / nn > .7
        l = max(((ux * .5) ** 2 + (uy * .5) ** 2 + uz ** 2) ** .5, ((vx * .5) ** 2 + (vy * .5) ** 2 + vz ** 2) ** .5, (((ux - vx) * .5) ** 2 + ((uy - vy) * .5) ** 2 + (uz - vz) ** 2) ** .5); n = min(int(l / .17) + 1, 900)
        for i in range(n + 1):
            for j in range(n + 1 - i):
                f, g = i / n, j / n; x = a[0] + ux * f + vx * g; y = a[1] + uy * f + vy * g
                if x < 0 or y < 0 or x >= W or y >= H: continue
                r, s = int(y), int(x); d = a[2] + uz * f + vz * g - Q[r, s]
                if .35 < d < 1.75: occ[r, s] = 1
                elif su and -.6 < d <= .35 and d + 9 > pav[r, s]: pav[r, s] = d + 9
@nb.njit(cache=True)
def allaga(lib, Q, r, c, DQ):
    H, W = Q.shape; vis = np.zeros((H, W), np.uint8); pila = np.empty((H * W, 2), np.int32); n = 1; pila[0] = (r, c); vis[r, c] = 1
    while n:
        n -= 1; r, c = pila[n]
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            i, j = r + a, c + b
            if i < 0 or j < 0 or i >= H or j >= W or vis[i, j] or not lib[i, j] or abs(Q[i, j] - Q[r, c]) > DQ[i, j]: continue
            vis[i, j] = 1; pila[n] = (i, j); n += 1
    return vis
def ostacoli(Q):
    pad = lambda f: f(Q[:H2 // B * B, :W2 // B * B].reshape(H2 // B, B, W2 // B, B), (1, 3)); Lo, Hi = pad(np.min), pad(np.max); occ = np.zeros((H2, W2), np.uint8); pav = np.zeros((H2, W2), np.float32)
    for f in sorted(glob.glob(f"{PUB}/[vmw]_*.fz")):
        m, a = leggi(f); p = a["p"].astype(np.float32)[:, :3] * m["k"]; P = np.c_[(p[:, 0] + m["c"][0] - VX0) * 2, (VN1 - m["c"][1] + p[:, 2]) * 2, p[:, 1]].astype(np.float32); tocca(P, a["i"].reshape(-1, 3).astype(np.int64), Q, Lo, Hi, occ, pav)
    return occ.astype(bool), pav
def buche(Q, lib, c):
    """accanto a muretti e rive la quota scende di colpo per mezzo metro: li' la bici sprofondava. Si toglie ogni cella piu' bassa della strada attorno (non le scale e le rampe vere)"""
    acqua = np.kron(ndi.distance_transform_edt(~cache('terreno')['acqua'].astype(bool)), np.ones((2, 2))); via = acqua < 70; w = lib.astype(np.float32); k = 9
    m = ndi.uniform_filter(np.where(lib, Q, 0).astype(np.float32), k) / np.maximum(ndi.uniform_filter(w, k), 1e-3); gy, gx = np.gradient(np.where(lib, Q, m)); ripido = np.hypot(gx, gy) > .11          # oltre il 22 %
    giu = lib & (Q < m - .16); return via & (c != 2) & giu & (ripido | (Q < m - .3))
def rive(Q, lib, alti):
    """le rive basse sotto i lungarni: da li' si finiva in acqua. Entro 34 m dal fiume non si scende piu' di un metro e ottanta sotto la strada vicina"""
    acqua = np.kron(ndi.distance_transform_edt(~cache('terreno')['acqua'].astype(bool)), np.ones((2, 2), np.float32)); v = acqua < 60; m = ndi.maximum_filter(np.where(lib & v, Q, -99).astype(np.float32)[::2, ::2], 27); m = np.kron(m, np.ones((2, 2), np.float32)); X = np.arange(W2) * .5 + VX0; piana = (X > -1100) & (X < 1180); return (np.kron(alti, np.ones((2, 2), np.float32)) <= 0) & ((acqua < 34) & (Q < m - 1.8) & (Q < 47.5) | (acqua < 70) & (Q < 44.6) & piana[None])          # tra il Lungarno Vespucci e San Niccolo' nessuna strada sta sotto i 45 m
def finale(c, t, alti, via=(-60, -30)):
    """c = collisioni di partenza (0 libero, 1 bloccato, 2 scale, 3 carreggiata). Restituisce quelle vere"""
    Q = quota(t, alti); occ, pav = ostacoli(Q); lib = (c != 1) & ~occ; lib &= ~buche(Q, lib, c); lib &= ~rive(Q, lib, alti); r, k = int((VN1 - via[1]) * 2), int((via[0] - VX0) * 2); assert lib[r, k], "partenza occupata"
    acqua = np.kron(ndi.distance_transform_edt(~cache('terreno')['acqua'].astype(bool)), np.ones((2, 2)))          # metri dal fiume: vicino all'acqua si scende solo per rampe vere, altrove si sale anche un gradino alto
    V = allaga(lib, Q, r, k, np.where((acqua < 45) & (Q < 47.5) & (np.kron(alti, np.ones((2, 2))) <= 0), .17, .62).astype(np.float32)).astype(bool); o = np.where(V, c, 1).astype(np.uint8); np.savez_compressed(f"{CACHE}/percorribile.npz", o=o, Q=Q, occ=occ, pav=pav); return o, Q, occ, pav, lib
if __name__ == "__main__":
    import time; t0 = time.time(); from scalini import terreno_netto; c = np.load(f"{CACHE}/collisioni_prima.npy"); t, _ = terreno_netto(); o, Q, occ, pav, lib = finale(c, t, np.load(f"{CACHE}/alti.npz")["h"]); print("calcolo", round(time.time() - t0, 1), "s")
    print("libero prima", (c != 1).sum() / 4, "m2; occupato da muri", ((c != 1) & occ).sum() / 4, "; non raggiungibile", (lib & (o == 1)).sum() / 4, "; resta", (o != 1).sum() / 4)
    L, n = ndi.label(lib & (o == 1)); A = ndi.sum_labels(np.ones_like(L), L, range(1, n + 1)) / 4; C = ndi.center_of_mass(L > 0, L, range(1, n + 1))
    for i in np.argsort(-A)[:30]: print("  tagliata", round(A[i]), "m2 a x", round(C[i][1] / 2 + VX0), "z", round(C[i][0] / 2 - VN1))
