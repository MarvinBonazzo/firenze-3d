"""Finestre, persiane, portoni e vetrine: 16 livelli con profondita' vera.
Escono tre strisce (colore+copertura, maschere vetro/persiana/occlusione, rilievo: normale x, normale y, altezza) in due misure."""
from comune import *
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
W, H, S = 256, 384, 4; PH = f"{DATI}/polyhaven"
SER, SER2, SCU = (150, 147, 138), (132, 129, 120), (112, 109, 101); LEG = (92, 64, 44); BIA = (226, 219, 204); VET = (30, 34, 38); FER = (38, 37, 36); INC = (176, 166, 148)
rng = np.random.default_rng(1300)
class E:
    """ogni forma ha colore, copertura, vetro, persiana, occlusione, altezza dal muro in metri e materiale (1 pietra, 2 legno, 3 vernice)"""
    def __init__(s, lx, ly):
        s.m = (lx, ly); z = (W * S, H * S); s.c = Image.new("RGB", z, (150, 140, 125)); s.a, s.g, s.p, s.t = (Image.new("L", z, 0) for _ in range(4)); s.o = Image.new("L", z, 255); s.h = Image.new("F", z, 0.); s.d = {k: ImageDraw.Draw(getattr(s, k)) for k in "cagpoht"}
    def forma(s, f, xy, col, vetro=0, pers=0, cop=255, occ=255, alt=0., mat=1, **k):
        q = [(x * S, y * S) for x, y in xy] if f == "polygon" else [v * S for v in xy]
        if f != "polygon" and (q[2] < q[0] or q[3] < q[1]): return
        for n, v in (("c", col), ("a", cop), ("g", vetro), ("p", pers), ("o", occ), ("h", float(alt)), ("t", mat)): getattr(s.d[n], f)(q, fill=v, **k)
    def r(s, x0, y0, x1, y1, col, **k): s.forma("rectangle", (x0, y0, x1, y1), col, **k)
    def arco(s, x0, y0, x1, y1, col, **k):
        R = (x1 - x0) / 2; t = np.linspace(0, np.pi, 60); s.forma("polygon", [(x0, y1)] + [((x0 + x1) / 2 - R * np.cos(a), y0 + R - R * np.sin(a)) for a in t] + [(x1, y1)], col, **k)
    def esci(s, tex):
        A = np.asarray(s.a).astype(np.float32) / 255; c = np.asarray(s.c).astype(np.float32); t = np.asarray(s.t); h = np.asarray(s.h).astype(np.float32)
        lx, ly = s.m; ny, nx = h.shape; yy, xx = np.mgrid[0:ny, 0:nx]
        for k, (n, sc, f) in {1: ("ser", 1.4, .9), 2: ("leg", .8, .8), 3: ("ver", .9, .45)}.items():          # grana fotografica di pietra e legno
            T_ = tex[n]; q = T_[(yy / ny * ly / sc * 1024).astype(int) % 1024, (xx / nx * lx / sc * 1024 + 300 * k).astype(int) % 1024]; c = np.where((t == k)[..., None], c * (1 + (q - 1) * f)[..., None], c)
        h = ndi.gaussian_filter(h, 1.1); mx, my = lx / nx, ly / ny; gy, gx = np.gradient(h); n = np.stack([-gx / mx * .75, gy / my * .75, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        occ = np.asarray(s.o).astype(np.float32) / 255; buio = ndi.gaussian_filter(h, 14); occ = np.clip(occ * np.clip(1 - np.maximum(buio - h, 0) * 5.5, .25, 1), 0, 1)
        g = [np.dstack([c / 255, A]), np.dstack([np.asarray(s.g) / 255, np.asarray(s.p) / 255, occ]), np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, h / .64 + .5])]; g[0] = np.clip(g[0], 0, 1); out = []
        for z in (2, 4): out.append([np.clip(x[:ny // z * z, :nx // z * z].reshape(ny // z, z, nx // z, z, -1).mean((1, 3)), 0, 1) for x in g])
        return out
def vetri(e, x0, y0, x1, y1, nx=2, ny=3, tel=BIA, sp=3.4, arco=False, fondo=-.16):
    """telaio in legno e lastre di vetro, in fondo al vano"""
    (e.arco if arco else e.r)(x0, y0, x1, y1, tel, occ=235, alt=fondo + .035, mat=3); cx = (x1 - x0) / nx; R = (x1 - x0) / 2; top = y0 + (R if arco else 0); cy = (y1 - top) / ny
    if arco: e.arco(x0 + sp, y0 + sp, x1 - sp, top, VET, vetro=255, alt=fondo, mat=0); e.r((x0 + x1) / 2 - sp * .4, y0, (x0 + x1) / 2 + sp * .4, top, tel, alt=fondo + .02, mat=3)
    for i in range(nx):
        for j in range(ny): a, b, c, d = x0 + i * cx + sp, top + j * cy + sp * .45, x0 + (i + 1) * cx - sp, top + (j + 1) * cy - sp * .45; e.r(a, b + (sp * .6 if j == 0 else 0), c, d - (sp * .9 if j == ny - 1 else 0), VET, vetro=255, alt=fondo, mat=0)
def persiana(e, x0, y0, x1, y1, h=.05, div=2):
    """anta alla fiorentina: telaio, stecche inclinate, traversa a meta'"""
    e.r(x0, y0, x1, y1, (100, 100, 100), pers=255, alt=h, mat=3); m = 5.5; T_ = (y1 - y0) / div
    for k in range(div):
        a, b = y0 + k * T_ + (m if k == 0 else 2.5), y0 + (k + 1) * T_ - (m if k == div - 1 else 2.5); e.r(x0 + m, a, x1 - m, b, (50, 50, 50), pers=255, occ=150, alt=h - .03, mat=3); y = a + 1
        while y < b - 4: e.r(x0 + m, y, x1 - m, y + 2.2, (92, 92, 92), pers=255, alt=h - .016, mat=3); e.r(x0 + m, y + 2.2, x1 - m, y + 4.6, (110, 110, 110), pers=255, alt=h - .004, mat=3); y += 6.8
def vano(e, x0, y0, x1, y1, t=6, col=INC, arco=False, sp=.02, sill=True, agg=.10):
    """riquadro di pietra attorno al vano, spalletta e davanzale"""
    f = e.arco if arco else e.r
    if t: f(x0 - t, y0 - t, x1 + t, y1 + (0 if arco else t * .3), col, alt=sp); f(x0 - t * .45, y0 - t * .45, x1 + t * .45, y1, tuple(int(v * .97) for v in col), alt=sp + .012 if t > 9 else sp)
    f(x0, y0, x1, y1, tuple(int(v * .80) for v in col), occ=200, alt=-.13)
    if sill: e.r(x0 - t - 6, y1, x1 + t + 6, y1 + 9, col, alt=agg); e.r(x0 - t - 3, y1 + 9, x1 + t + 3, y1 + 13, tuple(int(v * .85) for v in col), occ=190, alt=agg * .5)
def grata(e, x0, y0, x1, y1, px, py, h=.05):
    for y in np.arange(y0 + py * .7, y1, py): e.r(x0 - 5, y, x1 + 5, y + 3.4, FER, alt=h, mat=3)
    for x in np.arange(x0 + px * .6, x1, px): e.r(x, y0 - 3, x + 3.4, y1 + 3, FER, alt=h + .015, mat=3)
def pannelli(e, x0, x1, ys, col, h, m=6):
    for y0, y1 in ys: e.r(x0, y0, x1, y1, tuple(int(v * .7) for v in col), occ=190, alt=h - .022, mat=2); e.r(x0 + m * .6, y0 + m * .6, x1 - m * .6, y1 - m * .6, tuple(int(v * .95) for v in col), alt=h - .012, mat=2); e.r(x0 + m * 1.7, y0 + m * 1.7, x1 - m * 1.7, y1 - m * 1.7, col, alt=h + .006, mat=2)
L = []; MAR = (120, 92, 66)
e = E(2.1, 2.05); vano(e, 80, 24, 176, 350, 6); vetri(e, 80, 24, 176, 350); persiana(e, 9, 18, 76, 354); persiana(e, 180, 18, 247, 354); L.append(e)                                      # 0 persiane aperte
e = E(1.2, 2.05); vano(e, 24, 22, 232, 352, 9); persiana(e, 25, 22, 127, 352, -.03); persiana(e, 129, 22, 231, 352, -.03); L.append(e)                                                     # 1 persiane chiuse
e = E(1.9, 3.0); e.r(16, 5, 240, 13, SER, alt=.20); e.r(22, 13, 234, 21, SER2, alt=.14); e.r(30, 21, 226, 30, SER, alt=.08); e.r(38, 30, 218, 52, SER, alt=.03); vano(e, 60, 58, 196, 338, 19, SER, sp=.05, agg=.14); vetri(e, 60, 58, 196, 338, 2, 4)       # 2 pietra serena con cornicione
for x in (42, 192): e.r(x, 351, x + 22, 376, SER2, alt=.09); e.r(x + 4, 366, x + 18, 376, SER2, alt=.05)
L.append(e)
e = E(2.4, 3.5); PF, PF2 = (166, 148, 118), (148, 131, 102); e.arco(6, 6, 250, 356, PF, alt=.05)                                                                                              # 3 bifora
for k in range(9):
    a = np.pi * (k + .5) / 9; P = lambda r_, b: (128 - r_ * np.cos(b), 128 - r_ * np.sin(b)); w = .155; e.forma("polygon", [P(100, a - w), P(121, a - w), P(121, a + w), P(100, a + w)], PF if k % 2 else tuple(int(v * 1.06) for v in PF), alt=.065 + .01 * (k % 2))
e.arco(29, 29, 227, 352, PF2, occ=220, alt=-.03)
for x in (34, 134): e.arco(x, 122, x + 88, 352, PF2, alt=.0); e.arco(x + 6, 128, x + 82, 352, (90, 80, 62), occ=190, alt=-.16); vetri(e, x + 6, 128, x + 82, 350, 2, 4, (96, 74, 54), 3, True, -.2)
e.r(124, 170, 132, 350, (206, 196, 176), alt=.03); e.r(119, 160, 137, 170, (196, 186, 166), alt=.05); e.r(119, 344, 137, 352, (196, 186, 166), alt=.05); e.forma("ellipse", (106, 62, 150, 106), PF, alt=.0); e.forma("ellipse", (112, 68, 144, 100), VET, vetro=255, alt=-.16, mat=0); e.r(1, 352, 255, 362, PF, alt=.14); e.r(5, 362, 251, 369, PF2, alt=.08); L.append(e)
e = E(1.8, 1.65); vano(e, 18, 18, 238, 354, 4, (204, 198, 186), agg=.06); vetri(e, 20, 20, 236, 352, 2, 1, (236, 234, 228), 6, fondo=-.12); e.r(20, 20, 236, 118, (206, 200, 188), alt=-.07, mat=3)     # 4 moderna con avvolgibile
for y in np.arange(22, 116, 7.5): e.r(20, y, 236, y + 1.6, (170, 164, 152), alt=-.085, mat=3)
L.append(e)
e = E(1.6, 4.2); vano(e, 42, 28, 214, 372, 20, (176, 167, 148), True, .04, False); vetri(e, 42, 28, 214, 372, 4, 9, (62, 60, 56), 2, True, -.24); L.append(e)                                     # 5 finestra di chiesa
def portale(e, ch=.0):
    for k in range(13):
        a = np.pi * (k + .5) / 13; P = lambda r_, b: (128 - r_ * np.cos(b), 126 - r_ * np.sin(b)); w = np.pi / 26 - .008; v = 1 + (.05 if k % 2 else -.03); e.forma("polygon", [P(90, a - w), P(124, a - w), P(124, a + w), P(90, a + w)], tuple(int(q * v) for q in SER), alt=.05 + ch)
    for j, y in enumerate(np.arange(128, 384, 37)): v = 1 + (.05 if j % 2 else -.03); e.r(4, y, 36, y + 35, tuple(int(q * v) for q in SER), alt=.05 + ch); e.r(220, y, 252, y + 35, tuple(int(q * v) for q in SER), alt=.05 + ch)
e = E(2.7, 4.0); e.arco(4, 2, 252, 384, SCU, alt=.01); portale(e); e.arco(37, 37, 219, 384, SCU, occ=150, alt=-.22); e.arco(42, 42, 214, 384, LEG, alt=-.19, mat=2); e.arco(50, 50, 206, 122, VET, vetro=235, alt=-.23, mat=0)   # 6 portone ad arco
for k in range(1, 8): a = np.pi * k / 8; e.forma("polygon", [(128 - 2, 124), (128 - 80 * np.cos(a) - 1.2, 126 - 78 * np.sin(a)), (128 - 80 * np.cos(a) + 1.2, 126 - 78 * np.sin(a)), (130, 124)], FER, alt=-.18, mat=3)
e.forma("ellipse", (114, 112, 142, 140), FER, alt=-.17, mat=3); e.r(42, 122, 214, 134, (104, 74, 52), alt=-.15, mat=2); e.r(127, 134, 129, 384, (34, 24, 16), alt=-.21, mat=2)
for x0, x1 in ((49, 122), (134, 207)): pannelli(e, x0, x1, ((142, 200), (208, 290), (298, 374)), LEG, -.19)
for x in (112, 137): e.forma("ellipse", (x, 246, x + 8, 254), (196, 160, 92), alt=-.13, mat=0)
L.append(e)
e = E(1.45, 2.75); e.r(12, 4, 244, 16, SER2, alt=.09); e.r(16, 12, 240, 384, SER, alt=.04); e.r(40, 36, 216, 384, SCU, occ=160, alt=-.2); e.r(44, 40, 212, 96, VET, vetro=235, alt=-.21, mat=0); e.r(126.5, 40, 129.5, 96, LEG, alt=-.19, mat=2); e.r(44, 96, 212, 104, (104, 74, 52), alt=-.15, mat=2); e.r(44, 104, 212, 384, LEG, alt=-.18, mat=2); e.r(127, 104, 129, 384, (34, 24, 16), alt=-.2, mat=2)   # 7 porta
for x0, x1 in ((52, 119), (137, 204)): pannelli(e, x0, x1, ((114, 232), (242, 374)), LEG, -.18)
e.forma("ellipse", (132, 240, 140, 248), (196, 160, 92), alt=-.13, mat=0); L.append(e)
e = E(3.0, 3.5); LE2 = (74, 60, 48); e.arco(4, 2, 252, 384, SCU, alt=.01); portale(e); e.arco(37, 37, 219, 384, SCU, occ=160, alt=-.24); e.arco(40, 40, 216, 384, LE2, alt=-.2, mat=2); e.arco(45, 45, 211, 124, VET, vetro=255, alt=-.23, mat=0); e.r(40, 124, 216, 132, LE2, alt=-.17, mat=2)  # 8 vetrina ad arco
for a, b in ((45, 97), (102, 154), (159, 211)): e.r(a, 134, b, 334, VET, vetro=255, alt=-.23, mat=0); e.r(a + 3, 342, b - 3, 378, tuple(int(v * .8) for v in LE2), alt=-.21, mat=2)
L.append(e)
e = E(3.0, 3.5); e.r(0, 8, 256, 384, SER, alt=.03); e.r(10, 20, 246, 384, SCU, occ=170, alt=-.18); e.r(10, 20, 246, 66, (62, 60, 56), alt=-.02, mat=3); e.r(12, 68, 244, 384, (54, 50, 46), alt=-.12, mat=3); e.r(18, 74, 158, 346, VET, vetro=255, alt=-.15, mat=0); e.r(168, 74, 238, 374, VET, vetro=255, alt=-.15, mat=0); e.r(18, 350, 158, 380, (76, 68, 60), alt=-.1, mat=2); e.r(174, 214, 177, 250, (170, 165, 155), alt=-.08, mat=0); L.append(e)   # 9 vetrina
e = E(1.2, 1.5); vano(e, 42, 42, 214, 336, 19, SER, sp=.045); vetri(e, 42, 42, 214, 336, 2, 2, MAR, 5); grata(e, 42, 42, 214, 336, 30, 56); L.append(e)                                        # 10 inferriata
e = E(2.4, 2.7); e.r(4, 4, 252, 384, (164, 156, 140), alt=.02); e.r(20, 22, 236, 384, SCU, occ=170, alt=-.14)                                                                             # 11 saracinesca
for y in np.arange(24, 384, 9): e.r(22, y, 234, y + 6.4, (128, 131, 126), alt=-.09, mat=3); e.r(22, y + 6.4, 234, y + 9, (92, 95, 92), alt=-.115, mat=3)
e.r(118, 372, 138, 378, FER, alt=-.05, mat=3); L.append(e)
e = E(1.1, 1.0); vano(e, 36, 36, 220, 336, 10, (186, 176, 158), agg=.07); vetri(e, 36, 36, 220, 336, 2, 1, (206, 198, 182), 8); L.append(e)                                                 # 12 finestrella
e = E(2.1, 2.05); vano(e, 80, 24, 176, 350, 6); vetri(e, 80, 24, 176, 350); persiana(e, 9, 18, 76, 354); persiana(e, 129, 22, 177, 352, -.02); L.append(e)                                     # 13 socchiusa
e = E(2.2, 2.4); e.r(14, 3, 242, 11, BIA, alt=.19); e.r(20, 11, 236, 18, tuple(int(v * .94) for v in BIA), alt=.13); e.r(28, 18, 228, 27, BIA, alt=.07); vano(e, 54, 44, 202, 334, 16, (212, 204, 188), sp=.045); vetri(e, 54, 44, 202, 334)            # 14 ottocento con ringhierina
for x in np.arange(50, 206, 10.5): e.r(x, 274, x + 2.6, 334, FER, alt=.07, mat=3)
e.r(44, 268, 212, 273, FER, alt=.09, mat=3); L.append(e)
e = E(1.65, 2.3); e.r(14, 5, 242, 14, SER, alt=.17); e.r(24, 14, 232, 24, SER2, alt=.09); vano(e, 56, 44, 200, 312, 19, SER, sp=.05, agg=.16); vetri(e, 56, 44, 200, 312, 2, 3, MAR, 4); grata(e, 56, 44, 200, 312, 26, 50, .07)                        # 15 inginocchiata
for x in (42, 190): e.forma("polygon", [(x, 326), (x + 24, 326), (x + 18, 380), (x + 6, 380)], SER2, alt=.10)
L.append(e)
def grana(n, liv=1.):
    a = np.asarray(Image.open(f"{PH}/{n}_Diffuse.jpg").convert("L").resize((1024, 1024))).astype(np.float32); a = a - ndi.gaussian_filter(a, 50, mode="wrap") * .6 + a.mean() * .6; a = a / a.mean(); return np.clip(1 + (a - 1) * liv, .3, 1.7)
tex = dict(ser=grana("grey_plaster_02", .8), leg=np.rot90(grana("wood_planks", .8)), ver=grana("white_rough_plaster", .35))
if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex: Q = list(ex.map(lambda x: x.esci(tex), L))
    def pieno(c):                     # il colore si estende sotto le zone trasparenti: niente aloni quando si rimpicciolisce
        a = c[..., 3] > .03; i = ndi.distance_transform_edt(~a, return_distances=False, return_indices=True); c = c.copy(); c[..., :3] = c[..., :3][tuple(i)]; return c
    b = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    for z, su in ((0, "_g"), (1, "")):
        F_ = np.concatenate([b(pieno(q[z][0])) for q in Q]); Image.fromarray(F_[..., :3]).save(f"{PUB}/finestre{su}.webp", quality=84, method=5); Image.fromarray(F_[..., 3]).save(f"{PUB}/finestre_t{su}.webp", quality=92, method=5); Image.fromarray(np.concatenate([b(q[z][1]) for q in Q])).save(f"{PUB}/finestre_m{su}.webp", quality=84, method=5); Image.fromarray(np.concatenate([b(q[z][2]) for q in Q])).save(f"{PUB}/finestre_n{su}.webp", quality=86, method=5)
    big = Image.new("RGB", (W * 8, H * 4), (214, 184, 134))
    for i, q in enumerate(Q): im = Image.fromarray(b(q[1][0]), "RGBA"); big.paste(im, ((i % 8) * W, (i // 8) * H), im); big.paste(Image.fromarray(b(q[1][2])), ((i % 8) * W, (i // 8 + 2) * H))
    big.save(f"{DATI}/finestre_prova.png"); print({f: round(os.path.getsize(f"{PUB}/{f}.webp") / 1e6, 2) for f in ("finestre", "finestre_m", "finestre_n", "finestre_g", "finestre_m_g", "finestre_n_g")})
