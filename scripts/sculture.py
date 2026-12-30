"""Sculture modellate per volumi morbidi (unione liscia di capsule ed ellissoidi, poi superficie continua) e composizione con le scansioni vere.
Unita': la statua sta in piedi su z=0; x = sinistra di chi la guarda... davanti = -y nei dati di lavoro, girata poi verso l'angolo richiesto."""
import numpy as np
from skimage.measure import marching_cubes
class Sdf:
    """somma liscia di volumi: capsula(a, b, ra, rb), ellissoide(c, r, R)"""
    def __init__(s, k=.03): s.k = k; s.v = []
    def cap(s, a, b, ra, rb=None, k=None, sch=None): s.v.append(("c", np.array(a, float), np.array(b, float), ra, ra if rb is None else rb, s.k if k is None else k, sch)); return s
    def ell(s, c, r, rot=(0, 0, 0), k=None, togli=False): s.v.append(("t" if togli else "e", np.array(c, float), np.array(r, float), rot, None, s.k if k is None else k, None)); return s
    def catena(s, P, R, k=None):
        for i in range(len(P) - 1): s.cap(P[i], P[i + 1], R[i], R[i + 1], k)
        return s
    def valuta(s, X):
        D = np.full(len(X), 9., np.float32)
        for t, a, b, c, d, k, sch in s.v:
            if t == "c":
                ab = b - a; u = np.clip(((X - a) @ ab) / max(ab @ ab, 1e-9), 0, 1); w = X - a - u[:, None] * ab
                if sch is not None: n = np.array(sch[0], float); n /= np.linalg.norm(n); q = w @ n; w = w + np.outer(q * (sch[1] - 1), n)
                e = np.linalg.norm(w, axis=1) - (c + (d - c) * u)
            else:
                R = c if isinstance(c, np.ndarray) else rot(*c); q = (X - a) @ R; m = np.linalg.norm(q / b, axis=1); e = m * (m - 1) / np.maximum(np.linalg.norm(q / b ** 2, axis=1), 1e-6)
            if t == "t": e = -e; h = np.clip(.5 - .5 * (D - e) / k, 0, 1); D = D * (1 - h) + e * h + k * h * (1 - h)
            else: h = np.clip(.5 + .5 * (D - e) / k, 0, 1); D = D * (1 - h) + e * h - k * h * (1 - h)
        return D
    def mesh(s, passo=.012, pieghe=None):
        P = np.concatenate([[v[1] - (max(v[3], v[4]) if v[0] == "c" else np.max(v[2])), v[1] + (max(v[3], v[4]) if v[0] == "c" else np.max(v[2]))] + ([v[2] - max(v[3], v[4]), v[2] + max(v[3], v[4])] if v[0] == "c" else []) for v in s.v if v[0] != "t"]); lo, hi = P.min(0) - .05, P.max(0) + .05
        n = np.ceil((hi - lo) / passo).astype(int) + 1; ax = [lo[i] + np.arange(n[i]) * passo for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3).astype(np.float32); D = np.concatenate([s.valuta(q) for q in np.array_split(G, max(1, len(G) // 400000))])
        if pieghe is not None: D = D + pieghe(G, D)
        V, F, N, _ = marching_cubes(D.reshape(n).astype(np.float32), 0., spacing=(passo,) * 3); V = V + lo; return V.astype(np.float32), F.astype(np.int32)
def rot(rx=0, ry=0, rz=0):
    a, b, c = np.radians([rx, ry, rz]); X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X
def unisci(*M):
    V, F, n = [], [], 0
    for v, f in M: V.append(v); F.append(f + n); n += len(v)
    return np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int32)
def piega(V, c, asse, gradi, peso):
    """ruota intorno a c con peso liscio: serve a mettere in posa braccia e gambe delle scansioni"""
    k = np.array(asse, float); k /= np.linalg.norm(k); w = np.clip(peso(V), 0, 1); w = w * w * (3 - 2 * w); a = np.radians(gradi) * w; q = V - c; ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]; return (q * ca + np.cross(k, q) * sa + k * (q @ k)[:, None] * (1 - ca) + c).astype(np.float32)
def taglia(V, F, tieni):
    m = tieni(V[F].mean(1)); F = F[m]; u, i = np.unique(F, return_inverse=True); return V[u], i.reshape(-1, 3).astype(np.int32)
