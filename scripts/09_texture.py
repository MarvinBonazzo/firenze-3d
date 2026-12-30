"""Texture del sito. Materiali: disegnati qui (coppi, bugnato, conci, lastricato) o presi da Poly Haven (CC0).
Elementi di facciata: disegnati qui. Uscita: strisce verticali di livelli 512x512 e 256x384."""
from comune import *
import io, requests, sys
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
from concurrent.futures import ThreadPoolExecutor
rng = np.random.default_rng(1434); N = 512
PH = f"{DATI}/polyhaven"; os.makedirs(PH, exist_ok=True)
def ph(nome):
    """Diffuse e normali a 1k da Poly Haven, ridotte a 512"""
    out = []
    j = f"{PH}/{nome}.json"
    if not os.path.exists(j): open(j, "w").write(requests.get(f"https://api.polyhaven.com/files/{nome}", timeout=40, headers={"User-Agent": "firenze-3d-data-prep/1.0"}).text)
    F = json.load(open(j))
    for k in (("Diffuse", "diff"), ("nor_gl",)):
        q = next(x for x in k if x in F); u = F[q]["1k"]["jpg"]["url"]; f = f"{PH}/{nome}_{q}.jpg"
        if not os.path.exists(f): open(f, "wb").write(requests.get(u, timeout=60, headers={"User-Agent": "firenze-3d-data-prep/1.0"}).content)
        out.append(np.asarray(Image.open(f).convert("RGB").resize((N, N), Image.LANCZOS)).astype(np.float32) / 255)
    return out
def rumore(n, scale, seed=0):
    r = np.random.default_rng(seed); s = np.zeros((n, n))
    for i, k in enumerate(scale): g = r.random((k, k)); s += ndi.zoom(np.pad(g, 2, mode="wrap"), n / k, order=3)[int(2 * n / k):int(2 * n / k) + n, int(2 * n / k):int(2 * n / k) + n] * .6 ** i
    return (s - s.min()) / np.ptp(s)
def normali(h, f):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * f; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * f; n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5
def mescola(c, h): return c[None, None] * h[..., None]
fin = rumore(N, [64, 128, 256], 5)
def coppi():
    """Embrici e coppi: file di coppi semicilindrici, corsi sovrapposti. Il riquadro copre 2,5 m."""
    nc, nr = 11, 7; y, x = np.mgrid[0:N, 0:N] / N; cx = x * nc; ry = y * nr; c = np.floor(cx).astype(int) % nc; f = cx - np.floor(cx); r = np.floor(ry).astype(int) % nr; v = ry - np.floor(ry)
    cop = np.sqrt(np.clip(1 - ((f - .5) / .33) ** 2, 0, 1)); h = np.where(cop > 0, .35 + .65 * cop, .12 * np.abs(f - .5) * 2) + v * .22
    P = np.array([(196, 128, 92), (204, 140, 100), (184, 116, 84), (210, 152, 112), (176, 110, 82), (190, 134, 104), (168, 112, 88), (214, 162, 124), (160, 116, 96)]) / 255
    idx = rng.integers(0, len(P), (nr, nc, 2)); cc = np.where((cop > 0)[..., None], P[idx[r, c, 0]], P[idx[r, c, 1]] * .82)
    omb = np.clip(.52 + .55 * cop, 0, 1) * np.where(cop > 0, 1, .72 + .2 * v) * (1 - .45 * np.exp(-(v / .07))) * (.86 + .28 * fin)
    li = rumore(N, [6, 12, 24], 9); a = cc * omb[..., None]; a = a * (1 - .28 * np.clip(li - .55, 0, 1)[..., None] * 2) ; return a, normali(ndi.gaussian_filter(h, .7, mode="wrap"), 6)
def conci(rustico):
    """Filaretto di pietraforte: corsi di altezza varia, giunti sfalsati."""
    h = np.zeros((N, N)); a = np.zeros((N, N, 3)); y = 0; tot = [52, 60, 48, 66, 56, 62, 50, 58, 60] if not rustico else [84, 92, 78, 90, 84, 84]; s = N / sum(tot); yy, xx = np.mgrid[0:N, 0:N]
    for q, t in enumerate(tot):
        t2 = t * s; nb = rng.integers(4, 7) if not rustico else rng.integers(3, 5); w = rng.uniform(.75, 1.3, nb); w = w / w.sum() * N; x = rng.uniform(0, N)
        for b in range(nb):
            X = (xx - x) % N; m = (X < w[b]) & (yy >= y) & (yy < y + t2); dx = np.minimum(X, w[b] - X); dy = np.minimum(yy - y, y + t2 - yy); d = np.minimum(dx, dy)
            g = 3.2 if rustico else 1.3; bo = np.clip(d / (16 if rustico else 4), 0, 1) ** .6; br = rng.uniform(.80, 1.12); ton = np.array([.70, .60, .455]) * br * np.array([1, rng.uniform(.96, 1.02), rng.uniform(.9, 1.06)])
            h[m] = (bo * (1 if rustico else .5) + (rng.uniform(-.1, .1)))[m]; a[m] = ton; a[m & (d < g)] = ton * (.42 if rustico else .62); x += w[b]
        y += t2
    n2 = rumore(N, [16, 32, 64, 128], 21 + rustico); h = h + n2 * (.55 if rustico else .22) + fin * .12; a = a * (.72 + .42 * n2 + .16 * fin)[..., None]; return a, normali(ndi.gaussian_filter(h, .8, mode="wrap"), 5 if rustico else 3)
