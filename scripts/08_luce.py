"""Luce precalcolata dell'area dettagliata: ombra del sole (quota sotto cui un punto e' in ombra),
cielo visibile e chiarore dei lampioni. Tutto in due immagini da 1 m per pixel."""
from comune import *
import sys, time, math, pickle, importlib
from numba import njit, prange
from scipy import ndimage as ndi
from PIL import Image
t0 = time.time()
AZ, EL = 236., 41.          # sole di un pomeriggio di inizio settembre (azimut da nord, altezza)
def log(*a): print(round(time.time() - t0, 1), *a, flush=True)
Z = np.load(f"{CACHE}/suolo_tmp.npz"); tc = cache("terreno"); g = __import__("scalini").terreno_netto()[0]; acq = tc["acqua"]
dsm = mosaico("dsm", VX0, VX1, VN0, VN1); edi = Z["edi"].reshape(VH, 2, VW, 2).mean((1, 3)) > .4; veg = Z["veg"]; mur = Z["murm"].reshape(VH, 2, VW, 2).any((1, 3))
H = g.copy(); H[edi] = np.maximum(g[edi], ndi.median_filter(dsm, 3)[edi]); v = veg & ~edi; H[v] = np.maximum(g[v], np.minimum(dsm[v], g[v] + 26))
if os.path.exists(f"{CACHE}/alti.npz"):          # monumenti e ponti modellati a mano
    DK = np.load(f"{CACHE}/alti.npz")["h"]; H = np.where(DK > 0, np.maximum(DK, H), H)
else: DK = np.zeros_like(g)
H[mur] = np.maximum(H[mur], ndi.maximum_filter(np.where(edi, 0, np.nan_to_num(dsm)), 3)[mur].clip(max=g[mur] + 6))
H = H.astype(np.float32)
@njit(parallel=True, cache=True, fastmath=True)
def ombra(H, dx, dy, tg, n):
    h, w = H.shape; O = np.zeros_like(H)
    for y in prange(h):
        for x in range(w):
            m = -1e9
            for k in range(1, n):
                fx, fy = x + dx * k, y + dy * k; i, j = int(fy), int(fx)
                if fx < 0 or fy < 0 or i >= h - 1 or j >= w - 1: break
                a, b = fy - i, fx - j; z = (H[i, j] * (1 - b) + H[i, j + 1] * b) * (1 - a) + (H[i + 1, j] * (1 - b) + H[i + 1, j + 1] * b) * a - tg * k
                if z > m: m = z
            O[y, x] = m
    return O
@njit(parallel=True, cache=True, fastmath=True)
def cielo(H, g, nd):
    h, w = H.shape; A = np.zeros_like(H); R = np.array([1.5, 3, 5, 8, 12, 18, 27, 40, 60])
    for y in prange(h):
        for x in range(w):
            s = 0.; z0 = g[y, x] + 1.5
            for d in range(nd):
                an = 6.28318 * (d + .5) / nd; c, e = math.cos(an), math.sin(an); m = 0.
                for r in R:
                    i, j = int(y + e * r), int(x + c * r)
                    if i < 0 or j < 0 or i >= h or j >= w: break
                    t = (H[i, j] - z0) / r
                    if t > m: m = t
                s += 1 - m / math.sqrt(1 + m * m)
            A[y, x] = s / nd
    return A
@njit(cache=True, fastmath=True)
def lampade(L, H, g, w, h, x0, n1):
    out = np.zeros((h, w), np.float32)
    for q in range(len(L)):
        x, n, y, k = L[q, 0] - x0, n1 - L[q, 1], L[q, 2], L[q, 3]; R = 26 if k == 2 else 19; hl = y + (0 if k == 1 else (8.5 if k == 2 else 4.6)); f = 2.1 if k == 2 else 1.
        for i in range(max(0, int(n) - R), min(h, int(n) + R)):
            for j in range(max(0, int(x) - R), min(w, int(x) + R)):
                dx, dy = j + .5 - x, i + .5 - n; d = math.sqrt(dx * dx + dy * dy)
                if d > R: continue
                dz = max(hl - g[i, j], 1.5); I = f * 14. * dz / (d * d + dz * dz) ** 1.25 * (1 - d / R) ** .5
                m = max(1, int(d)); vis = True
                for s in range(1, m):
                    a, b = int(n + dy * s / m), int(x + dx * s / m)
                    if a < 0 or b < 0 or a >= h or b >= w: continue
                    if H[a, b] > hl + 1.5 and s > 1: vis = False; break
                if vis: out[i, j] += I
    return out
