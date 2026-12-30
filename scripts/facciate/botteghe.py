"""Atlante delle botteghe di Ponte Vecchio: vetrine ripulite dai nomi veri, tende con nomi inventati.
python blender/foto/botteghe.py  ->  .cache/tex/botteghe.png + botteghe.json (rettangoli e misure)"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from botteghe_orto import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
PPM, H, LATO = 106, 5.3, 2048
FONT = 'tools/fonts/ofl_'
class Bottega:
    def __init__(s, k): s.k = k; s.W, _ = misure(k); s.w, s.h = int(round(s.W * PPM)), int(round(H * PPM)); s.im = orto(k, 0, s.W, 0, H, PPM).astype(np.float32)
    def px(s, u0, v0, u1, v1): return max(0, round(u0 * PPM)), max(0, round((H - v1) * PPM)), min(s.w, round(u1 * PPM)), min(s.h, round((H - v0) * PPM))
    def prendi(s, u0, v0, u1, v1): x0, y0, x1, y1 = s.px(u0, v0, u1, v1); return s.im[y0:y1, x0:x1].copy()
    def posa(s, p, u0, v0, u1, v1, sfuma=5, m=None):
        x0, y0, x1, y1 = s.px(u0, v0, u1, v1); w, h = x1 - x0, y1 - y0; p = cv2.resize(p.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA if p.shape[1] > w else cv2.INTER_CUBIC); g = np.ones((h, w), np.float32)
        if sfuma:
            gx, gy = np.minimum(np.arange(w) + 1, np.arange(w)[::-1] + 1) / sfuma, np.minimum(np.arange(h) + 1, np.arange(h)[::-1] + 1) / sfuma
            if x0 == 0: gx[:w // 2] = 1
            if x1 == s.w: gx[w // 2:] = 1
            if y0 == 0: gy[:h // 2] = 1
            g = np.clip(np.minimum(gx[None], gy[:, None]), 0, 1)
        if m is not None: g = g * m
        z = s.im[y0:y1, x0:x1]; s.im[y0:y1, x0:x1] = z + (p - z) * g[..., None]
    def specchia(s, r, d, sfuma=8, da=None, forza=1.):
        """riempie d col pezzo pulito r ripetuto a specchio"""
        p = (da or s).prendi(*r); x0, y0, x1, y1 = s.px(*d); w, h = x1 - x0, y1 - y0
        q = np.concatenate([p, p[:, ::-1]] * (w // (2 * p.shape[1]) + 1), 1)[:, :w]; q = np.concatenate([q[::-1], q] * (h // (2 * p.shape[0]) + 1), 0)[-h:]; s.posa(q * forza, *d, sfuma)
    def copia(s, r, d, gira=False): p = s.prendi(*r); s.posa(p[:, ::-1] if gira else p, *d, 5)
    def togli(s, u0, v0, u1, v1, r=4):
        x0, y0, x1, y1 = s.px(u0, v0, u1, v1); m = np.zeros((s.h, s.w), np.uint8); m[y0:y1, x0:x1] = 255; s.im = cv2.inpaint(np.clip(s.im, 0, 255).astype(np.uint8), m, r, cv2.INPAINT_TELEA).astype(np.float32)
    def sfoca(s, u0, v0, u1, v1, r=5): x0, y0, x1, y1 = s.px(u0, v0, u1, v1); s.posa(cv2.GaussianBlur(s.im[y0:y1, x0:x1], (0, 0), r), u0, v0, u1, v1, 4)
    def buio(s, v0, v1, k):
        """ombra della tettoia: scende verso l'alto"""
        v = H - (np.arange(s.h) + .5) / PPM; s.im *= (1 - (1 - k) * np.clip((v - v0) / (v1 - v0), 0, 1) ** .8)[:, None, None]
    def scritta(s, testo, font, alto, cu, cv, col, largo=None):
        f = ImageFont.truetype(FONT + font, int(alto * PPM * 4)); b = f.getbbox(testo); m = Image.new('L', (b[2] - b[0] + 40, b[3] - b[1] + 40)); ImageDraw.Draw(m).text((20 - b[0], 20 - b[1]), testo, font=f, fill=255)
        k = .25 if largo is None else min(.25, largo * PPM / m.width); m = np.asarray(m.resize((max(1, int(m.width * k)), max(1, int(m.height * k))), Image.LANCZOS), np.float32) / 255; h, w = m.shape; x, y = int(cu * PPM - w / 2), int((H - cv) * PPM - h / 2); z = s.im[y:y + h, x:x + w]; s.im[y:y + h, x:x + w] = z + (np.array(col[::-1], np.float32) - z) * m[..., None]

