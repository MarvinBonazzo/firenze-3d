"""Dalle scansioni in dati/statue alle statue leggere: saldatura, riduzione dei triangoli, rilievo fine nelle normali, ombra delle pieghe.
statue.py vista KAS11 ... -> foto/statue.jpg (originali da 4 lati)     statue.py fai [nomi] -> dati/cache/statue/*.npz"""
import sys, os, json, numpy as np, fast_simplification as fs
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
Q = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); D = f"{Q}/dati/statue"; O = f"{Q}/dati/cache/statue"; os.makedirs(O, exist_ok=True)
def stl(k):
    c = f"{O}/{k}_hi.npz"
    if os.path.exists(c): z = np.load(c); return z["V"], z["F"]
    b = open(f"{D}/{k}.stl", "rb").read(); n = int(np.frombuffer(b[80:84], "<u4")[0]); T = np.frombuffer(b[84:84 + n * 50], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].reshape(-1, 3).astype(np.float64)
    s = np.ptp(T, 0).max(); q = np.round((T - T.min(0)) / s * 60000).astype(np.int64); key = (q[:, 0] << 34) | (q[:, 1] << 17) | q[:, 2]; _, i, inv = np.unique(key, return_index=True, return_inverse=True); V = (T[i] - T.min(0)) / s; F = inv.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    if len(F) > 600000: V, F = fs.simplify(V.astype(np.float32), F.astype(np.int32), 1 - 500000 / len(F))
    V = V.astype(np.float32); F = F.astype(np.int32); np.savez(c, V=V, F=F); return V, F
def normali(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V, float); [np.add.at(N, F[:, i], n) for i in range(3)]; return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def disegna(V, F, N, ang, px=420, col=None):
    """vista ortogonale rapida: punti fitti sui triangoli con profondita'"""
    c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang)); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]); P = V @ R.T; M = N @ R.T          # si guarda lungo -y
    a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); h = np.ptp(P[:, 2]); k = (px - 20) / max(h, np.ptp(P[:, 0]) * 1.0); m = np.maximum(1, np.ceil(a * k * k * 1.6).astype(int)); m = np.minimum(m, 4000); f = np.repeat(np.arange(len(F)), m); g = np.random.default_rng(1); u, v = g.random(len(f)), g.random(len(f)); o = u + v > 1; u[o], v[o] = 1 - u[o], 1 - v[o]; w = np.c_[1 - u - v, u, v]
    X = (P[F[f]] * w[..., None]).sum(1); Nn = (M[F[f]] * w[..., None]).sum(1); x = np.clip((px / 2 - (X[:, 0] - (P[:, 0].min() + P[:, 0].max()) / 2) * k).astype(int), 0, px - 1); y = np.clip((px - 10 - (X[:, 2] - P[:, 2].min()) * k).astype(int), 0, px - 1)
    i = np.argsort(X[:, 1]); im = np.full((px, px), 40.); l = np.array([-.5, .6, .62]); z = np.clip(Nn @ (l / np.linalg.norm(l)), 0, 1) * 190 + 50; z = z if col is None else z * (col[F[f]] * w).sum(1); im[y[i], x[i]] = z[i]; return im
if __name__ == "__main__" and sys.argv[1] == "vista":
    R = []
    for k in sys.argv[2:]:
        V, F = stl(k); e = np.ptp(V, 0); print(k, len(V), len(F), np.round(e, 2)); N = normali(V, F); r = Image.fromarray(np.hstack([disegna(V, F, N, a) for a in (0, 90, 180, 270)]).astype(np.uint8)); ImageDraw.Draw(r).text((8, 8), k, fill=255); R.append(np.array(r))
    n = (len(R) + 1) // 2; W = np.zeros((420 * n, 3360), np.uint8)
    for i, r in enumerate(R): W[420 * (i // 2):420 * (i // 2 + 1), 1680 * (i % 2):1680 * (i % 2 + 1)] = r
    Image.fromarray(W).save(f"{Q}/foto/statue.jpg", quality=88)
def quote(V, F, uscita, px=1000, N=None):
    """fronte e fianco con la griglia delle coordinate, per scegliere i punti di posa"""
    N = normali(V, F) if N is None else N; W = Image.new("L", (px * 2, px)); d = ImageDraw.Draw(W)
    for i, ang in enumerate((180, 270)):
        im = disegna(V, F, N, ang, px); W.paste(Image.fromarray(im.astype(np.uint8)), (i * px, 0)); c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang)); P = V @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]).T; k = (px - 20) / max(np.ptp(P[:, 2]), np.ptp(P[:, 0])); m = (P[:, 0].min() + P[:, 0].max()) / 2; z0 = P[:, 2].min()
        for t in np.arange(-3, 3.01, .1):
            y = px - 10 - (t - z0) * k
            if 0 < y < px: d.line([(i * px, y), (i * px + px, y)], fill=90); d.text((i * px + 2, y - 11), f"z{t:.1f}", fill=255)
            # ang 180: X = -x ; ang 270: X = y
            q = -t if ang == 180 else t; x = i * px + px / 2 - (q - m) * k
            if i * px < x < i * px + px: d.line([(x, 0), (x, px)], fill=90); d.text((x + 2, 2), f"{'x' if ang == 180 else 'y'}{t:.1f}", fill=255)
    W.save(uscita, quality=90)
if __name__ == "__main__" and sys.argv[1] == "quote": V, F = stl(sys.argv[2]); quote(V, F, f"{Q}/foto/quote_{sys.argv[2]}.jpg")
