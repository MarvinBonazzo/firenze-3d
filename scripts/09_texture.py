"""Materiali del sito: foto CC0 di Poly Haven riportate ai colori di Firenze. 16 livelli, in due misure:
512x512 (tutti, subito) e 1024x1024 in due file da 8 livelli (qualita' media e alta, dopo l'avvio)."""
from comune import *
import io, requests, sys
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
from concurrent.futures import ThreadPoolExecutor
rng = np.random.default_rng(1434); N = 512
PH = f"{DATI}/polyhaven"; os.makedirs(PH, exist_ok=True)
UA = {"User-Agent": "firenze-3d-data-prep/1.0"}; G = 1024
def scarica(u, f):
    if not os.path.exists(f): r = requests.get(u, timeout=90, headers=UA); r.raise_for_status(); open(f, "wb").write(r.content)
    return f
def ph(nome):
    """Colore, normali, occlusione e rilievo a 1024 da Poly Haven (CC0)"""
    F = json.load(open(scarica(f"https://api.polyhaven.com/files/{nome}", f"{PH}/{nome}.json"))); out = []
    for q in ("Diffuse", "nor_gl", "AO", "Displacement"):
        if q not in F: out.append(np.ones((G, G, 3), np.float32)); continue
        e = F[q]["1k"]; e = e.get("jpg") or e["png"]; im = Image.open(scarica(e["url"], f"{PH}/{nome}_{q}.{e['url'].rsplit('.', 1)[1]}"))
        a = np.asarray(im).astype(np.float32); a = a / (65535 if a.max() > 255 else 255); a = a if a.ndim == 3 else np.repeat(a[..., None], 3, 2); out.append(a[..., :3])
    return out
def rumore(n, scale, seed=0):
    r = np.random.default_rng(seed); s = np.zeros((n, n))
    for i, k in enumerate(scale): g = r.random((k, k)); s += ndi.zoom(np.pad(g, 2, mode="wrap"), n / k, order=3)[int(2 * n / k):int(2 * n / k) + n, int(2 * n / k):int(2 * n / k) + n] * .6 ** i
    return (s - s.min()) / np.ptp(s)
def normali(h, f):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * f; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * f; n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5
def mescola(c, h): return c[None, None] * h[..., None]
fin = rumore(N, [64, 128, 256], 5)
def liscia(a, media=None, f=.6):
    m = ndi.gaussian_filter(a, (60, 60, 0), mode="wrap"); b = a - m * f + a.mean((0, 1)) * f
    return np.clip(b if media is None else b / b.mean((0, 1)) * np.array(media), 0, 1)
def lum(a): return np.repeat((a @ np.array([.3, .6, .1]))[..., None], 3, -1).astype(np.float32)
def tinta(a, media, sat=1., f=.6, contr=1.):
    """porta una foto al colore medio voluto, toglie le macchie larghe (si ripeterebbero) e regola saturazione e contrasto"""
    a = lum(a) + (a - lum(a)) * sat; a = liscia(a, media, f); m = np.array(media); return np.clip(m + (a - m) * contr, 0, 1)
def pacchetto(n, ao, d, cav=.75):
    """rosso e verde: normale; blu: cavita' (occlusione per rilievo)"""
    d = d[..., 0]
    if np.ptp(d) < .02: return np.dstack([n[..., 0], n[..., 1], np.clip(ao[..., 0] ** 2.2, 0, 1)])        # senza rilievo misurato
    d = d - ndi.gaussian_filter(d, 28, mode="wrap"); d = (d - np.percentile(d, 3)) / max(np.percentile(d, 85) - np.percentile(d, 3), 2e-2); return np.dstack([n[..., 0], n[..., 1], np.clip(ao[..., 0] ** 1.4 * (1 - cav + cav * np.clip(d, 0, 1) ** .6), 0, 1)])
