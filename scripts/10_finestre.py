"""Finestre, persiane, portoni e vetrine disegnati via codice. 16 livelli 256x384: colore+copertura e maschere (vetro, persiana, incavo)."""
from comune import *
from PIL import Image, ImageDraw, ImageFilter
W, H, S = 256, 384, 4
SER, SER2, SCU = (134, 131, 122), (112, 109, 101), (88, 85, 78); LEG = (74, 50, 34); BIA = (222, 214, 198); VET = (30, 34, 38)
rng = np.random.default_rng(1300)
class E:
    def __init__(s):
        s.c = Image.new("RGB", (W * S, H * S), (150, 140, 125)); s.a = Image.new("L", s.c.size, 0); s.g = Image.new("L", s.c.size, 0); s.p = Image.new("L", s.c.size, 0); s.o = Image.new("L", s.c.size, 255)
        s.d = {k: ImageDraw.Draw(getattr(s, k)) for k in "cagpo"}
    def forma(s, f, xy, col, vetro=0, pers=0, cop=255, occ=255, **k):
        q = [(x * S, y * S) for x, y in xy] if f == "polygon" else [xy[0] * S, xy[1] * S, xy[2] * S, xy[3] * S]
        for n, v in (("c", col), ("a", cop), ("g", vetro), ("p", pers), ("o", occ)): getattr(s.d[n], f)(q, fill=v, **k)
    def r(s, x0, y0, x1, y1, col, **k): s.forma("rectangle", (x0, y0, x1, y1), col, **k)
    def arco(s, x0, y0, x1, y1, col, **k):      # rettangolo con testa a tutto sesto, y0 = cima
        R = (x1 - x0) / 2; t = np.linspace(0, np.pi, 40); s.forma("polygon", [(x0, y1)] + [((x0 + x1) / 2 - R * np.cos(a), y0 + R - R * np.sin(a)) for a in t] + [(x1, y1)], col, **k)
    def esci(s):
        A = np.asarray(s.a.resize((W, H), Image.BOX)); c = np.asarray(s.c.resize((W, H), Image.BOX)).astype(float); n = rng.random((H, W, 1)); c = c * (.93 + .12 * n)
        return np.dstack([np.clip(c, 0, 255).astype(np.uint8), A]), np.dstack([np.asarray(getattr(s, k).resize((W, H), Image.BOX)) for k in "gpo"])
def vetri(e, x0, y0, x1, y1, nx=2, ny=3, tel=BIA, sp=5, arco=False):
    (e.arco if arco else e.r)(x0, y0, x1, y1, tel, occ=200)
    cx = (x1 - x0) / nx; R = (x1 - x0) / 2; top = y0 + (R if arco else 0); cy = (y1 - top) / ny
    for i in range(nx):
        for j in range(ny): e.r(x0 + i * cx + sp, top + j * cy + sp * .8, x0 + (i + 1) * cx - sp, top + (j + 1) * cy - sp * .6, VET, vetro=255)
    if arco: e.arco(x0 + sp, y0 + sp, x1 - sp, top, VET, vetro=255); e.r((x0 + x1) / 2 - sp * .6, y0, (x0 + x1) / 2 + sp * .6, top, tel)
def persiana(e, x0, y0, x1, y1, aperta=False):
    e.r(x0, y0, x1, y1, (96, 96, 96), pers=255); m = 6
    for a, b in ((y0 + m, (y0 + y1) / 2 - 3), ((y0 + y1) / 2 + 3, y1 - m)):
        e.r(x0 + m, a, x1 - m, b, (60, 60, 60), pers=255, occ=190); y = a
        while y < b - 3: e.r(x0 + m, y, x1 - m, y + 4.2, (112, 112, 112), pers=255); y += 6.6
    if aperta: e.r(x1 - 2, y0 + 4, x1 + 5, y1 + 3, (70, 64, 56), cop=110)
def cornice(e, x0, y0, x1, y1, t=14, col=SER, sill=True, arco=False):
    (e.arco if arco else e.r)(x0 - t, y0 - t, x1 + t, y1, col); (e.arco if arco else e.r)(x0 - 3, y0 - 3, x1 + 3, y1, SER2, occ=170)
    if sill: e.r(x0 - t - 7, y1, x1 + t + 7, y1 + 12, col); e.r(x0 - t - 4, y1 + 12, x1 + t + 4, y1 + 17, SCU, occ=130)
