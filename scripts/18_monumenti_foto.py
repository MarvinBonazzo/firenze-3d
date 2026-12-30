"""Fronti dei monumenti da foto vere (CC BY / CC0): quattro punti della foto e le loro misure in metri bastano a raddrizzarle.
Uscite: monumenti.webp e monumenti_a/_b.webp (un livello per foto), dati/monumenti_foto.json (piani per 11_monumenti.py), src/shader/monfoto.ts.
Con 'griglia NOME' salva la foto raddrizzata con la quadrettatura in metri, per prendere le misure."""
import sys, os, re, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "facciate"))
from comune import *
import cv2
from PIL import Image
FOTO = f"{DATI}/foto"
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "monumenti_misure.py")).read())
def leggi(f): p = [x for x in sorted(os.listdir(FOTO)) if x.startswith(f)][0]; return cv2.cvtColor(cv2.imread(f"{FOTO}/{p}"), cv2.COLOR_BGR2RGB)
def raddrizza(k, w, h, bordo=0.):
    """ritaglio [0,W]x[0,H] in metri (con un bordo per la griglia) alla misura voluta"""
    q = FRONTI[k]; im = leggi(q["foto"]); M = cv2.getPerspectiveTransform(np.float32(q["m"]), np.float32(q["px"])); W, H = q["W"], q["H"]
    ss = 2; U, V = np.meshgrid(-bordo + (np.arange(w * ss) + .5) / (w * ss) * (W + 2 * bordo), H + bordo - (np.arange(h * ss) + .5) / (h * ss) * (H + 2 * bordo))
    if "specchio" in q: m = q["specchio"]; V = np.where(V < m, 2 * m - V, V)          # sotto quella quota c'e' la gente: si ripete il muro subito sopra
    if "stira" in q: lim, lo = q["stira"]; V = np.where(V < lim, lo + np.maximum(V, 0) / lim * (lim - lo), V)          # piede tagliato dalla foto: si allungano gli ultimi centimetri
    U = U + q.get("x0", 0.); V = V + q.get("y0", 0.)
    P = np.stack([U, V, np.ones_like(U)], -1) @ M.T; r = cv2.remap(im, (P[..., 0] / P[..., 2]).astype(np.float32), (P[..., 1] / P[..., 2]).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); return cv2.resize(r, (w, h), interpolation=cv2.INTER_AREA)
def griglia(k):
    q = FRONTI[k]; b = 1.5; pp = min(1500 / (q["W"] + 2 * b), 1500 / (q["H"] + 2 * b)); w, h = int((q["W"] + 2 * b) * pp), int((q["H"] + 2 * b) * pp); a = raddrizza(k, w, h, b).copy(); s = 1 if q["W"] < 20 else 2
    for i in range(0, int(q["W"]) + 1, s): x = int((i + b) * pp); cv2.line(a, (x, 0), (x, h), (255, 0, 0) if i % 10 == 0 else (255, 230, 0), 1); cv2.putText(a, str(i), (x + 2, 12), 0, .45, (255, 0, 0), 1)
    for i in range(0, int(q["H"]) + 1, s): y = int((q["H"] + b - i) * pp); cv2.line(a, (0, y), (w, y), (255, 0, 0) if i % 10 == 0 else (255, 230, 0), 1); cv2.putText(a, str(i), (2, y - 2), 0, .45, (255, 0, 0), 1)
    Image.fromarray(a).save(f"foto/g_{k}.jpg", quality=90); print(k, a.shape)
def ripulisci(a, q):
    """toglie gente, cielo e differenze di luce lente; q['tappa'] = rettangoli in metri da coprire copiando un'altra zona (da, a)"""
    h, w = a.shape[:2]; a = a.astype(np.float32); X = lambda u: int(np.clip(u / q["W"], 0, 1) * w); Y = lambda v: int(np.clip(1 - v / q["H"], 0, 1) * h)
    for (u0, v0, u1, v1), (s0, t0, sx) in q.get("tappa", []):
        x0, x1, y0, y1 = X(u0), X(u1), Y(v1), Y(v0); m = np.float32([[1, 0, 0]]); src = a[Y(t0 + v1 - v0):Y(t0 + v1 - v0) + y1 - y0, X(s0):X(s0) + x1 - x0].copy(); src = src[:, ::-1] if sx < 0 else src
        if src.shape != a[y0:y1, x0:x1].shape: src = cv2.resize(src, (x1 - x0, y1 - y0))
        f = max(3, min(x1 - x0, y1 - y0) // 12); g = np.clip(np.minimum(np.minimum(np.arange(x1 - x0) + 1, np.arange(x1 - x0)[::-1] + 1)[None], (np.minimum(np.arange(y1 - y0) + 1, 9999))[:, None]) / f, 0, 1)[..., None]; a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - g) + src * g
    l = a / 255; l = np.where(l <= .04045, l / 12.92, ((l + .055) / 1.055) ** 2.4); lum = l @ np.array([.3, .6, .1], np.float32); fuori = q.get("cielo"); m = np.ones_like(lum)
    if fuori: P = np.array([[X(u), Y(v)] for u, v in fuori], np.int32); m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [P], 1); m = m.astype(np.float32)
    k = w / 5; med = cv2.GaussianBlur(lum * m, (0, 0), k) / np.maximum(cv2.GaussianBlur(m, (0, 0), k), .02); t = (lum * m).sum() / m.sum(); gu = (t / np.maximum(med, .01)) ** q.get("pari", .5) * q["chiaro"] / t; l = l * gu[..., None]; col = np.array(q.get("tinta", (1, 1, 1)), np.float32); l = l * col; g = (l @ np.array([.3, .6, .1], np.float32))[..., None]; l = g + (l - g) * q.get("satura", 1.)
    if fuori: c = (l * m[..., None]).sum((0, 1)) / m.sum(); l = np.where(m[..., None] > .5, l, c)
    l = np.clip(l, 0, 1); return (np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055) * 255).astype(np.uint8)