if __name__ == "__main__":
    NOMI = dict(int="yellow_plaster", con="medieval_blocks_03", rus="old_sandstone_02", cop="clay_roof_tiles_02", las="stone_pavers", asf="asphalt_01", mar="plastered_wall_03", erb="leafy_grass", ghi="gravel_floor_02", mur="yellow_stone_wall", mat="medieval_red_brick", leg="wood_planks", ter="forrest_ground_01", ser="plastered_wall_04", scr="white_rough_plaster", cor="bark_brown_02", mac="grey_plaster_02")
    with ThreadPoolExecutor(6) as ex: R = dict(zip(NOMI, ex.map(ph, NOMI.values())))
    c = {k: v[0] for k, v in R.items()}; L = []
    vene = rumore(G, [3, 6, 12, 24, 48], 41); vene = np.exp(-np.abs(vene - .5) * 60) * rumore(G, [4, 8], 42); mar = lum(tinta(c["mar"], [.80] * 3, 0, .5, 1.25)) - vene[..., None] * .16
    macc = lum(c["mac"])[..., 0]; macc = np.clip((macc - np.percentile(macc, 3)) / np.ptp(np.percentile(macc, [3, 97])), 0, 1); sc = lum(c["scr"])[..., 0]; sat = c["scr"].max(-1) - c["scr"].min(-1)
    scr = ndi.gaussian_filter(np.clip((.72 - sc) / .16, 0, 1), .8, mode="wrap")       # rosso: intonaco caduto; verde: chiaroscuro sotto; blu: macchie d'umido
    liv = dict(int=tinta(c["int"], [.5] * 3, .22, .35, 1.3), con=tinta(c["con"], [.585, .515, .41], .8, .5, 1.05), rus=tinta(c["rus"], [.56, .455, .31], .75, .6, 1.15), cop=tinta(c["cop"], [.60, .395, .285], .72, .7, .95),
        las=tinta(c["las"], [.44, .425, .40], .45, .6, 1.25), asf=tinta(c["asf"], [.36, .36, .365]), mar=np.clip(mar, 0, 1), erb=tinta(c["erb"], [.33, .37, .17], .85, .5), ghi=tinta(c["ghi"], [.60, .56, .48]), mur=tinta(c["mur"], [.60, .53, .42], .8, .5, 1.1),
        mat=tinta(c["mat"], [.56, .385, .30], .8, .5), leg=tinta(c["leg"], [.5] * 3, .5, .6), ter=tinta(c["ter"], [.36, .29, .19]), ser=tinta(c["ser"], [.55] * 3, 0, .5, 1.1), scr=np.dstack([scr, np.clip(sc * 1.05, 0, 1), macc]), cor=tinta(c["cor"], [.42, .385, .33], .45, .8, 1.1))
    b = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); C = [b(liv[k]) for k in liv]; R['leg'] = [np.rot90(x) for x in R['leg']]; liv['leg'] = np.rot90(liv['leg']); R['leg'][1] = np.dstack([1 - R['leg'][1][..., 1], R['leg'][1][..., 0], R['leg'][1][..., 2]]); C[11] = b(liv['leg'])
    CAV = dict(int=.12, asf=.2, mar=.1, ser=.12, scr=.3, ter=.4, erb=.45, ghi=.35); Nn = [b(pacchetto(*R[k][1:], CAV.get(k, .7))) for k in liv]
    giu = lambda a: np.asarray(Image.fromarray(a).resize((512, 512), Image.LANCZOS))
    for i, z in enumerate("ab"):
        Image.fromarray(np.concatenate(C[i * 8:i * 8 + 8])).save(f"{PUB}/materiali_{z}.webp", quality=76, method=6); Image.fromarray(np.concatenate(Nn[i * 8:i * 8 + 8])).save(f"{PUB}/normali_{z}.webp", quality=78, method=6)
    Image.fromarray(np.concatenate([giu(x) for x in C])).save(f"{PUB}/materiali.webp", quality=74, method=6); Image.fromarray(np.concatenate([giu(x) for x in Nn])).save(f"{PUB}/normali.webp", quality=76, method=6)
    w = rumore(256, [8, 16, 32, 64], 77); w2 = rumore(256, [10, 20, 40, 80], 78); Image.fromarray(np.stack([b(w), b(w2), b(rumore(256, [4, 8, 16], 79))], -1)).save(f"{PUB}/rumore.webp", lossless=True)
    prova = Image.new("RGB", (8 * 256, 4 * 256))
    for i in range(16): prova.paste(Image.fromarray(C[i]).resize((256, 256)), ((i % 8) * 256, (i // 8) * 512)); prova.paste(Image.fromarray(Nn[i]).resize((256, 256)), ((i % 8) * 256, (i // 8) * 512 + 256))
    prova.save(f"{DATI}/materiali_prova.jpg"); print({f: round(os.path.getsize(f"{PUB}/{f}") / 1e6, 2) for f in ("materiali.webp", "normali.webp", "materiali_a.webp", "materiali_b.webp", "normali_a.webp", "normali_b.webp")})