ORO = (214, 178, 96)
def pulisci():
    b = {k: Bottega(k) for k in [*B, *SBIECO]}; pietra = b['b27']; P = (2.5, 3.6, 3.32, 4.2)          # pietra nuda in ombra
    q = pietra; q.specchia(P, (0, 4.34, q.W, H)); q.togli(3.45, 3.2, 3.61, 3.42)
    q = b['b28']; q.specchia(P, (0, 4.5, q.W, H), da=pietra); q.togli(.62, 2.95, .84, 4.55, 3); q.togli(2.42, 3.0, 2.58, 4.55, 3)
    q = b['b75']; q.specchia(P, (0, 3.62, q.W, H), da=pietra, forza=.8)
    q = b['b43']; q.specchia((.2, 3.45, .7, 4.1), (0, 4.12, q.W, H)); q.specchia((.2, 3.45, .7, 4.1), (1.8, 3.88, 2.5, 4.3), forza=.95)
    q = b['b49']; q.specchia(P, (0, 4.42, q.W, H), da=pietra, forza=.9)
    q = b['b51']; q.specchia((2.45, 3.62, 3.0, 4.35), (.55, 3.16, 2.95, 3.56), 6); q.specchia(P, (0, 4.62, q.W, H), da=pietra)
    q = b['b88']; q.specchia((.7, 4.2, 2.3, 4.8), (0, 4.85, q.W, H))
    q = b['b42']; q.specchia((.45, 3.62, .85, 4.4), (0, 4.42, q.W, H)); q.specchia((.9, 3.62, 1.4, 4.1), (0, 3.06, q.W, 3.56), 5, forza=.7); q.sfoca(1.55, 1.1, 2.0, 1.78, 1.6)
    q = b['b44']; q.specchia((.25, 3.5, 1.05, 4.2), (0, 4.24, q.W, H)); q.specchia((.25, 3.5, 1.05, 4.0), (0, 2.96, q.W, 3.42), 5, forza=.8)
    q = b['b48']; q.specchia((.25, 3.5, 1.05, 4.2), (0, 3.32, q.W, H), da=b['b44']); p = q.prendi(1.98, 1.13, 2.24, 2.02); q.posa(np.hstack([p, p[:, ::-1]]), 1.44, 1.13, 1.97, 2.02, 4); q.sfoca(.36, 1.7, .62, 1.95, 2)
    q = b['b47']; q.specchia((3.35, 3.7, 3.7, 4.35), (0, 4.4, q.W, H)); q.posa(np.repeat(np.repeat(q.prendi(.6, 2.6, .7, 3.4).mean((0, 1), keepdims=True), 8, 0), 8, 1), .62, 2.6, 3.18, 3.42, 3)
    q = b['b86']; q.specchia((.9, 4.05, 2.3, 4.35), (0, 4.3, q.W, H)); q.posa(np.full((8, 8, 3), 14.), .78, 3.6, 2.4, 3.92, 2)
    q.copia((.36, 1.0, 1.03, 1.46), (.36, .32, 1.03, .78)); q.copia((2.22, 1.0, 2.86, 1.46), (2.22, .32, 2.86, .78), True); q.copia((.42, 1.46, .98, 1.86), (.42, 1.88, .98, 2.34), True); q.copia((2.24, 1.0, 2.86, 1.46), (2.24, 1.86, 2.86, 2.34))
    q.copia((2.24, 1.08, 2.86, 1.4), (2.24, 1.48, 2.86, 1.8), True)
    q = b['b71']; q.specchia((.5, 3.45, 2.0, 3.95), (0, 3.9, q.W, H)); q.specchia((.5, 3.05, 1.9, 3.4), (1.95, 3.0, 3.6, 3.42), 6); q.togli(1.05, 2.18, 1.5, 2.28, 3); q.sfoca(2.6, 2.02, 3.1, 2.3, 2.5)
    q = b['b60']; q.specchia((4.1, 4.3, 5.3, 4.72), (0, 4.62, q.W, H), forza=1.)
    q.copia((.72, 1.44, 1.32, 1.98), (3.24, 1.46, 3.84, 2.04)); q.copia((.4, 1.44, 1.6, 2.0), (5.55, 1.46, 6.8, 2.04), True)
    for r in ((2.1, 1.2, 2.66, 2.05), (5.02, 1.15, 5.42, 2.12)): q.sfoca(*r, 1.7)
    return b
