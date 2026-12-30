"""Attrezzi per modellare i monumenti via codice: muri con aperture, cornici, cupole, torri, statue.
Coordinate: x est, n nord, z quota. Un muro va da a verso b e guarda alla sua destra (contorni in senso antiorario = fuori)."""
import os
import math, numpy as np, importlib
import mapbox_earcut as earcut
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
T5 = importlib.import_module("05_edifici")
MARMO, POLI, PIETRA, CONCI, SERENA, MATTONE, ORO, PIOMBO, VETRATA, BUIO, INTON, LEGNO, LASTRE, STATUA, ACCESA, OROLOGIO, COPPI, PRATO, BOTTEGA = 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 59
R_ = np.radians

def arco(w, h, n=10):              # apertura ad arco tondo (ribassato se non c'e' altezza): base al centro (0,0)
    r = w / 2; ry = min(r, h * .98); t = np.linspace(0, math.pi, n + 1); return [(-r, 0), (r, 0)] + [(r * math.cos(k), h - ry + ry * math.sin(k)) for k in t[1:-1]] + ([(-r, h - ry)] if h - ry > .02 else []) if h - ry <= .02 else [(-r, 0), (r, 0), (r, h - ry)] + [(r * math.cos(k), h - ry + ry * math.sin(k)) for k in t[1:-1]] + [(-r, h - ry)]
def ogiva(w, h, n=6):              # arco acuto
    H = min(w * .866, h * .98); y = h - H; t = np.linspace(0, math.pi / 3, n + 1)[1:]
    a = [(-w / 2 + w * math.cos(k), y + H * math.sin(k) / .8660254) for k in t]; b = [(-x, z) for x, z in reversed(a[:-1])]; e = [(w / 2, y)] if y > .02 else []; return [(-w / 2, 0), (w / 2, 0)] + e + a + b + [(-x, z) for x, z in e]