L = []
e = E(); cornice(e, 78, 22, 178, 350, 7, (176, 166, 148)); vetri(e, 78, 22, 178, 350); persiana(e, 8, 16, 72, 354, True); persiana(e, 184, 16, 248, 354, True); L.append(e)          # 0 persiane aperte
e = E(); cornice(e, 22, 20, 234, 352, 9, (176, 166, 148)); persiana(e, 24, 20, 127, 352); persiana(e, 129, 20, 232, 352); L.append(e)                                                   # 1 chiuse
e = E(); e.r(18, 6, 238, 22, SER); e.r(24, 22, 232, 32, SER2, occ=140); e.r(38, 32, 218, 52, SER); cornice(e, 58, 58, 198, 338, 20); vetri(e, 58, 58, 198, 338); e.r(40, 355, 66, 376, SER2); e.r(190, 355, 216, 376, SER2); L.append(e)      # 2 pietra serena
e = E(); e.arco(6, 6, 250, 368, (150, 134, 106)); e.arco(20, 22, 236, 368, (128, 113, 88), occ=170)                                                                                      # 3 bifora
for k in range(9):
    a = np.pi * (k + .5) / 9; cx, cy = 128, 128; e.forma("polygon", [(cx - 108 * np.cos(a - .015), cy - 106 * np.sin(a - .015)), (cx - 122 * np.cos(a - .015), cy - 122 * np.sin(a - .015)), (cx - 122 * np.cos(a + .015), cy - 122 * np.sin(a + .015)), (cx - 108 * np.cos(a + .015), cy - 106 * np.sin(a + .015))], SCU)
e.r(30, 130, 226, 352, (128, 113, 88)); vetri(e, 34, 122, 121, 350, 1, 4, (92, 72, 52), 5, True); vetri(e, 135, 122, 222, 350, 1, 4, (92, 72, 52), 5, True); e.r(122, 160, 134, 350, (188, 178, 156)); e.forma("ellipse", (108, 66, 148, 106), (84, 76, 62)); e.forma("ellipse", (114, 72, 142, 100), VET, vetro=255); e.r(2, 350, 254, 368, (150, 134, 106)); L.append(e)
e = E(); e.r(14, 16, 242, 356, (196, 190, 178)); vetri(e, 22, 24, 234, 348, 2, 1, (236, 234, 228), 7); e.r(22, 24, 234, 24 + 96, (206, 200, 188))                                          # 4 moderna con avvolgibile
for y in range(28, 118, 8): e.r(22, y, 234, y + 1.6, (168, 162, 150))
e.r(8, 356, 248, 368, (180, 174, 162)); L.append(e)
e = E(); cornice(e, 40, 26, 216, 366, 20, (156, 148, 130), False, True); vetri(e, 40, 26, 216, 366, 3, 7, (60, 58, 54), 3, True); L.append(e)                                               # 5 chiesa
e = E(); e.arco(4, 4, 252, 384, SER)                                                                                                                                                         # 6 portone ad arco
for k in range(11):
    a = np.pi * k / 11 + .14; e.forma("polygon", [(128 - 92 * np.cos(a), 128 - 92 * np.sin(a)), (128 - 124 * np.cos(a), 128 - 124 * np.sin(a)), (128 - 124 * np.cos(a + .022), 128 - 124 * np.sin(a + .022)), (128 - 92 * np.cos(a + .022), 128 - 92 * np.sin(a + .022))], SCU)
for y in range(150, 384, 42): e.r(4, y, 36, y + 2.5, SCU); e.r(220, y, 252, y + 2.5, SCU)
e.arco(36, 36, 220, 384, SCU, occ=110); e.arco(42, 42, 214, 384, LEG, occ=190); e.arco(50, 50, 206, 128, VET, vetro=200, occ=180)
for k in range(1, 6): a = np.pi * k / 6; e.forma("polygon", [(128, 126), (128 - 80 * np.cos(a) - 1.5, 128 - 80 * np.sin(a)), (128 - 80 * np.cos(a) + 1.5, 128 - 80 * np.sin(a))], (40, 36, 32))
e.r(42, 124, 214, 134, (92, 64, 44)); e.r(126.5, 134, 129.5, 384, (34, 24, 16))
for x0, x1 in ((50, 120), (136, 206)):
    for y0, y1 in ((144, 206), (214, 292), (300, 372)): e.r(x0, y0, x1, y1, (54, 36, 24), occ=170); e.r(x0 + 6, y0 + 6, x1 - 6, y1 - 6, (88, 60, 41)); e.r(x0 + 12, y0 + 12, x1 - 12, y1 - 12, (78, 53, 36))
e.forma("ellipse", (112, 246, 120, 254), (186, 150, 80)); e.forma("ellipse", (136, 246, 144, 254), (186, 150, 80)); L.append(e)
e = E(); e.r(14, 8, 242, 384, SER); e.r(38, 34, 218, 384, SCU, occ=120); e.r(44, 40, 212, 100, VET, vetro=200); e.r(44, 100, 212, 108, (92, 64, 44)); e.r(44, 108, 212, 384, LEG); e.r(126, 108, 130, 384, (34, 24, 16))         # 7 porta
for x0, x1 in ((54, 118), (138, 202)):
    for y0, y1 in ((122, 236), (248, 372)): e.r(x0, y0, x1, y1, (54, 36, 24), occ=170); e.r(x0 + 7, y0 + 7, x1 - 7, y1 - 7, (90, 62, 42))
