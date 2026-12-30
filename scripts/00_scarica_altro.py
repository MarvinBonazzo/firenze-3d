"""Scarica i livelli vettoriali del Comune di Firenze (CC BY 4.0) e il DEM Copernicus GLO-30 per colline e orizzonte. Rilanciabile."""
import io, os, zipfile, requests, numpy as np
from concurrent.futures import ThreadPoolExecutor
from comune import CACHE, DATI
D = f"{DATI}/comune"; os.makedirs(D, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
L = dict(cassoni=(6545, 20308), muri=(6538, 20967), muri_sostegno=(6540, 20298), ponti=(6542, 20302), ponti_spallette=(6535, 20288), pali=(6532, 20282), manufatti=(6543, 20304), particolari=(6544, 20306),
         alberi=(6370, 21083), fontane=(7454, 22038), pedonali=(6373, 19935), arredo=(6537, 20292), manufatti_stradali=(6533, 20284), argini_poly=(6546, 20310))
def uno(k):
    if os.path.isdir(f"{D}/{k}"): return k, "gia' presente"
    r = requests.get("https://data.comune.fi.it/datastore/download.php", params=dict(id=L[k][0], type=99, format="url", file_format="shp", file_id=L[k][1]), timeout=90, headers={"User-Agent": "firenze-3d-data-prep/1.0"})
    z = zipfile.ZipFile(io.BytesIO(r.content)); os.makedirs(f"{D}/{k}")
    for n in z.namelist():                                 # solo i file dello shapefile, senza percorsi interni
        if n.lower().endswith((".shp", ".shx", ".dbf", ".prj", ".cpg")): open(f"{D}/{k}/{os.path.basename(n)}", "wb").write(z.read(n))
    return k, len(r.content)
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(uno, L): print(*r, flush=True)
import rasterio; from rasterio.windows import from_bounds
os.environ["AWS_NO_SIGN_REQUEST"] = "YES"; U = "/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N43_00_E0{0}_00_DEM/Copernicus_DSM_COG_10_N43_00_E0{0}_00_DEM.tif"
for e, (a, b) in {"10": (10.85, 11.0), "11": (11.0, 11.75)}.items():
    if os.path.exists(f"{CACHE}/cop_{e}.npz"): continue
    with rasterio.open(U.format(e)) as r: w = from_bounds(a, 43.5, b, 44.0, r.transform); np.savez(f"{CACHE}/cop_{e}.npz", a=r.read(1, window=w), t=np.array(r.window_transform(w))[:6])
