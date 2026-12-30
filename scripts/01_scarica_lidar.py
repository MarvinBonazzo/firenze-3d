"""Scarica dal Comune di Firenze solo i riquadri LiDAR 2023 che servono (DTM e DSM, 0,5 m)
e li salva ridotti a 1 m in dati/lidar/ come interi a 16 bit in unita' da 2 cm (quota max 655 m).
Per l'area dettagliata salva anche il DSM pieno a 0,5 m. Rilanciabile: salta cio' che c'e' gia'."""
import sys, re, os, numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from zipremoto import ZipRemoto
BASE = os.path.join(os.path.dirname(__file__), "..", "dati", "lidar")
os.makedirs(BASE, exist_ok=True)
URL = {"dtm": "https://datigis.comune.fi.it/grid/MDT_LIDAR_2023_ASCII.zip",
       "dsm": "https://datigis.comune.fi.it/grid/MDS_LIDAR_2023_ASCII.zip"}
X0, X1, Y0, Y1 = map(int, sys.argv[1:5]) if len(sys.argv) > 4 else (674000, 688000, 4843500, 4856000)

def leggi_asc(b):
    # intestazione: ncols nrows xllcorner yllcorner cellsize nodata
    righe, p, h = 0, 0, {}
    while righe < 6:
        q = b.index(b"\n", p); k = b[p:q].split()
        if not re.match(rb"[A-Za-z]", k[0]): break
        h[k[0].decode().lower()] = float(k[1].replace(b",", b".")); p = q + 1; righe += 1
    a = np.array(b[p:].replace(b",", b".").split(), dtype=np.float32).reshape(int(h["nrows"]), int(h["ncols"]))
    nd = h.get("nodata_value", -9999)
    a[a == nd] = np.nan
    return h, a

def uno(z, tipo, nome):
    m = re.search(r"32_(\d+)_(\d+)", nome); x, y = int(m[1]), int(m[2])
    out = f"{BASE}/{tipo}_{x}_{y}.npy"
    if os.path.exists(out): return 0
    h, a = leggi_asc(z.leggi(nome))
    r = int(round(1 / h["cellsize"]))
    H, W = a.shape[0] // r * r, a.shape[1] // r * r
    b = a[:H, :W].reshape(H // r, r, W // r, r)
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore")
        c = np.nanmean(b, axis=(1, 3)) if tipo == "dtm" else np.nanmedian(b, axis=(1, 3))
    q = lambda v: np.where(np.isnan(v), 65535, np.clip(np.round(v * 50), 0, 65534)).astype(np.uint16)
    if 679500 <= x < 683500 and 4847000 <= y < 4850500: np.save(f"{BASE}/{tipo}05_{x}_{y}.npy", q(a))
    np.save(out, q(c))      # riga 0 = nord
    open(f"{BASE}/{tipo}_{x}_{y}.txt", "w").write(repr(h))
    return 1

if __name__ == "__main__":
    lavori = []
    for t, u in URL.items():
        z = ZipRemoto(u)
        for n in z.voci:
            m = re.search(r"32_(\d+)_(\d+)", n)
            if m and X0 <= int(m[1]) < X1 and Y0 <= int(m[2]) < Y1: lavori.append((z, t, n))
    print(len(lavori), "riquadri", flush=True)
    fatti = 0
    with ThreadPoolExecutor(8) as ex:
        for k in ex.map(lambda a: uno(*a), lavori):
            fatti += 1
            if fatti % 20 == 0: print(fatti, flush=True)
    print("fine")