L.append(e)
e = E(); e.arco(2, 6, 254, 384, SER); e.arco(22, 26, 234, 384, SCU, occ=120); e.arco(26, 30, 230, 384, (58, 46, 36)); e.arco(33, 37, 223, 384, VET, vetro=255); e.r(26, 128, 230, 138, (58, 46, 36)); e.r(26, 330, 230, 384, (58, 46, 36))    # 8 vetrina ad arco
e.r(124, 138, 132, 330, (58, 46, 36)); e.r(26, 138, 32, 384, (58, 46, 36)); L.append(e)
e = E(); e.r(0, 10, 256, 384, SER); e.r(12, 22, 244, 384, SCU, occ=130); e.r(12, 22, 244, 74, (58, 60, 58)); e.r(12, 76, 244, 384, (52, 50, 48)); e.r(20, 84, 156, 344, VET, vetro=255); e.r(166, 84, 236, 372, VET, vetro=255); e.r(20, 344, 156, 372, (70, 64, 58)); L.append(e)   # 9 vetrina
e = E(); cornice(e, 40, 40, 216, 340, 20, SER); vetri(e, 40, 40, 216, 340, 2, 2, (120, 108, 92), 6)                                                                                         # 10 inferriata
for x in range(52, 216, 30): e.r(x, 34, x + 5, 346, (40, 38, 36))
for y in range(74, 340, 52): e.r(34, y, 222, y + 5, (40, 38, 36))
L.append(e)
e = E(); e.r(4, 4, 252, 384, (150, 142, 126)); e.r(20, 22, 236, 384, SCU, occ=130); e.r(24, 26, 232, 384, (104, 108, 104))                                                                     # 11 saracinesca
for y in range(30, 384, 11): e.r(24, y, 232, y + 2.5, (74, 78, 76)); e.r(24, y + 2.5, 232, y + 4.5, (128, 132, 128))
L.append(e)
e = E(); cornice(e, 34, 34, 222, 336, 10, (170, 160, 142)); vetri(e, 34, 34, 222, 336, 2, 1, (198, 190, 172), 11); L.append(e)                                                                # 12 finestrella
e = E(); cornice(e, 78, 22, 178, 350, 7, (176, 166, 148)); vetri(e, 78, 22, 178, 350); persiana(e, 8, 16, 72, 354, True); persiana(e, 128, 20, 178, 352); L.append(e)                         # 13 socchiusa
e = E(); e.r(14, 4, 242, 18, BIA); e.r(22, 18, 234, 28, (150, 142, 128), occ=140); cornice(e, 52, 46, 204, 330, 17, (206, 198, 182)); vetri(e, 52, 46, 204, 330)                               # 14 ottocento con balaustrino
for x in range(48, 208, 13): e.r(x, 268, x + 4, 330, (52, 50, 48))
e.r(42, 262, 214, 269, (52, 50, 48)); L.append(e)
e = E(); e.r(16, 6, 240, 24, SER); cornice(e, 54, 44, 202, 312, 20, SER); vetri(e, 54, 44, 202, 312, 2, 3, (110, 92, 72), 5)                                                                   # 15 inginocchiata
for x in range(62, 202, 24): e.r(x, 40, x + 5, 318, (40, 38, 36))
for y in range(76, 312, 46): e.r(50, y, 206, y + 5, (40, 38, 36))
e.forma("polygon", [(40, 328), (66, 328), (60, 380), (46, 380)], SER2); e.forma("polygon", [(190, 328), (216, 328), (210, 380), (196, 380)], SER2); L.append(e)
Q = [x.esci() for x in L]
# il colore si estende sotto le zone trasparenti: niente aloni quando si rimpicciolisce
from scipy import ndimage as ndi
def pieno(c):
    a = c[..., 3] > 8; i = ndi.distance_transform_edt(~a, return_distances=False, return_indices=True); c = c.copy(); c[..., :3] = c[..., :3][tuple(i)]; return c
Image.fromarray(np.concatenate([pieno(q[0]) for q in Q])).save(f"{PUB}/finestre.png"); Image.open(f"{PUB}/finestre.png").save(f"{PUB}/finestre.webp", quality=88, method=6, exact=True); os.remove(f"{PUB}/finestre.png")
Image.fromarray(np.concatenate([q[1] for q in Q])).save(f"{PUB}/finestre_m.webp", quality=90, method=6)
big = Image.new("RGB", (W * 8, H * 2), (214, 184, 134))
for i, q in enumerate(Q): im = Image.fromarray(q[0]); big.paste(im, ((i % 8) * W, (i // 8) * H), im)
big.save(f"{DATI}/finestre_prova.png"); print(os.path.getsize(f"{PUB}/finestre.webp") / 1e6, os.path.getsize(f"{PUB}/finestre_m.webp") / 1e6)