if __name__ == "__main__":
    if sys.argv[1:2] == ["griglia"]: [griglia(k) for k in (sys.argv[2:] or FRONTI)]; sys.exit()
    L = list(FRONTI); S = 1536; doppia = lambda a: np.concatenate([a[:, :S], a[:, S:]]); fai = lambda k: doppia(ripulisci(raddrizza(k, 2 * S, S // 2), FRONTI[k])) if FRONTI[k].get("doppio") else ripulisci(raddrizza(k, S, S), FRONTI[k])
    def livello(k):          # ogni fronte resta in cache finche' le sue misure non cambiano
        import hashlib; f = f"{CACHE}/fronte_{k}_{hashlib.md5((repr(sorted(FRONTI[k].items(), key=str)) + str(S)).encode()).hexdigest()[:10]}.png"
        if not os.path.exists(f): Image.fromarray(fai(k)).save(f, compress_level=1)
        return np.array(Image.open(f))
    T = [livello(k) for k in L]; n1 = 8; assert len(T) == 14          # i fogli devono riempirsi senza livelli vuoti: 8 + 6
    def foglio(t, s): Z = [cv2.resize(x, (s, s), interpolation=cv2.INTER_AREA) for x in t]; r = max([k for k in range(1, len(Z) + 1) if len(Z) % k == 0 and k * s <= 8192 and len(Z) // k * s <= 8192] or [min(8192 // s, len(Z))]); Z += [np.zeros_like(Z[0])] * (-len(Z) % r); return np.concatenate([np.concatenate(Z[i:i + r]) for i in range(0, len(Z), r)], 1)
    for f, a in (("monumenti", foglio(T, 512)), ("monumenti_a", foglio(T[:n1], S)), ("monumenti_b", foglio(T[n1:], S))): Image.fromarray(a).save(f"{PUB}/{f}.webp", quality=84, method=5); print(f, a.shape, round(os.path.getsize(f"{PUB}/{f}.webp") / 1e6, 2))
    PI = [dict(m=p[1], a=p[2], b=p[3], y0=p[4], y1=p[5], foto=p[0], **(p[6] if len(p) > 6 else {})) for p in PIANI]; json.dump(PI, open(f"{DATI}/monumenti_foto.json", "w"))
    P, Q = [], []
    for p in PI: a, b = np.array(p["a"]), np.array(p["b"]); l = np.hypot(*(b - a)); t = (b - a) / l; P.append(f"vec4({a[0]:.3f},{a[1]:.3f},{t[0]:.5f},{t[1]:.5f})"); Q.append(f"vec4({l:.3f},{p['y0']:.3f},{p['y1']:.3f},{L.index(p['foto']) + ((.25, .5)[p['parte']] if 'parte' in p else 0):.2f})")
    q = FRONTI[POLI_[0]]; R4_ = ",".join(f"vec4({x0 / q['W']:.5f},{1 - y0 / q['H']:.5f},{(x1 - x0) / q['W']:.5f},{-(y1 - y0) / q['H']:.5f})" for x0, y0, x1, y1 in POLI_[1])
    q = FRONTI[MURO_[0]]; x0, y0, x1, y1 = MURO_[1]; R5_ = f"{x0 / q['W']:.5f},{1 - y0 / q['H']:.5f},{(x1 - x0) / q['W']:.5f},{-(y1 - y0) / q['H']:.5f}"
    n = len(PI); open(f"{RAD}/src/shader/monfoto.ts", "w").write(f"// generato da scripts/18_monumenti_foto.py: piani su cui sono stese le foto dei monumenti (origine, direzione; larghezza, quota bassa, quota alta, livello)\nexport const MONFOTO = `\nconst vec4 pMon[{n}]=vec4[{n}]({','.join(P)});\nconst vec4 qMon[{n}]=vec4[{n}]({','.join(Q)});\nconst float LPOLI={L.index(POLI_[0])}.;\nconst float LMURO={L.index(MURO_[0])}.;\nconst vec4 rMuro=vec4({R5_});\nconst vec4 rPoli[4]=vec4[4]({R4_});\n`\n")
