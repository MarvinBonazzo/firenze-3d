"""Costanti e funzioni condivise dagli script di preparazione.
Sistema locale: metri, origine sulla Cupola del Duomo, x = est, n = nord (in three.js z = -n), y = quota s.l.m."""
import os, json, numpy as np
from pyproj import Transformer
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, "..")
DATI = os.path.join(RAD, "dati"); CACHE = os.path.join(DATI, "cache"); PUB = os.path.join(RAD, "public", "d")
os.makedirs(CACHE, exist_ok=True); os.makedirs(PUB, exist_ok=True)
E0, N0 = 681567, 4849151                      # EPSG:25832 (UTM 32N) della Cupola
# area dettagliata: 13 x 12 tasselli da 256 m, mappe a 1 m per pixel
TAS = 256; VX0, VX1, VN0, VN1 = -1536, 1792, -1920, 1152
VW, VH = VX1 - VX0, VN1 - VN0
_da_ll = Transformer.from_crs(4326, 25832, always_xy=True)
_da_gb = Transformer.from_crs(3003, 25832, always_xy=True)
def da_lonlat(lon, lat):
    x, y = _da_ll.transform(lon, lat); return np.asarray(x) - E0, np.asarray(y) - N0
def da_gauss(x, y):
    a, b = _da_gb.transform(x, y); return np.asarray(a) - E0, np.asarray(b) - N0
def osm(nome): return json.load(open(f"{DATI}/osm/{nome}.json"))["elements"]
def mosaico(tipo, x0, x1, n0, n1, passo=1.0):
    """Mosaico LiDAR in coordinate locali, riga 0 = nord. nan dove manca."""
    k = 2 if tipo.endswith("05") else 1
    W, H = int((x1 - x0) * k), int((n1 - n0) * k); A = np.full((H, W), np.nan, np.float32)
    ex0, ny1 = x0 + E0, n1 + N0; L = 500 * k
    for ex in range(int(ex0 // 500 * 500), int(x1 + E0) + 1, 500):
        for ny in range(int((n0 + N0) // 500 * 500), int(ny1) + 1, 500):
            f = f"{DATI}/lidar/{tipo}_{ex}_{ny}.npy"
            if not os.path.exists(f): continue
            a = np.load(f); a = np.where(a == 65535, np.nan, a / 50.0).astype(np.float32)
            h = eval(open(f"{DATI}/lidar/{tipo.replace('05', '')}_{ex}_{ny}.txt").read())   # alcuni riquadri di bordo sono parziali
            ox, oy = h["xllcenter"] - .25, h["yllcenter"] - .25 + h["nrows"] * .5
            c, r = int(round((ox - ex0) * k)), int(round((ny1 - oy) * k)); lh, lw = a.shape
            sc, sr = max(0, -c), max(0, -r); ec, er = min(lw, W - c), min(lh, H - r)
            if ec > sc and er > sr:
                D = A[r + sr:r + er, c + sc:c + ec]; S = a[sr:er, sc:ec]; m = ~np.isnan(S); D[m] = S[m]
    return A
def salva_cache(nome, **k): np.savez(f"{CACHE}/{nome}.npz", **k)
def cache(nome): return np.load(f"{CACHE}/{nome}.npz", allow_pickle=True)

# piazza Santa Maria Novella: aiuole, muretti e avelli sono fatti a mano, il terreno sotto resta lastricato
PIAZZA_SMN = [(-575, 5), (-568, 43), (-560, 101), (-530, 107), (-530, 176), (-485, 176), (-474, 30), (-486, 2), (-528, -57), (-578, -14)]