tg = math.tan(math.radians(EL)); dx, dy = math.sin(math.radians(AZ)), -math.cos(math.radians(AZ))
O = ombra(H, dx, dy, tg, 130); log("ombre")
rel = np.clip(O - g, 0, 100)
A = cielo(H, g, 16); A = ndi.gaussian_filter(A, .8); log("cielo", A.min(), A.max())
L = np.load(f"{CACHE}/lampioni.npy").astype(np.float64); He = np.where(edi, H, 0).astype(np.float32)
_lu = pickle.load(open(f"{CACHE}/collisioni_extra.pkl", "rb")).get("lumi") or []          # lampade appese sotto i loggiati
if _lu: L = np.r_[L, np.array([(q[0], q[1], q[2], 1, 0) for q in _lu], np.float64)]
g2 = np.maximum(g, DK); P = lampade(L, He, g2, VW, VH, VX0, VN1); P = ndi.gaussian_filter(P, .8)
if os.path.exists(f"{CACHE}/negozi.json"):            # vetrine e dehors: chiazze di luce davanti ai negozi
    N = np.array([(q[0] + q[3] * 2.2, q[1] + q[4] * 2.2, q[2] - 1.2, 3) for q in json.load(open(f"{CACHE}/negozi.json"))], np.float64); V = lampade(N, He, g2, VW, VH, VX0, VN1); V = ndi.gaussian_filter(V, 1.2)
else: V = np.zeros_like(P)
# le case prendono la luce della strada accanto: estende i valori verso l'interno
for M in (P, V, A):
    ii = ndi.distance_transform_edt(edi, return_distances=False, return_indices=True); M[:] = M[tuple(ii)]
# l'ombra non va filtrata attraverso i muri: dentro le case si estende quella del bordo piu' vicino
rel2 = np.where(edi, rel, rel)
log("lampioni", len(L), float(np.percentile(P, 50)), float(np.percentile(P, 99)))
q = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
Image.fromarray(np.stack([q(np.sqrt(rel2 / 100) * 255), q(A * 255), q((1 - np.exp(-P * 1.1)) * 255)], -1)).save(f"{PUB}/luce.webp", quality=92, method=6)
giu = lambda a: a.reshape(VH // 2, 2, VW // 2, 2)          # verde: quota degli impalcati, per far arrivare la luce dei lampioni sui ponti
sole = ((rel < .6) & ~edi).astype(np.float32); lib = (~edi).astype(np.float32); rb = np.zeros_like(sole)          # blu: quanto lastricato al sole c'e' attorno, per la luce che rimbalza nei vicoli
for sg, pe in ((3.5, .45), (9, .35), (20, .2)): rb += pe * ndi.gaussian_filter(sole, sg) / np.maximum(ndi.gaussian_filter(lib, sg), .12)
rb[:] = rb[tuple(ndi.distance_transform_edt(edi, return_distances=False, return_indices=True))]
vv = giu((1 - np.exp(-V * .8)) * 255).mean((1, 3)); dk = giu(DK).max((1, 3)); dk = np.where(dk > 0, np.clip((dk - 40) * 4, 1, 255), 0)
Image.fromarray(np.stack([q(vv / 4) * 4, q(dk), q(giu(rb).mean((1, 3)) * 255 / 4) * 4], -1)).save(f"{PUB}/vetrine.webp", lossless=True, method=6)
json.dump(dict(az=AZ, el=EL), open(f"{CACHE}/sole.json", "w"))
log("fatto", {f: round(os.path.getsize(f"{PUB}/{f}") / 1e6, 2) for f in ("luce.webp", "vetrine.webp")})