def lastricato():
    """Lastre di pietraforte posate di traverso, corsi alterni. Riquadro 4 m."""
    h = np.zeros((N, N)); a = np.zeros((N, N, 3)); yy, xx = np.mgrid[0:N, 0:N]; nr = 8; t = N / nr
    for r in range(nr):
        nb = 4 + r % 2; w = rng.uniform(.8, 1.25, nb); w = w / w.sum() * N; x = rng.uniform(0, N)
        for b in range(nb):
            X = (xx - x) % N; m = (X < w[b]) & (yy >= r * t) & (yy < (r + 1) * t); d = np.minimum(np.minimum(X, w[b] - X), np.minimum(yy - r * t, (r + 1) * t - yy)); br = rng.uniform(.78, 1.12); ton = np.array([.505, .485, .445]) * br * np.array([1, 1, rng.uniform(.93, 1.05)])
            h[m] = np.clip(d / 3.5, 0, 1)[m] + rng.uniform(-.12, .12); a[m] = ton; a[m & (d < 1.2)] = ton * .5; x += w[b]
    # segni di scalpello inclinati
    sc = np.sin((xx * .8 + yy * .6) * 1.3 + rumore(N, [8, 16], 3) * 30) * .5 + .5; n2 = rumore(N, [12, 24, 64], 31); a = a * (.80 + .20 * n2 + .14 * fin + .07 * sc)[..., None]; h = h * .8 + sc * .10 + n2 * .35; return a, normali(ndi.gaussian_filter(h, .7, mode="wrap"), 3)
def liscia(a, media=None, f=.6):
    m = ndi.gaussian_filter(a, (60, 60, 0), mode="wrap"); b = a - m * f + a.mean((0, 1)) * f
    return np.clip(b if media is None else b / b.mean((0, 1)) * np.array(media), 0, 1)
if __name__ == "__main__":
    PHN = dict(int="painted_plaster_wall", asf="asphalt_02", mar="marble_01", erb="leafy_grass", ghi="gravel_floor_02", mur="old_stone_wall", mat="brick_wall_005", leg="wood_planks", ter="forrest_ground_01", ser="concrete_wall_008")
    try:
        with ThreadPoolExecutor(5) as ex: R = dict(zip(PHN, ex.map(ph, PHN.values())))
    except Exception as e: print("errore Poly Haven", e); raise
    g = lambda a: np.repeat(a.mean(-1, keepdims=True), 3, -1); L = [None] * 14
    L[0] = (np.clip(liscia(g(R["int"][0]), [.5] * 3), 0, 1), R["int"][1]); L[1] = conci(False); L[2] = conci(True); L[3] = coppi(); L[4] = lastricato()
    L[5] = (liscia(R["asf"][0], [.36, .36, .365]), R["asf"][1]); L[6] = (liscia(g(R["mar"][0]), [.66] * 3), R["mar"][1]); L[7] = (liscia(R["erb"][0], [.33, .385, .17]), R["erb"][1]); L[8] = (liscia(R["ghi"][0], [.60, .56, .48]), R["ghi"][1])
    L[9] = (liscia(R["mur"][0], [.56, .50, .41]), R["mur"][1]); L[10] = (liscia(R["mat"][0], [.60, .40, .30]), R["mat"][1]); L[11] = R["leg"]; L[12] = (liscia(R["ter"][0], [.36, .29, .19]), R["ter"][1]); L[13] = (liscia(g(R["ser"][0]), [.57] * 3), R["ser"][1])
    b = lambda a: (np.clip(a, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([b(a) for a, n in L])).save(f"{PUB}/materiali.webp", quality=84, method=6); Image.fromarray(np.concatenate([b(n) for a, n in L])).save(f"{PUB}/normali.webp", quality=86, method=6)
    # acqua: rumore periodico per le onde
    w = rumore(256, [8, 16, 32, 64], 77); w2 = rumore(256, [10, 20, 40, 80], 78); Image.fromarray(np.stack([b(w), b(w2), b(rumore(256, [4, 8, 16], 79))], -1)).save(f"{PUB}/rumore.webp", lossless=True)
    print({f: round(os.path.getsize(f"{PUB}/{f}") / 1e6, 2) for f in ("materiali.webp", "normali.webp", "rumore.webp")})
