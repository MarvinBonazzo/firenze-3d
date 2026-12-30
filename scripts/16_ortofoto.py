"""Ortofoto 2023 della Regione Toscana (CC BY 4.0, volo CGR), dal servizio WMS pubblico OFC_RT: colori veri di tetti, giardini, argini e colline.
Uso: 16_ortofoto.py scarica   poi   16_ortofoto.py"""
import sys, time, requests, io
from comune import *
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
DIR = f"{DATI}/ortofoto"; os.makedirs(DIR, exist_ok=True)
WMS = "https://www502.regione.toscana.it/ows_ofc/com.rt.wms.RTmap/wms"
def prendi(nome, strato, x0, n0, lato, px, fmt="image/jpeg"):
    """lato in metri; un margine di 12 m tiene fuori dal ritaglio la scritta del servizio, citata nei crediti"""
    f = f"{DIR}/{nome}.png"
    if os.path.exists(f): return Image.open(f)
    m = 12 if lato <= 1024 else lato / 40; q = px / lato; W = int(round((lato + 2 * m) * q)); k = int(round(m * q))
    for t in range(5):
        try:
            r = requests.get(WMS, params=dict(map="owsofc_rt", service="WMS", request="GetMap", version="1.3.0", styles="", layers=strato, crs="EPSG:25832", format=fmt, width=W, height=W, bbox=f"{x0 + E0 - m},{n0 + N0 - m},{x0 + E0 + lato + m},{n0 + N0 + lato + m}"), headers={"User-Agent": "firenze-3d-data-prep/1.0"}, timeout=90)
            im = Image.open(io.BytesIO(r.content)).convert("RGB").crop((k, k, k + px, k + px)); im.save(f); time.sleep(.3); return im
        except Exception as e: print("riprovo", nome, type(e).__name__, flush=True); time.sleep(4 + 4 * t)
    raise SystemExit("non scaricata: " + nome)
if __name__ == "__main__" and sys.argv[1:] == ["scarica"]:
    t0 = time.time(); n = 0
    for x in range(VX0, VX1, 512):
        for y in range(VN0, VN1, 512):
            prendi(f"rgb_{x}_{y}", "rt_ofc.5k23.32bit", x, y, 512, 2560); prendi(f"nir_{x}_{y}", "rt_ofc.5k23.32bit.nir", x, y, 512, 512); n += 1
        print(x, n, round(time.time() - t0), "s", flush=True)
    for x in range(-8192, 8192, 4096):
        for y in range(-8192, 8192, 4096): prendi(f"largo_{x}_{y}", "rt_ofc.5k23.32bit", x, y, 4096, 2048)
    print("finito", round(time.time() - t0), "s")
def lin(x): x = x.astype(np.float32) / 255; return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055) * 255
def pulita(a):
    """toglie la foschia azzurrina dell'aria fra aereo e suolo e ridà un po' di colore"""
    a = np.maximum(a - np.array([.012, .018, .030], np.float32), .003); l = (a @ np.array([.3, .6, .1], np.float32))[..., None]; return np.maximum(l + (a - l) * (1 + .22 * np.clip(l / .06, 0, 1)), .002) * 1.12
