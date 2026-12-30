"""Nuvole e rametti. Nuvole: panorama CC0 di Poly Haven, di cui si tengono solo le nuvole (l'azzurro lo calcola il sito).
Rametti: foglie fotografate di ambientCG (CC0) ricomposte in 4 grappoli: latifoglia, cipresso, pino, olivo."""
from comune import *
from PIL import Image
from scipy import ndimage as ndi
b = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
def hdr(f):
    d = open(f, "rb").read(); i = d.index(b"\n\n") + 2; j = d.index(b"\n", i); q = d[i:j].split(); H, W = int(q[1]), int(q[3]); p = j + 1; o = np.zeros((H, W, 4), np.uint8); d = np.frombuffer(d, np.uint8)
    for y in range(H):
        assert d[p] == 2 and d[p + 1] == 2; p += 4
        for c in range(4):
            x = 0
            while x < W:
                n = int(d[p])
                if n > 128: o[y, x:x + n - 128, c] = d[p + 1]; x += n - 128; p += 2
                else: o[y, x:x + n, c] = d[p + 1:p + 1 + n]; x += n; p += n + 1
    return o[..., :3].astype(np.float32) * np.exp2(o[..., 3:].astype(np.float32) - 136)
def cielo():
    a = hdr(f"{DATI}/cielo/kloofendal_48d_partly_cloudy_puresky_2k.hdr"); H, W = a.shape[:2]; l = a.sum(-1); y, x = np.unravel_index(np.argmax(ndi.gaussian_filter(l, 3)), l.shape); print("sole nella foto: altezza", 90 - y / H * 180, "azimut", x / W * 360)
    a = np.roll(a, W // 2 - x, 1)[:H // 2 + 8]                                 # sole al centro dell'immagine, solo mezzo cielo
    r = a[..., 0] / np.maximum(a[..., 2], 1e-5); R = ndi.minimum_filter(ndi.gaussian_filter(r, 1), (9, 61)); cl = np.median(np.sort(r, 1)[:, :W // 6], 1); cl = ndi.gaussian_filter1d(cl, 12)[:, None]
    al = np.clip((r - cl - .06) / np.maximum(.86 - cl, .2), 0, 1); L = a @ np.array([.3, .59, .11], np.float32); rif = np.percentile(L[al > .6], 80); lu = np.clip(L / rif * .62, 0, 1)
    yy = np.arange(a.shape[0])[:, None] / H * 180; al *= np.clip((90 - yy) / 5, 0, 1); d = np.hypot((np.arange(W)[None] - W / 2) / W * 360 * .7, (yy - y / H * 180)); al = al * np.clip((d - 2) / 5, 0, 1); lu = np.minimum(lu, 1)
    o = np.stack([al, lu, al * 0], -1); im = Image.fromarray(b(o)).resize((2048, 512), Image.LANCZOS); im.save(f"{PUB}/nuvole.webp", quality=82, method=6); im.save(f"{DATI}/nuvole_prova.png"); print("nuvole", os.path.getsize(f"{PUB}/nuvole.webp") / 1e6)
def ritagli(n):
    f = f"{DATI}/foglie/{n}/{n}_1K-JPG_"; c = np.asarray(Image.open(f + "Color.jpg").convert("RGB")); o = np.asarray(Image.open(f + "Opacity.jpg").convert("L")); m, k = ndi.label(ndi.binary_dilation(o > 100, iterations=2)); out = []
    for i, s in enumerate(ndi.find_objects(m)):
        if (m[s] == i + 1).sum() < 4000: continue
        q = np.dstack([c[s], np.where(m[s] == i + 1, o[s], 0)]); out.append(Image.fromarray(q.astype(np.uint8), "RGBA"))
    print(n, len(out), [x.size for x in out][:4]); return out
N = 512
def rametto(foglie, col, quante, lung, rami, r, verso=0, larg=1.):
    """compone foglie vere lungo rametti; le ultime stanno sopra e prendono piu' luce"""
    S = N * 2; C = Image.new("RGBA", (S, S), (0, 0, 0, 0)); P = []
    from PIL import ImageDraw; D = ImageDraw.Draw(C)
    for _ in range(rami):
        a = r.uniform(0, 6.283) if not verso else -1.57 + r.normal(0, .32); R = S * .42 * r.uniform(.7, 1); x0, y0 = (S / 2, S / 2) if not verso else (S / 2 + r.normal(0, S * .14), S * .92); pr = (x0, y0); R = R if not verso else S * r.uniform(.5, .82)
        for k in range(1, 9): q = (x0 + np.cos(a + .05 * k) * R * k / 8, y0 + np.sin(a + .05 * k) * R * k / 8); D.line([pr, q], fill=(82, 66, 48, 255), width=max(2, 7 - k // 2)); P.append((q, a + .05 * k)); pr = q
    for i in range(quante):
        (x, y), a = P[r.integers(len(P))]; x += r.normal(0, S * .055); y += r.normal(0, S * .055)
        if np.hypot(x - S / 2, y - S / 2) > S * .44: continue
        f = foglie[r.integers(len(foglie))]; L = lung * S * r.uniform(.7, 1.2); k = L / max(f.size); g = f.resize((max(3, int(f.size[0] * k * larg)), max(3, int(f.size[1] * k * r.uniform(.55, 1)))), Image.LANCZOS); an = np.degrees(-a) - 90 + r.normal(0, 42); g = g.rotate(an, expand=True, resample=Image.BICUBIC)
        q = np.asarray(g).astype(np.float32); lu = lum = (q[..., :3] @ np.array([.3, .6, .1]))[..., None] / 255; m = max((lum * (q[..., 3:] > 128)).sum() / max((q[..., 3:] > 128).sum(), 1), .05); br = .50 + .62 * (i / quante) ** .8 * r.uniform(.8, 1.15); q[..., :3] = np.clip((q[..., :3] / 255 * .25 / m * .5 + np.array(col) * (lum / m) * .8) * br, 0, 1) * 255
        g = Image.fromarray(q.astype(np.uint8), "RGBA"); C.alpha_composite(g, (int(np.clip(x - g.size[0] / 2, 0, S - g.size[0])), int(np.clip(y - g.size[1] / 2, 0, S - g.size[1]))))
    a = np.asarray(C.resize((N, N), Image.LANCZOS)).astype(np.float32) / 255; al = a[..., 3]; i = ndi.distance_transform_edt(al < .5, return_distances=False, return_indices=True); rgb = a[..., :3][tuple(i)]
    return rgb, al
def foglie():
    r = np.random.default_rng(12); F = {k: ritagli(k) for k in ("LeafSet024", "LeafSet019", "LeafSet022", "LeafSet002")}; Q = []
    Q.append(rametto(F["LeafSet024"], (.37, .45, .22), 620, .064, 12, r)); Q.append(rametto(F["LeafSet019"], (.24, .32, .20), 130, .30, 7, r, 1, .8)); Q.append(rametto(F["LeafSet019"], (.33, .42, .23), 170, .21, 12, r, 0, .55)); Q.append(rametto(F["LeafSet022"], (.44, .47, .36), 560, .070, 14, r, 0, .55))
    # livelli di dettaglio: la copertura non deve calare da lontano, percio' l'alfa salvata e' gia' un po' ammorbidita
    o = np.concatenate([np.dstack([c, a]) for c, a in Q]); F_ = b(o); Image.fromarray(F_[..., :3]).save(f"{PUB}/foglie.webp", quality=82, method=6); Image.fromarray(F_[..., 3]).save(f"{PUB}/foglie_t.webp", quality=90, method=6); print("foglie", os.path.getsize(f"{PUB}/foglie.webp") / 1e6, [round(float((a > .45).mean()), 2) for c, a in Q])
    p = Image.new("RGB", (2048, 512), (150, 175, 205))
    for i, (c, a) in enumerate(Q): p.paste(Image.fromarray(b(c)), (i * 512, 0), Image.fromarray(b(a)))
    p.save(f"{DATI}/foglie_prova.jpg")
import sys
if "foglie" not in sys.argv: cielo()
if "cielo" not in sys.argv: foglie()