def rett(w, h): return [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
def tondo(w, h=0, n=20): return [(w / 2 * math.cos(k), w / 2 + w / 2 * math.sin(k)) for k in np.linspace(0, 2 * math.pi, n, endpoint=False)]
FORME = dict(arco=arco, ogiva=ogiva, rett=rett, tondo=tondo)

CHIESE = {'duomo', 'cupola', 'campanile', 'battistero', 'scroce', 'santacroce', 'smn', 'santamarianovella', 'sanminiato', 'orsanmichele', 'santospirito', 'sanlorenzo', 'badia', 'sinagoga', 'pazzi', 'annunziata', 'sanmarco', 'ognissanti', 'carmine'}      # vetrate colorate solo nelle chiese
_SC = {}
class Mo(T5.Mesh):
    def __init__(s, nome, cx, cn, base, luce=(0, 20)):
        super().__init__(cx, cn, .01); s.nome, s.base, s.luce, s.pan, s.bug, s.w = nome, base, luce, (3., 5.), 0, 0; s.det = False; s.ext = None
    def abc(s, m, w=None):
        b3 = s.w if w is None else w
        if m == BOTTEGA and s.ext is not None: return (m, sum(map(ord, s.nome)) & 255, 0, 0), s.ext, (int(s.luce[0]), int(min(s.luce[1] * 2, 255)), s.bug, 0)
        return (m, sum(map(ord, s.nome)) & 255, int(min(s.pan[0] * 20, 255)), int(min(s.pan[1] * 20, 255))), (0, 0, 0, b3), (int(s.luce[0]), int(min(s.luce[1] * 2, 255)), s.bug, 0)
    def tri(s, P, U, m, I, N=None, w=None, det=None, extra=None):
        P = np.asarray(P, float); U = np.asarray(U, float)
        if N is None:
            I_ = np.asarray(I).reshape(-1, 3); q = np.cross(P[I_[:, 1]] - P[I_[:, 0]], P[I_[:, 2]] - P[I_[:, 0]]).sum(0); l = np.linalg.norm(q)
            if l < 1e-9: return
            N = q / l
        a, b, c = s.abc(m, w); b = b if extra is None else (*extra, b[3]); s.agg(P, N, U, a, b, c, I, s.det if det is None else det)
    def quad(s, a, b, c, d, m, U=None, N=None, w=None, det=None):
        a, b, c, d = [np.asarray(q, float) for q in (a, b, c, d)]
        if U is None: l = np.linalg.norm(b - a); h = np.linalg.norm(d - a); U = [[0, a[2] - s.base], [l, b[2] - s.base], [l, a[2] - s.base + h], [0, a[2] - s.base + h]]
        s.tri([a, b, c, d], U, m, [0, 1, 2, 0, 2, 3], N, w, det)
    # muro verticale con aperture. fori: (forma, s centro, z base, larghezza, altezza, fondo|None, profondita', materiale spalletta|None)
    def muro(s, a, b, z0, z1, m, fori=(), top=None, u0=0., w=None, det=None, spall=None):
        a, b = np.asarray(a, float), np.asarray(b, float); L = math.hypot(*(b - a))
        if L < .01: return
        t = (b - a) / L; n = np.array([t[1], -t[0]]); f3 = lambda S, Z, d=0: np.c_[a[0] + t[0] * S - n[0] * d, a[1] + t[1] * S - n[1] * d, Z]
        G = Polygon([(0, z0), (L, z0)] + ([(L, z1), (0, z1)] if top is None else list(top)))
        H = []
        for f in fori:
            forma, sc, zb, W, h, fondo, pr = f[:7]; q = np.array(FORME[forma](W, h)) + [sc, zb]; H.append((Polygon(q), fondo, pr, f[7] if len(f) > 7 else (spall or m)))
        G = G if G.is_valid else G.buffer(0)
        for h in H: G = G.difference(h[0])
        N3 = np.array([n[0], n[1], 0.])
        for g in getattr(G, "geoms", [G]):
            if g.geom_type != "Polygon" or g.area < 1e-4: continue
            g = orient(g); R = [np.array(g.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in g.interiors]; V = np.concatenate(R)
            I = earcut.triangulate_float64(V, np.cumsum([len(r) for r in R]).astype(np.uint32)); s.tri(f3(V[:, 0], V[:, 1]), np.c_[V[:, 0] + u0, V[:, 1] - s.base], m, I, N3, w, det)
        for q, fondo, pr, ms in H:
            q = orient(q); R = np.array(q.exterior.coords)[:-1]; k = len(R)
            for i in range(k):
                p0, p1 = R[i], R[(i + 1) % k]; l = math.hypot(*(p1 - p0))
                if l < 1e-4: continue
                e = f3(np.array([p0[0], p1[0]]), np.array([p0[1], p1[1]])); g = f3(np.array([p0[0], p1[0]]), np.array([p0[1], p1[1]]), pr)
                nn = np.array([-(p1[1] - p0[1]), p1[0] - p0[0]]) / l; N = np.array([t[0] * nn[0], t[1] * nn[0], nn[1]])
                s.tri([e[0], e[1], g[1], g[0]], [[0, 0], [l, 0], [l, pr], [0, pr]], ms, [0, 1, 2, 0, 2, 3], N, w, det)
            if fondo is not None:
                I = earcut.triangulate_float64(R, np.array([k], np.uint32)); P_ = f3(R[:, 0], R[:, 1], pr); lato = np.ptp(R, axis=0)
                if fondo == VETRATA:          # ogni finestra ha misure e seme propri: telaio e luce accesa cambiano una per una
                    aa, bb, cc = s.abc(fondo, w); sm = int((P_[0] @ [12.9898, 78.233, 37.719]) * 7) & 255; s.agg(P_, N3, R - R.min(0), aa, (int(min(lato[0] * 20, 255)), int(min(lato[1] * 20, 255)), int(s.nome in CHIESE), bb[3]), (*cc[:3], sm), I, s.det if det is None else det)
                else: s.tri(P_, R - R.min(0), fondo, I, N3, w, det)
    def muro2(s, a, b, z0, z1, m, fori, sp=.8, **k):         # muro passante: due facce e aperture libere
        L = math.hypot(b[0] - a[0], b[1] - a[1]); t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); n = (t[1], -t[0])
        s.muro(a, b, z0, z1, m, [(f[0], f[1], f[2], f[3], f[4], None, sp) + tuple(f[7:]) for f in fori], **k)
        a2, b2 = (a[0] - n[0] * sp, a[1] - n[1] * sp), (b[0] - n[0] * sp, b[1] - n[1] * sp); s.muro(b2, a2, z0, z1, m, [(f[0], L - f[1], f[2], f[3], f[4], None, .01) + tuple(f[7:]) for f in fori], **k)
    def piano(s, ring, z, m, giu=False, w=None, det=None, buchi=()):
        R = [np.asarray(ring, float)] + [np.asarray(b, float) for b in buchi]; V = np.concatenate(R); I = np.asarray(earcut.triangulate_float64(V, np.cumsum([len(r) for r in R]).astype(np.uint32))).reshape(-1, 3)
        z = np.broadcast_to(z, len(V)); P = np.c_[V, z]
        q = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])[:, 2].sum()
        if (q < 0) != giu: I = I[:, ::-1]
        s.tri(P, V - np.floor(V.min(0)), m, I.ravel(), None, w, det)
    def prisma(s, ring, z0, z1, m, tetto=None, sotto=None, w=None, det=None):
        R = np.asarray(ring, float); R = R if Polygon(R).exterior.is_ccw else R[::-1]; u = 0
        for i in range(len(R)):
            a, b = R[i], R[(i + 1) % len(R)]; s.muro(a, b, z0, z1, m, u0=u, w=w, det=det); u += math.hypot(*(b - a))
        if tetto is not None: s.piano(R, z1, tetto, w=w, det=det)
        if sotto is not None: s.piano(R, z0, sotto, True, w=w, det=det)
    def scatola(s, c, ang, l, p, z0, z1, m, tetto=None, sotto=None, w=None, det=None):
        s.prisma(rettangolo(c, ang, l, p), z0, z1, m, m if tetto is None else tetto, sotto, w, det)
    # sagoma estrusa lungo un contorno: prof = [(sporgenza, quota)] dal basso all'alto
    def profilo(s, ring, prof, m, chiuso=True, w=None, det=None, mats=None):
        R = np.asarray(ring, float); k = len(R); M = mitra(R, chiuso); u = 0
        for i in range(k if chiuso else k - 1):
            j = (i + 1) % k; l = math.hypot(*(R[j] - R[i])); v = 0
            if l < 1e-3: continue
            for q, ((o0, z0), (o1, z1)) in enumerate(zip(prof[:-1], prof[1:])):
                d = math.hypot(o1 - o0, z1 - z0)
                if d < 1e-4: continue
                a, b, c, e = [*(R[i] + M[i] * o0), z0], [*(R[j] + M[j] * o0), z0], [*(R[j] + M[j] * o1), z1], [*(R[i] + M[i] * o1), z1]
                s.quad(a, b, c, e, mats[q] if mats else m, [[u, v], [u + l, v], [u + l, v + d], [u, v + d]], w=w, det=det); v += d
            u += l
    def cornice(s, ring, z, h, sp, m, chiuso=True, w=None, det=None):
        s.profilo(ring, [(0, z), (sp * .45, z + h * .25), (sp * .55, z + h * .5), (sp, z + h * .75), (sp, z + h), (0, z + h + .04)], m, chiuso, w, det)
    def fascia(s, ring, z, h, sp, m, chiuso=True, w=None, det=None): s.profilo(ring, [(0, z), (sp, z), (sp, z + h), (0, z + h)], m, chiuso, w, det)
    # solido di rotazione; lati piatti se liscio=False
    def tornio(s, cx, cn, prof, n, m, ang0=0., liscio=True, da=0., a=360., w=None, det=None, mats=None, chiudi=False):
        A = np.radians(np.linspace(da, a, n + 1) + ang0); P = [np.array(p, float) for p in prof]
        for q, (p, r) in enumerate(zip(P[:-1], P[1:])):
            d = r - p; l = math.hypot(*d)
            if l < 1e-4: continue
            nr, nz = d[1] / l, -d[0] / l; mm = mats[q] if mats else m
            if mm is None: continue
            if liscio:
                C, S = np.cos(A), np.sin(A); rm = max(p[0], r[0]); U = A * rm
                V = np.concatenate([np.c_[cx + C * p[0], cn + S * p[0], np.full(n + 1, p[1])], np.c_[cx + C * r[0], cn + S * r[0], np.full(n + 1, r[1])]])
                N = np.tile(np.c_[C * nr, S * nr, np.full(n + 1, nz)], (2, 1)); Uv = np.concatenate([np.c_[U, np.full(n + 1, p[1] - s.base)], np.c_[U, np.full(n + 1, r[1] - s.base if abs(d[1]) > abs(d[0]) * .3 else p[1] - s.base + l)]])
                i = np.arange(n); I = np.c_[i, i + 1, i + n + 2, i, i + n + 2, i + n + 1].ravel(); s.tri(V, Uv, mm, I, N, w, det)
            else:
                for i in range(n):
                    c0, s0, c1, s1 = math.cos(A[i]), math.sin(A[i]), math.cos(A[i + 1]), math.sin(A[i + 1]); w0 = 2 * p[0] * math.sin((A[1] - A[0]) / 2); w1 = 2 * r[0] * math.sin((A[1] - A[0]) / 2)
                    pts = [[cx + c0 * p[0], cn + s0 * p[0], p[1]], [cx + c1 * p[0], cn + s1 * p[0], p[1]], [cx + c1 * r[0], cn + s1 * r[0], r[1]], [cx + c0 * r[0], cn + s0 * r[0], r[1]]]; v0 = p[1] - s.base
                    s.quad(*pts, mm, [[-w0 / 2, v0], [w0 / 2, v0], [w1 / 2, v0 + l], [-w1 / 2, v0 + l]], w=w, det=det)
    def sfera(s, x, n, z, r, m, k=8, w=None, det=None): t = np.linspace(-90, 90, k // 2 + 1); s.tornio(x, n, [(max(r * math.cos(R_(q)), 1e-3), z + r * math.sin(R_(q))) for q in t], k, m, w=w, det=det)
    def colonna(s, x, n, z0, z1, r, m, lati=10, cap=None, det=None):
        cap = cap or m; h = z1 - z0; e = min(r * 1.6, h * .12)
        s.tornio(x, n, [(r * 1.35, z0), (r * 1.35, z0 + r * .5), (r * 1.02, z0 + r * .9), (r * .9, z1 - e), (r * 1.02, z1 - e * .9), (r * 1.45, z1)], lati, m, mats=[cap, cap, m, cap, cap], det=det)
    def capanna(s, a, b, half, zg, zc, m, sp=0., timp=None, w=None, det=None):   # tetto a due falde lungo a-b
        a, b = np.asarray(a, float), np.asarray(b, float); L = math.hypot(*(b - a)); t = (b - a) / L; n = np.array([t[1], -t[0]]); k = (zc - zg) / half; h2 = half + sp; zz = zg - k * sp; sl = math.hypot(h2, h2 * k)
        s.quad([*(a + n * h2), zz], [*(b + n * h2), zz], [*b, zc], [*a, zc], m, [[0, 0], [L, 0], [L, sl], [0, sl]], w=w, det=det); s.quad([*(b - n * h2), zz], [*(a - n * h2), zz], [*a, zc], [*b, zc], m, [[0, 0], [L, 0], [L, sl], [0, sl]], w=w, det=det)
        if sp: s.quad([*(b + n * h2), zz - .02], [*(a + n * h2), zz - .02], [*(a + n * half), zz - .1], [*(b + n * half), zz - .1], LEGNO, det=True); s.quad([*(a - n * h2), zz - .02], [*(b - n * h2), zz - .02], [*(b - n * half), zz - .1], [*(a - n * half), zz - .1], LEGNO, det=True)
        if timp is not None:
            s.muro(b + n * half, b - n * half, zg - .01, zg, timp, top=[(2 * half, zg), (half, zc), (0, zg)], w=w, det=det); s.muro(a - n * half, a + n * half, zg - .01, zg, timp, top=[(2 * half, zg), (half, zc), (0, zg)], w=w, det=det)
    def merli(s, ring, z, h, lm, sp, vuoto, m, chiuso=True, coda=False, w=None, det=None):
        R = np.asarray(ring, float)
        for i in range(len(R) if chiuso else len(R) - 1):
            a, b = R[i], R[(i + 1) % len(R)]; L = math.hypot(*(b - a)); t = (b - a) / L; n = np.array([t[1], -t[0]]); k = max(1, int(round((L + vuoto) / (lm + vuoto)))); q = (L + vuoto) / k; l = q - vuoto
            for j in range(k):
                p0, p1 = a + t * (j * q), a + t * (j * q + l); o0, o1 = p0 - n * sp, p1 - n * sp
                if coda:
                    tp = [(l, z + h), (l / 2, z + h * .62), (0, z + h)]
                    s.muro(p0, p1, z, z + h, m, top=tp, w=w, det=det); s.muro(o1, o0, z, z + h, m, top=tp, w=w, det=det); s.muro(p1, o1, z, z + h, m, w=w, det=det); s.muro(o0, p0, z, z + h, m, w=w, det=det)
                    c0, c1 = (p0 + p1) / 2, (o0 + o1) / 2; s.quad([*p0, z + h], [*c0, z + h * .62], [*c1, z + h * .62], [*o0, z + h], m, w=w, det=det); s.quad([*c0, z + h * .62], [*p1, z + h], [*o1, z + h], [*c1, z + h * .62], m, w=w, det=det)
                else: s.prisma([p0, p1, o1, o0], z, z + h, m, m, w=w, det=det)
    def mensole(s, ring, z, h, sp, passo, m, chiuso=True, w=None, det=True, larg=.45):
        R = np.asarray(ring, float)
        for i in range(len(R) if chiuso else len(R) - 1):
            a, b = R[i], R[(i + 1) % len(R)]; L = math.hypot(*(b - a)); t = (b - a) / L; n = np.array([t[1], -t[0]]); k = max(1, int(round(L / passo)))
            for j in range(k):
                c = a + t * ((j + .5) * L / k); p, q = c - t * larg / 2, c + t * larg / 2
                s.quad([*p, z], [*q, z], [*(q + n * sp), z + h], [*(p + n * sp), z + h], m, w=w, det=det)
                for o, g in ((p, -t), (q, t)): s.tri([[*o, z], [*(o + n * sp), z + h], [*o, z + h]], [[0, 0], [sp, h], [0, h]], m, [0, 1, 2], np.array([g[0], g[1], 0.]), w, det)
    def statua(s, x, n, z, h, m=STATUA, ang=0., w=0, det=True):
        r = h * .115; s.tornio(x, n, [(r * 1.35, z), (r * 1.05, z + h * .25), (r * .95, z + h * .48), (r * 1.45, z + h * .74), (r * 1.2, z + h * .82), (r * .45, z + h * .845), (r * .45, z + h * .87)], 8, m, ang0=ang, w=w, det=det); s.sfera(x, n, z + h * .93, h * .07, m, 6, w=w, det=det)
        c, q = math.cos(R_(ang)), math.sin(R_(ang))
        for k in (-1, 1): s.scatola((x + c * r * 1.45 * k, n + q * r * 1.45 * k), ang, r * .55, r * .7, z + h * .45, z + h * .79, m, w=w, det=det)
    def pinnacolo(s, x, n, z, h, r, m, det=True): s.tornio(x, n, [(r, z), (r, z + h * .35), (r * 1.3, z + h * .38), (r * .9, z + h * .45), (.02, z + h)], 6, m, liscio=False, det=det)
    # statua da scansione o scultura (scripts/statue_pose.py): h = altezza totale, ang = dove guarda (0 est, 90 nord), w = 0 marmo, 1 bronzo, 2 pietra
    def scan(s, nome, x, n, z, h, ang=0., w=0, det=False, ripiego=None, sx=1.):
        f = f"{T5.CACHE}/statue/{nome}.npz"
        if not os.path.exists(f):
            if ripiego: return s.scan(ripiego, x, n, z, h, ang, w, det, None, sx)
            print("  manca la statua", nome); return
        if f not in _SC: q = np.load(f); _SC[f] = (q["V"].astype(float), q["N"].astype(float), q["a"].astype(float), q["F"])
        V, N, a, F = _SC[f]; k = h / np.ptp(V[:, 2]); c = (V.min(0) + V.max(0)) / 2; b = V[V[:, 2] < V[:, 2].min() + .1 * np.ptp(V[:, 2])]; c[:2] = (b.min(0) + b.max(0))[:2] / 2; t = R_(ang + 90); co, si = math.cos(t), math.sin(t); R = np.array([[co, -si, 0], [si, co, 0], [0, 0, 1.]]) @ np.diag([sx, 1, 1]); c[2] = V[:, 2].min(); P = (V - c) * k @ R.T + [x, n, z]; Nn = N @ R.T
        aa, bb, cc = s.abc(STATUA, w); s.agg(P, Nn, np.c_[a, np.full(len(a), h)], aa, (1, 0, 0, w), cc, (F if sx > 0 else F[:, ::-1]).ravel(), det)
    def croce(s, x, n, z, h, m=ORO, ang=0.): s.scatola((x, n), ang, h * .08, h * .08, z, z + h, m, det=False); s.scatola((x, n), ang, h * .55, h * .08, z + h * .62, z + h * .70, m, det=False)

def rettangolo(c, ang, l, p):
    t = np.array([math.cos(R_(ang)), math.sin(R_(ang))]); q = np.array([-t[1], t[0]]); c = np.asarray(c, float); return np.array([c - t * l / 2 - q * p / 2, c + t * l / 2 - q * p / 2, c + t * l / 2 + q * p / 2, c - t * l / 2 + q * p / 2])
def mitra(R, chiuso=True):
    k = len(R); N = []
    for i in range(k):
        d = R[(i + 1) % k] - R[i]; l = math.hypot(*d) or 1; N.append(np.array([d[1], -d[0]]) / l)
    if not chiuso: N[-1] = N[-2]
    M = []
    for i in range(k):
        a, b = (N[i - 1] if chiuso or i else N[0]), N[i]; d = 1 + a @ b; M.append((a + b) / max(d, .3))
    return np.array(M)
def offset(R, o): R = np.asarray(R, float); return R + mitra(R) * o
def poligono(cx, cn, ap, n, rot=0): r = ap / math.cos(math.pi / n); t = R_(np.arange(n) * 360 / n + rot); return np.c_[cx + r * np.cos(t), cn + r * np.sin(t)]
def lungo(a, b, *d): a, b = np.asarray(a, float), np.asarray(b, float); t = (b - a) / math.hypot(*(b - a)); r = [a + t * k for k in d]; return r if len(r) > 1 else r[0]
def lung(a, b): return math.hypot(b[0] - a[0], b[1] - a[1])