def vicino():
    """1 m per punto sull'area dettagliata: colori medi con le ombre del sole schiarite, separati fra tetti e suolo"""
    from scipy import ndimage as ndi
    A = np.zeros((VH, VW, 3), np.float32)
    for x in range(VX0, VX1, 512):
        for y in range(VN0, VN1, 512):
            a = np.asarray(Image.open(f"{DIR}/rgb_{x}_{y}.png").resize((1024, 1024), Image.BOX)); a = lin(a).reshape(512, 2, 512, 2, 3).mean((1, 3)); r, c = VN1 - y - 512, x - VX0; A[r:r + 512, c:c + 512] = a[:VH - r, :VW - c]
    A = pulita(A); L = np.array([.3, .6, .1], np.float32); z = np.load(f"{CACHE}/suolo_tmp.npz"); edi = z["edi"]; edi = edi if edi.shape == (VH, VW) else edi.reshape(VH, 2, VW, 2).mean((1, 3)) > .5
    veg = z["veg"]; lum = A @ L; out = np.zeros_like(A); info = {}
    for nome, m, soglia in (("tetti", edi, .055), ("suolo", ~edi, .04)):
        # colore dei vicini al sole, sfocato su 18 m: riempie le zone in ombra senza cancellare le differenze fra un tetto e l'altro
        sole = m & (lum > soglia); g = lambda v, s: ndi.gaussian_filter(v, (s, s, 0) if v.ndim == 3 else s, truncate=2.5)
        w = g(sole.astype(np.float32), 9) + 1e-4; med = g(A * sole[..., None], 9) / w[..., None]; w2 = g(m.astype(np.float32), .7) + 1e-3; loc = g(A * m[..., None], .7) / w2[..., None]
        ll = loc @ L; lm = med @ L; k = np.clip((ll / np.maximum(lm, 1e-3) - .18) / .37, 0, 1)[..., None]; k = k * k * (3 - 2 * k); grigia = loc @ L; loc = loc + (grigia[..., None] - loc) * np.clip(1 - grigia / .06, 0, .8)[..., None]; alz = med * np.clip(ll / np.maximum(lm, 1e-3), .72, 1.6)[..., None]; q = alz * (1 - k) + loc * k
        out[m] = q[m]; info[nome] = [round(float(v), 4) for v in np.median(q[m & (lum > soglia)], 0)]
    # fuori sagoma il bordo dei tetti continua per qualche metro: il rilievo aereo e' spostato fino a 2 m rispetto alle sagome
    print(info, "in ombra", round(float((lum < .05).mean()), 3)); im = srgb(out * 2.2).astype(np.uint8); Image.fromarray(im).save(f"{PUB}/orto.webp", quality=80, method=6); print("orto.webp", round(os.path.getsize(f"{PUB}/orto.webp") / 1e6, 2))
def verde():
    """indice di vegetazione a 1 m dal confronto fra infrarosso e rosso: dice dove ci sono davvero erba e chiome"""
    A = np.zeros((VH, VW), np.float32)
    for x in range(VX0, VX1, 512):
        for y in range(VN0, VN1, 512):
            r_ = np.asarray(Image.open(f"{DIR}/rgb_{x}_{y}.png").resize((512, 512), Image.BOX))[..., 0].astype(np.float32); i_ = np.asarray(Image.open(f"{DIR}/nir_{x}_{y}.png"))[..., 0].astype(np.float32); q = np.where(r_ + i_ > 50, (i_ - r_) / (i_ + r_ + 1), 0); r, c = VN1 - y - 512, x - VX0; A[r:r + 512, c:c + 512] = q[:VH - r, :VW - c]
    np.savez_compressed(f"{CACHE}/ndvi.npz", v=A); print("verde", round(float((A > .12).mean()), 3))
def largo():
    """4 m per punto fino a 8 km: le colline vere, con i campi, gli ulivi e i boschi"""
    A = np.zeros((8192, 8192, 3), np.uint8)
    for x in range(-8192, 8192, 4096):
        for y in range(-8192, 8192, 4096): r, c = (8192 - y - 4096) // 2, (x + 8192) // 2; A[r:r + 2048, c:c + 2048] = np.asarray(Image.open(f"{DIR}/largo_{x}_{y}.png"))
    a = pulita(lin(A).reshape(4096, 2, 4096, 2, 3).mean((1, 3))); L = np.array([.3, .6, .1], np.float32); lum = a @ L; print("media", a.mean((0, 1)), "buio", (lum < .02).mean())
    b = lambda v: srgb(np.clip(v * 2.2, 0, 1)).astype(np.uint8); Image.fromarray(b(a)).save(f"{PUB}/lontano_g.webp", quality=76, method=6); Image.fromarray(b(a.reshape(2048, 2, 2048, 2, 3).mean((1, 3)))).save(f"{PUB}/lontano.webp", quality=78, method=6)
    print({f: round(os.path.getsize(f"{PUB}/{f}.webp") / 1e6, 2) for f in ("lontano", "lontano_g")})
if __name__ == "__main__" and "scarica" not in sys.argv: {"vicino": vicino, "largo": largo, "verde": verde}[sys.argv[1]]() if sys.argv[1:] else (vicino(), largo())
