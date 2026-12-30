"""Facciate vere di Firenze: quindici case di via dei Servi fotografate da Sailko (CC BY 3.0), raddrizzate e ripulite.
Ne escono strisce di livelli: colore (alfa = vetro) e rilievo (normale x, normale y, altezza dal muro), piu' le misure di piani e campate per lo shader."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "facciate"))
from comune import *
import cv2
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
from rilievi import R
import componi, botteghe, palazzi
# campate (bordi), centri delle finestre, piani (quote dei marcapiani)
G = {
 "34": ([-.29, 2.6, 5.6, 8.73], [1.1, 4.1, 7.05], [0, 5.12, 9.4, 13.04, 15.7]), "32": ([-.33, 2.6, 6.0, 9.12], [.85, 4.3, 7.7], [0, 5.5, 10.15, 14.0]),
 "36": ([-7.63, -4.95, -2.4, .07], [-6.2, -3.65, -1.15], [0, 4.86, 8.77, 11.9, 13.8]), "47": ([-9.0, -5.7, -2.45, .15], [-7.3, -4.05, -.85], [0, 3.4, 7.7, 11.5, 13.95]),
 "26": ([-8.3, -5.75, -2.85, .18], [-7.15, -4.35, -1.4], [0, 4.9, 10.0, 15.0]), "22": ([-.2, 2.5, 5.8, 9.53], [.95, 4.2, 7.5], [0, 6.03, 10.94, 15.0]),
 "37": ([-7.27, -4.6, -2.5, .2], [-5.7, -3.5, -1.4], [0, 3.87, 7.05, 10.2, 13.3, 15.55]), "18": ([-8.55, -6.2, -3.3, -.04], [-7.65, -4.8, -2.05], [0, 6.02, 10.5, 13.8, 15.6]),
 "14": ([-8.3, -6.05, -3.3, .12], [-7.4, -4.7, -1.85], [0, 5.2, 9.2, 12.6, 14.9]), "16": ([-.02, 2.05, 4.15, 6.25, 8.29], [1.0, 3.05, 5.2, 7.25], [0, 4.9, 8.95, 12.45, 14.55]),
 "33": ([-4.47, -1.95, .25], [-3.05, -.85], [0, 4.5, 8.0, 11.1, 12.95]), "28": ([-.15, 2.7, 5.9, 9.12], [1.1, 4.3, 7.6], [0, 6.5, 11.5, 15.9]),
 "27": ([-.02, 2.7, 5.06], [1.5, 3.8], [0, 4.12, 7.6, 10.92, 14.7, 16.9]), "45": ([-4.82, -2.0, .67], [-3.05, -.95], [0, 4.03, 7.95, 11.5, 14.0]),
 "42": ([-12.94, -10.4, -7.6, -5.0, -2.65, .19], [-11.8, -9.0, -6.3, -4.0, -1.5], [0, 4.25, 8.6, 12.6, 14.75]),
}
W, H = 1024, 1536
# insegne da togliere (frazioni di larghezza e altezza della facciata, dall'alto): ripetute per la citta' stonerebbero
# campate del piano terra che nella foto hanno una vetrina: diventano i negozi della citta'
NEGOZI = [("14", 0), ("14", 1), ("18", 1), ("27", 0), ("28", 0), ("28", 1), ("33", 0), ("34", 0), ("34", 1), ("36", 0), ("36", 1), ("37", 2), ("22", 1), ("22", 2), ("26", 1), ("42", 1), ("42", 2), ("45", 1), ("47", 0), ("47", 1)]
INSEGNE = {"45": [(.472, .792, .85, .840)], "14": [(.32, .832, .545, .865)], "18": [(.365, .797, .585, .842), (.04, .845, .245, .88)], "28": [(.035, .797, .27, .853), (.355, .783, .605, .835), (.74, .787, .91, .828)], "32": [(.37, .803, .58, .847)], "33": [(.07, .770, .55, .820)], "16": [(.525, .816, .96, .866)], "22": [(.37, .842, .545, .876), (.69, .842, .865, .876)], "26": [(.305, .778, .61, .826)]}
def rilievo(k, S=2):
    """altezza dal muro in metri e maschera dei vetri, dalle misure prese sulla foto"""
    q = R[k]; u0, u1 = q["u"]; h = q["h"]; w_, h_ = W // S * 2, H // S * 2; z = np.zeros((h_, w_), np.float32); g = np.zeros((h_, w_), np.float32); X = lambda u: (u - u0) / (u1 - u0) * w_; Y = lambda v: (1 - v / h) * h_; px = (u1 - u0) / w_, h / h_
    for f in q["forme"]:
        t, a, b, c, d, e = f; m = np.zeros_like(z, np.uint8)
        if t == "a": r = min((c - a) / 2, d - b); n = np.linspace(0, np.pi, 40); P = [(X(a), Y(b)), (X(c), Y(b))] + [(X((a + c) / 2 + np.cos(s) * (c - a) / 2), Y(d - r + np.sin(s) * r)) for s in n]
        else: P = [(X(a), Y(b)), (X(c), Y(b)), (X(c), Y(d)), (X(a), Y(d))]
        cv2.fillPoly(m, [np.round(P).astype(np.int32)], 1); m = m > 0
        if t == "p": z[m] = -.18; g[m] = .8; yy = (1 - (np.arange(h_) + .5) / h_) * h; s = m & ((yy > e)[:, None]); z[s] = np.broadcast_to((.03 + .20 * (d - yy) / max(d - e, .1))[:, None], z.shape)[s]; g[s] = 0
        else: z[m] = e; g[m] = 1. if e in (-.20, -.18) else (.6 if e == -.22 else 0.)
    return z, g, px
def fai(k):
    t = componi.Tela(k); componi.ritocca(t); im, col = componi.pareggia(t); im = im if k in ("33", "45") else componi.soglie(im); im = im[..., ::-1]
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).copy()
    for a, b, c, d in INSEGNE.get(k, []):
        x0, x1, y0, y1 = int(a * W), int(c * W), int(b * H), int(d * H); q = im[y0:y1, x0:x1].astype(np.float32); f = np.median(q, (0, 1)); f = np.minimum(f, 90 + f * .2); sfu = np.linspace(1.12, .9, y1 - y0)[:, None, None]; rum = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, q.shape[:2]).astype(np.float32), (0, 0), 1.6)[..., None] * 5
        im[y0:y1, x0:x1] = np.clip(f * sfu + rum, 0, 255)
    mg = ((im[..., 0] > 190) & (im[..., 2] > 140) & (im[..., 1] < 110)).astype(np.uint8)
    if mg.any(): im = cv2.inpaint(im, cv2.dilate(mg, np.ones((7, 7), np.uint8)), 5, cv2.INPAINT_TELEA)          # angoli fuori dalla foto
    z, g, px = rilievo(k); zc = cv2.resize(z, (W, H)); lum = componi.lin(im.astype(np.float32)).mean(-1); gg = cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA) * np.clip((.17 - cv2.GaussianBlur(lum, (0, 0), 1.2)) / .09, 0, 1)
    zf = cv2.GaussianBlur(z, (0, 0), .8); gy, gx = np.gradient(zf); fo = np.asarray(Image.fromarray(im).convert("L").resize((z.shape[1], z.shape[0]), Image.LANCZOS)).astype(np.float32) / 255; fo = cv2.GaussianBlur(fo, (0, 0), .7) - cv2.GaussianBlur(fo, (0, 0), 5); fy, fx = np.gradient(fo * .022)      # il disegno fine della foto increspa appena la superficie
    n = np.stack([-(gx * .7 + fx) / px[0], (gy * .7 + fy) / px[1], np.ones_like(z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); N = np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, z / .64 + .5])
    return k, np.dstack([im, np.clip(gg * 255, 0, 255).astype(np.uint8)]), (np.clip(N, 0, 1) * 255 + .5).astype(np.uint8), [float(c) for c in col]
def fai_botteghe():
    """le botteghe degli orafi di Ponte Vecchio, un livello ciascuna: 5,3 m d'altezza, larghezza vera; il rilievo viene dal chiaroscuro"""
    b = botteghe.pulisci(); out = {}
    for k, q in b.items():
        im = np.clip(q.im, 0, 255).astype(np.uint8)[..., ::-1]; im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC); g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255; g2 = cv2.resize(g, (W // 2, H // 2), interpolation=cv2.INTER_AREA); f = cv2.GaussianBlur(g2, (0, 0), 1.) - cv2.GaussianBlur(g2, (0, 0), 9); gy, gx = np.gradient(f * .05); px = (q.W / (W // 2), 5.3 / (H // 2))
        n = np.stack([-gx / px[0], gy / px[1], np.ones_like(f)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); N = np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.full_like(f, .5)])
        lum = cv2.GaussianBlur(componi.lin(im.astype(np.float32)).mean(-1), (0, 0), 6); v = (1 - (np.arange(H) + .5) / H) * 5.3; vet = np.clip((lum - .05) / .15, 0, 1) * np.clip((v - .55) / .25, 0, 1)[:, None] * np.clip((3.3 - v) / .3, 0, 1)[:, None]; out[k] = (np.dstack([im, (vet * 255).astype(np.uint8)]), (np.clip(N, 0, 1) * 255 + .5).astype(np.uint8), float(q.W))
    return out
if __name__ == "__main__":
    ks = sys.argv[1:] or list(G)
    with ProcessPoolExecutor(6) as ex: fb = ex.submit(fai_botteghe) if not sys.argv[1:] else None; Q = {k: (a, n, c) for k, a, n, c in ex.map(fai, ks)}; BO = fb.result() if fb and not fb.exception() else {}; VE = {k: (a, n, c) for k, a, n, c in ex.map(palazzi.fai, list(palazzi.V))}; fb and fb.exception() and print('botteghe non pronte:', repr(fb.exception()))
    giu = lambda a, w, h: cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA); L = list(Q)
    big = np.concatenate([np.concatenate([giu(Q[k][0][..., :3], 384, 576), giu(Q[k][0][..., 3:].repeat(3, 2), 384, 576), giu(Q[k][1], 384, 576)]) for k in L], 1); Image.fromarray(big).save(f"{DATI}/facciate_prova.jpg", quality=88)
    if len(ks) < len(G) and not os.environ.get("PROVA"): sys.exit()
    def sal(f, a, q):          # i vetri che si accendono di notte stanno in un'immagine a parte (_t): molti telefoni anneriscono i colori sotto le zone trasparenti
        Image.fromarray(a[..., :3]).save(f"{PUB}/{f}.webp", quality=q, method=5)
        if a.shape[-1] == 4: k = 2 if a.shape[1] > 2600 else 1; Image.fromarray(cv2.resize(a[..., 3], (a.shape[1] // k, a.shape[0] // k), interpolation=cv2.INTER_AREA)).save(f"{PUB}/{f}_t.webp", quality=80, method=5)
    T = [Q[k] for k in L] + [BO[k] for k in BO] + [VE[k] for k in VE]; n1 = -(-len(T) // 15) * 5          # fogli da cinque righe: solo l'ultimo puo' avere caselle vuote
    # i livelli stanno in piu' colonne: molti telefoni non aprono immagini oltre 8192 punti di lato
    def foglio(f, w, h, da=0, a=None): Z = [giu(f(x), w, h) for x in T[da:a]]; r = min(8192 // h, len(Z)); Z += [np.zeros_like(Z[0])] * (-len(Z) % r); return np.concatenate([np.concatenate(Z[i:i + r]) for i in range(0, len(Z), r)], 1)
    sal("facciate", foglio(lambda x: x[0], 512, 768), 82); sal("facciate_n", foglio(lambda x: x[1], 256, 384), 86)
    for i, c in enumerate("abc"): sal(f"facciate_{c}", foglio(lambda x: x[0], W, H, i * n1, (i + 1) * n1), 80)
    sal("facciate_n_g", foglio(lambda x: x[1], 512, 768), 86)
    json.dump([[k, round(BO[k][2], 3)] for k in BO], open(f"{CACHE}/botteghe.json", "w")); f1 = lambda v: f"{v:.3f}"; U, C, V = [], [], []
    for k in L: u, c, v = G[k]; u0 = R[k]["u"][0]; U += [f1(x - u0) for x in (u + [u[-1]] * 6)[:6]]; C += [f1(x - u0) for x in (c + [c[-1]] * 5)[:5]]; V += [f1(x) for x in (v + [v[-1]] * 6)[:6]]
    for k in VE: q = palazzi.V[k]; u, v = q["campate"], q["piani"]; G[k] = (u, [(a + b) / 2 for a, b in zip(u, u[1:])], v); R[k] = dict(u=(u[0], u[-1]), h=v[-1]); u0 = u[0]; U += [f1(x - u0) for x in (u + [u[-1]] * 6)[:6]]; C += [f1(x - u0) for x in (G[k][1] + [G[k][1][-1]] * 5)[:5]]; V += [f1(x) for x in (v + [v[-1]] * 6)[:6]]
    json.dump({k: dict(i=i, nb=len(palazzi.V[k]["campate"]) - 1, passo=(palazzi.V[k]["campate"][-1] - palazzi.V[k]["campate"][0]) / (len(palazzi.V[k]["campate"]) - 1), nf=len(palazzi.V[k]["piani"]) - 1, h=palazzi.V[k]["piani"][-1]) for i, k in enumerate(VE)}, open(f"{CACHE}/palazzi.json", "w"))
    NG = [(L.index(k), b) for k, b in NEGOZI if k in L]; n = len(L); NT = len(T); n2 = n + len(VE); LV = L + list(VE); Q.update(VE); open(f"{RAD}/src/shader/facciate.ts", "w").write(f"""// generato da scripts/17_facciate.py: misure in metri delle facciate fotografate ({', '.join(L)} di via dei Servi)
export const FACCIATE = `
const int NFAC={n};const int NBOT={len(BO)};const int NNEG={len(NG)};const ivec2 lNeg[{len(NG)}]=ivec2[{len(NG)}]({','.join(f'ivec2({a},{b})' for a, b in NG)});      // poi {len(BO)} botteghe orafe e {len(VE)} palazzi noti con la loro facciata: {', '.join(VE)}
const vec2 dFac[{n2}]=vec2[{n2}]({','.join(f"vec2({R[k]['u'][1] - R[k]['u'][0]:.3f},{R[k]['h']:.3f})" for k in LV)});
const ivec2 nFac[{n2}]=ivec2[{n2}]({','.join(f"ivec2({len(G[k][1])},{len(G[k][2]) - 1})" for k in LV)});
const vec3 mFac[{n2}]=vec3[{n2}]({','.join("vec3(" + ",".join(f1(x) for x in Q[k][2]) + ")" for k in LV)});
const float uFac[{n2 * 6}]=float[{n2 * 6}]({','.join(U)});
const float cFac[{n2 * 5}]=float[{n2 * 5}]({','.join(C)});
const float vFac[{n2 * 6}]=float[{n2 * 6}]({','.join(V)});
`
""")
    print({f: round(os.path.getsize(f"{PUB}/{f}.webp") / 1e6, 2) for f in ("facciate", "facciate_n", "facciate_a", "facciate_b", "facciate_c", "facciate_n_g")})
