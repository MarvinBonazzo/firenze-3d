# Mappa illustrata per il menu: 2 m per pixel, stessi dati del mondo 3D (nessuna mappa presa da altri servizi).
import json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from comune import CACHE, PUB, VX0, VN1
S = np.load(f"{CACHE}/suolo_tmp.npz"); T = np.load(f"{CACHE}/terreno.npz"); C = np.load(f"{CACHE}/collisioni.npy", mmap_mode="r")
acqua, dtm, gr, edi = T["acqua"], T["dtm"], S["gr"], S["edi"].astype(np.float32); H, W = acqua.shape
carta = np.array([244, 236, 220], float); img = np.ones((H, W, 3)) * carta
strada = S["strada"]; auto = (C.reshape(H, 2, W, 2) == 3).mean((1, 3)); img[strada] = [252, 249, 241]; img = img * (1 - .55 * auto[..., None]) + np.array([255, 246, 218]) * .55 * auto[..., None]
v = ndi.gaussian_filter((gr > 0).astype(np.float32), 1.2)[..., None] * .85; img = img * (1 - v) + np.array([190, 203, 156]) * v
gy, gx = np.gradient(ndi.gaussian_filter(dtm, 3)); om = np.clip(1 + (gx * -.55 + gy * -.55) * .55, .80, 1.10)[..., None]; img *= om
e = edi.reshape(H, 2, W, 2).mean((1, 3)); e = e[..., None]; img = img * (1 - e) + np.array([222, 170, 132]) * e
b = np.clip(ndi.gaussian_filter(e[..., 0], .6) - ndi.minimum_filter(ndi.gaussian_filter(e[..., 0], .6), 3), 0, 1)[..., None]; img = img * (1 - b * .45) + np.array([140, 84, 54]) * b * .45
a = ndi.gaussian_filter(acqua.astype(np.float32), .8)[..., None]; img = img * (1 - a) + np.array([142, 178, 180]) * a
h = np.load(f"{CACHE}/alti.npz")["h"] > 0; img[h & acqua] = [250, 240, 214]
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
IM = json.load(open(f"{CACHE}/impronte.json"))
for k, P in IM.items():
    if k in ("Lanzi",): pass
    for p in P if isinstance(P[0][0], list) else [P]:
        if len(p) > 2: d.polygon([(x - VX0, VN1 - n) for x, n in p], fill=(176, 78, 40), outline=(110, 44, 22))
im = im.resize((W // 2, H // 2), Image.LANCZOS); im.save(f"{PUB}/mappa.webp", quality=82, method=6); im.save("foto/mappa.png")
import os; print("mappa", im.size, os.path.getsize(f"{PUB}/mappa.webp"))
