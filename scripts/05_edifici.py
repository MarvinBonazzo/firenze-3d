"""Mesh degli edifici: facciate per casa, gronde, falde vere, sottopassi. Un file per tassello in public/d/."""
from comune import *
import sys, pickle, time, math, zlib
import mapbox_earcut as earcut
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import STRtree
from collections import defaultdict
from pacco import scrivi

# ---- tipi di superficie (devono coincidere con src/shader/citta.ts)
POP, PAL, BUG, OTT, MOD, CIECO, CHIESA = 0, 1, 2, 3, 4, 5, 6
TETTO, PIANO, CORTE, GRONDA, RAME, VOLTA = 16, 17, 18, 19, 20, 22
# edifici sostituiti da modelli fatti a mano
A_MANO = {43768260, 166821303, 251650632, 43284457, 442508011, 72915036, 787789877, 21744598, 21744599, 21744600, 21744601, 27590454}          # l'ultimo e' la Loggia del Mercato Nuovo
SOLO_TETTO = set()   # non piu' usato: vedi TAGLI e SALTA
_VUOTO = {1461712, 477279033}        # le facciate le fa il modello a mano, i tetti restano quelli del LiDAR
BUGNATI = {1637338, 1461712, 2951949, 1379977, 4084508, 4084512, 307153259, 4103996, 306798517, 7021619}
PALAZZI = {477279033, 7085758, 1583912, 6748304, 307174626, 4098975}

# palazzi che hanno la loro facciata fotografata (scripts/facciate/palazzi.py): edificio -> facciata
VERE = {7008948: "gilli", 112725476: "savoy", 454232387: "rinascente", 462375322: "giubbe_grigio", 6829160: "giubbe_giallo", 6829159: "giubbe_giallo"}
FV = json.load(open(f"{CACHE}/palazzi.json")) if os.path.exists(f"{CACHE}/palazzi.json") else {}
def _tagli():
    """Zone dove tetti e muri generati lasciano il posto ai modelli a mano (torri, cupole, ponte)."""
    q = lambda x, n, ang, l, p: Polygon([(x + math.cos(math.radians(ang)) * a * l / 2 - math.sin(math.radians(ang)) * b * p / 2, n + math.sin(math.radians(ang)) * a * l / 2 + math.cos(math.radians(ang)) * b * p / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    c = lambda x, n, r: Point(x, n).buffer(r, 6)
    a, b = np.array([-194.4, -528.0]), np.array([-245.2, -632.0]); t = (b - a) / np.hypot(*(b - a)); m = np.array([t[1], -t[0]]); W = lambda s, d: tuple(a + t * s + m * d)
    R = lambda s, d: (-198.2 - .01064 * s - d, -245.9 + s)
    return [Polygon([(8.4, -400.3), (.5, -444.7), (28.1, -455.4), (36.8, -405.8)]).buffer(2.1, join_style=2), q(-566, 184, -1, 6.5, 6.5), q(599.9, -563.9, -28.5, 6.9, 6.9), q(-644.2, -638.2, 26, 5.9, 5.9), q(-196, 214.2, 12, 4.5, 4.5),
            q(793.6, -1500, 39, 7.9, 7.9), q(160, -284.7, -17, 5.9, 5.9), c(123.1, -281, 3.1), c(-221.2, 202.2, 18.2), c(-191.4, 218.3, 7.9), c(-194.6, 174.8, 6.5), c(-599.1, -637.1, 9.1), c(832, -26.7, 9.6), c(564.9, -561, 6.0),
            Polygon([R(0, -3), R(45.1, -3), R(45.1, -4), R(70.1, -4), R(70.1, -3), R(112.8, -3), R(112.8, .9), R(70.1, .9), R(70.1, 3.4), R(45.1, 3.4), R(45.1, .9), R(0, .9)]),          # fronte dell'arcone di Piazza della Repubblica
            Polygon([W(1.2, 19), W(100, 19), W(100, 0), W(107.5, 0), W(107.5, -15.5), W(100, -15.5), W(100, -19), W(2, -19)])]
TAGLI = _tagli()
# lati di edifici le cui facciate sono modellate a mano
SALTA = [LineString(l) for l in ([(520.4, -468.1), (500.9, -505.0)], [(-560.0, 104.0), (-526.0, 103.7)], [(-641.0, -691.6), (-612.9, -705.9)], [(757.5, -1476.8), (743.9, -1493.4)], [(-394.2, -840.4), (-467.9, -889.0), (-539.1, -935.0)],
         [(-52.2, -586.6), (-29.6, -513.4), (-11.2, -454.6)], [(2.0, -454.0), (-18.4, -522.3), (-38.8, -590.4)], [(-52.2, -586.6), (-38.8, -590.4)], [(-65.7, -586.5), (-68.1, -594.0)], [(-68.1, -594.0), (-48.8, -599.8), (-37.2, -603.2), (-17.2, -609.1)], [(-210.6, -193.4), (-210.7, -187.8), (-211.0, -183.0)], [(-209.4, -245.6), (-209.3, -241.2), (-209.1, -234.6)],
         [(400.9, 385.6), (370.4, 345.2), (362.4, 334.5), (356.5, 326.7)], [(318.7, 381.8), (355.0, 422.4)], [(368.22, 421.93), (397.31, 396.97)], [(-531.7, -52.7), (-579.7, -13.9)], [(-561.4, 76.3), (-558.3, 87.6), (-558.0, 99.5)], [(-568.0, 43.7), (-561.4, 76.3)],
         [(156.2, -280.7), (155.9, -287.3), (150.5, -319.5)], [(150.5, -319.5), (169.6, -322.1), (218.3, -322.0)], [(218.3, -322.0), (219.2, -285.9)], [(219.2, -285.9), (177.4, -282.2), (163.9, -281.0), (156.2, -280.7)])]          # l'ultima riga e' il Bargello
# muri che cominciano sopra un loggiato fatto a mano: linea, altezza da terra
ALZATI = [(LineString([(-198.2, -246.0), (-197.4, -327.7)]), 9.6), (LineString([(-199.4, -133.1), (-199.5, -114.9)]), 8.0)]
PORTICO = Polygon([(2.0, -454.0), (-38.8, -590.4), (-52.2, -586.6), (-11.2, -454.6)]).buffer(6.5).union(Polygon([(-52.2, -586.6), (-38.8, -590.4), (-41.0, -602.0), (-55.0, -598.0)]).buffer(.6))
for _l in ([(400.9, 385.6), (370.4, 345.2), (356.5, 326.7)], [(307.5, 369.3), (355.0, 422.4)], [(368.22, 421.93), (397.31, 396.97)], [(-531.7, -52.7), (-579.7, -13.9)]): PORTICO = PORTICO.union(LineString(_l).buffer(8.5, cap_style=2))
_ST, _TT = STRtree(SALTA), STRtree([p.boundary for p in TAGLI])
def saltato(p, q):
    m = Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    for i in _ST.query(m, predicate="dwithin", distance=3.2 if m.x > 480 and m.y > -520 and m.x < 540 else 1.3):
        L = SALTA[i]
        if m.x > 480 and L.distance(m) < 3.2: return True
        if L.distance(Point(p[0] * .8 + q[0] * .2, p[1] * .8 + q[1] * .2)) < 1.4 and L.distance(Point(p[0] * .2 + q[0] * .8, p[1] * .2 + q[1] * .8)) < 1.4: return True
    return len(_TT.query(m, predicate="dwithin", distance=.12)) > 0
def ritaglia(F):
    U = [p for p in TAGLI]; o = []
    for e, h, pl, ar in F:
        if len(e) < 3: continue
        P = Polygon(e, h); tocca = [p for p in U if p.intersects(P)]
        if not tocca: o.append((e, h, pl, ar)); continue
        P = P if P.is_valid else P.buffer(0); D = P.difference(unary_union(tocca))
        for g in getattr(D, "geoms", [D]):
            if g.geom_type != "Polygon" or g.area < .15: continue
            o.append((np.round(np.array(g.exterior.coords)[:-1], 2), [np.round(np.array(q.coords)[:-1], 2) for q in g.interiors], pl, g.area))
    return o

class Mesh:
    def __init__(s, cx, cn, scala):
        s.cx, s.cn, s.k = cx, cn, scala; s.P, s.N, s.U, s.A, s.B, s.C, s.I, s.D = [], [], [], [], [], [], [], []; s.n = 0
    def agg(s, P, N, U, a, b, c, I, det=False):
        k = len(P); s.P.append(P); s.N.append(np.broadcast_to(N, (k, 3)) if np.ndim(N) == 1 else N); s.U.append(U)
        s.A.append(np.tile(np.array(a, np.uint8), (k, 1))); s.B.append(np.tile(np.array(b, np.uint8), (k, 1))); s.C.append(np.tile(np.array(c, np.uint8), (k, 1)))
        (s.D if det else s.I).append(np.asarray(I, np.int64) + s.n); s.n += k
    def array(s):
        P = np.concatenate(s.P); q = np.empty((len(P), 3), np.int16)
        q[:, 0] = np.clip(np.round((P[:, 0] - s.cx) / s.k), -32767, 32767); q[:, 1] = np.clip(np.round(P[:, 2] / s.k), -32767, 32767); q[:, 2] = np.clip(np.round(-(P[:, 1] - s.cn) / s.k), -32767, 32767)
        N = np.concatenate(s.N); n = np.round(np.c_[N[:, 0], N[:, 2], -N[:, 1]] * 127).astype(np.int8)
        U = np.clip(np.round(np.concatenate(s.U) * 100), -32767, 32767).astype(np.int16)
        I = np.concatenate(s.I); s.base = len(I); I = np.concatenate([I] + s.D)      # prima il corpo, poi i dettagli visibili solo da vicino
        return dict(p=q, n=n, u=U, a=np.concatenate(s.A), b=np.concatenate(s.B), c=np.concatenate(s.C), i=I.astype(np.uint32 if s.n > 65535 else np.uint16))

class Terreno:
    def __init__(s):
        c = cache("terreno"); s.h = c["dtm"]; m = cache("medio"); s.m = m["med"]; s.R = 8192; s.P = 16
    def _b(s, a, c, r):
        H, W = a.shape; c = np.clip(c, 0, W - 1.001); r = np.clip(r, 0, H - 1.001); i, j = np.floor(r).astype(int), np.floor(c).astype(int); fr, fc = r - i, c - j
        return (a[i, j] * (1 - fc) + a[i, j + 1] * fc) * (1 - fr) + (a[i + 1, j] * (1 - fc) + a[i + 1, j + 1] * fc) * fr
    def __call__(s, x, n):
        x, n = np.asarray(x, float), np.asarray(n, float)
        v = s._b(s.h, x - VX0 - .5, VN1 - n - .5); f = s._b(s.m, (x + s.R) / s.P - .5, (s.R - n) / s.P - .5)
        d = np.minimum(np.minimum(x - VX0, VX1 - x), np.minimum(n - VN0, VN1 - n)); t = np.clip(d / 48, 0, 1)
        return f * (1 - t) + v * t

def seme(i, k=0): return zlib.crc32(f"{i}/{k}".encode()) & 0xffffffff
def rnd(i, k=0): return seme(i, k) / 4294967296

COL_POP = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]      # indici nella tavolozza intonaci
def stile(i, t, area, h, centro):
    b = t["building"]; r = rnd(i, 1)
    if i in BUGNATI: return BUG
    if i in PALAZZI: return PAL
    if b in ("church", "cathedral", "chapel", "basilica", "monastery"): return CHIESA
    if b in ("industrial", "greenhouse", "shed", "garage", "garages", "service", "roof", "kiosk", "train_station", "transportation", "fort", "bridge"): return CIECO if h < 7 else MOD
    if t.get("start_date", "")[:2] == "19" and t.get("start_date", "9")[2:4] > "45": return MOD
    if h > 22 and area > 250 and not centro: return MOD
    if centro:
        if area > 700 and h > 12: return PAL if r < .7 else BUG
        if area > 300 and h > 13: return PAL if r < .5 else POP
        return POP if r < .86 else PAL
    if h > 19: return MOD if r < .5 else OTT
    return OTT if r < .62 else (MOD if r < .8 else POP)

def anelli(bordi):
    """Collega i bordi orientati (a->b) in anelli."""
    da = defaultdict(list)
    for k, (a, b) in enumerate(bordi): da[a].append(k)
    usati = [False] * len(bordi); R = []
    for k in range(len(bordi)):
        if usati[k]: continue
        r = [k]; usati[k] = True; a0, b = bordi[k]
        while b != a0:
            nx = [q for q in da[b] if not usati[q]]
            if not nx: break
            if len(nx) > 1:         # punto condiviso: prende la svolta piu' stretta
                pa = bordi[r[-1]][0]; ang = math.atan2(pa[1] - b[1], pa[0] - b[0])
                nx.sort(key=lambda q: (ang - math.atan2(bordi[q][1][1] - b[1], bordi[q][1][0] - b[0])) % (2 * math.pi))
            q = nx[0]; usati[q] = True; r.append(q); b = bordi[q][1]
        R.append(r)
    return R

def fori_del_lato(ptree, passaggi, linea, Lt):
    """tratti (s0, s1, altezza) dove una strada passa sotto questo lato; quelli vicini diventano uno solo, quelli lunghi un portico ad arcate"""
    V = []
    for q in ptree.query(linea, predicate="intersects"):
        c_, hp_, _ = passaggi[q]; it = linea.intersection(c_)
        for g in getattr(it, "geoms", [it]):
            if g.length < .7: continue
            pp = [linea.project(Point(k_)) for k_ in g.coords]; V.append([min(pp), max(pp), hp_])
    V.sort(); U = []
    for v in V:
        if U and v[0] - U[-1][1] < 1.3: U[-1][1] = max(U[-1][1], v[1]); U[-1][2] = max(U[-1][2], v[2])
        else: U.append(v)
    o = []
    for a, b, h in U:
        if b - a < 1.7: c = min(max((a + b) / 2, .85), max(Lt - .85, .85)); a, b = c - .85, c + .85
        a, b = max(a + .06, .30 if Lt > 2.6 else .12), min(b - .06, Lt - (.30 if Lt > 2.6 else .12))
        if b - a < .7: continue
        n = max(1, int(round((b - a) / 4.3))) if b - a > 6.2 else 1; w = (b - a + .7) / n - .7 if n > 1 else b - a
        for j in range(n): o.append((a + j * (w + .7), a + j * (w + .7) + w, h))
    return o
def fornice(m, pos, terra, g0, s0, s1, hp, c0, c1, yt, AA, BB, CC, sm):
    """una campata con l'arco: pos(s) -> punto e normale sul lato; y misurate da g0. Muro, ghiera di pietra e spessore dell'arco"""
    w = s1 - s0; r_ = w / 2; gm = terra((s0 + s1) / 2) - g0; cr = min(gm + hp - .05, yt - .30); al = min(r_, 1.35, max(cr - gm - 1.9, .25)); im = cr - al; N = 12 if w > 1.4 else 8
    th = np.linspace(math.pi, 0, N + 1); X = s0 + r_ + r_ * np.cos(th); Y = im + al * np.sin(th); X[0], X[-1] = s0, s1
    def quad(P, U, A, B, C, n, I=(0, 1, 2, 0, 2, 3)): m.agg(np.array(P), n, np.array(U), A, B, C, list(I))
    def pt(s, y, d=0.): q, n = pos(s); return [q[0] + n[0] * d, q[1] + n[1] * d, g0 + y]
    nn = lambda s: np.array([*pos(s)[1], 0.])
    base = lambda s: terra(s) - g0 - .7
    for a, b in ((c0, s0), (s1, c1)):
        if b - a > .02: quad([pt(a, base(a)), pt(b, base(b)), pt(b, yt), pt(a, yt)], [[a, base(a)], [b, base(b)], [b, yt], [a, yt]], AA, BB, CC, nn((a + b) / 2))
    PS, GH, CI = (CHIESA, sm, 0, 0), .34, (CIECO, 7, 0, 0); yi = max(cr + .12, gm + hp + .02)
    def dentro(a, b, ya, yb, yc): quad([pt(b, yb, -.45), pt(a, ya, -.45), pt(a, yc, -.45), pt(b, yc, -.45)], [[b, yb], [a, ya], [a, yc], [b, yc]], CI, (0, 0, 0, 40), (0, 0, 0, 4), -nn((a + b) / 2))
    for a, b in ((c0, s0), (s1, c1)):
        if b - a > .02: dentro(a, b, base(a), base(b), yi)
    for i in range(N):
        a, b, ya, yb = X[i], X[i + 1], Y[i], Y[i + 1]; n = nn((a + b) / 2)
        if b - a > .004: quad([pt(a, ya), pt(b, yb), pt(b, yt), pt(a, yt)], [[a, ya], [b, yb], [b, yt], [a, yt]], AA, BB, CC, n)
        if b - a > .004: dentro(a, b, ya, yb, yi)
        # ghiera: segue l'arco, sporge di 5 cm
        c = s0 + r_; e = lambda s, y, t: (c + (s - c) * (1 + GH / r_), im + (y - im) * (1 + GH / max(al, .3)) if y > im else y)
        (ax, ay), (bx, by) = e(a, ya, 0), e(b, yb, 0); ay, by = min(ay, yt - .02), min(by, yt - .02); u0, u1 = th[0] - th[i], th[0] - th[i + 1]; ax, bx = max(ax, 0.), min(bx, pos.L)
        quad([pt(a, ya, .05), pt(b, yb, .05), pt(bx, by, .05), pt(ax, ay, .05)], [[u0 * r_, 0], [u1 * r_, 0], [u1 * r_, GH], [u0 * r_, GH]], PS, (0, 1, 0, 0), (0, 0, 255, 0), n)
        # intradosso: lo spessore del muro
        k = np.array([-(math.cos(th[i]) + math.cos(th[i + 1])) / 2, -(math.sin(th[i]) + math.sin(th[i + 1])) / 2]); t = np.array([-n[1], n[0]]); ni = np.array([t[0] * k[0], t[1] * k[0], k[1]]); ni /= np.linalg.norm(ni) + 1e-9
        quad([pt(b, yb, .05), pt(a, ya, .05), pt(a, ya, -.45), pt(b, yb, -.45)], [[u1 * r_, 0], [u0 * r_, 0], [u0 * r_, .5], [u1 * r_, .5]], PS, (0, 1, 0, 0), (0, 0, 255, 0), ni)
    for a, d in ((s0, 1), (s1, -1)):
        n = nn(a); t = np.array([-n[1], n[0], 0.]) * d; b0 = base(a); a2 = min(max(a - d * GH, 0.), pos.L)
        P = [pt(a, b0, .05), pt(a, b0, -.45), pt(a, im, -.45), pt(a, im, .05)]; quad(P, [[0, b0], [.5, b0], [.5, im], [0, im]], PS, (0, 1, 0, 0), (0, 0, 255, 0), t, (0, 1, 2, 0, 2, 3) if d > 0 else (0, 2, 1, 0, 3, 2))
        x0, x1 = min(a, a2), max(a, a2); quad([pt(x0, b0, .05), pt(x1, b0, .05), pt(x1, im, .05), pt(x0, im, .05)], [[x0, b0], [x1, b0], [x1, im], [x0, im]], PS, (0, 1, 0, 0), (0, 0, 255, 0), n)

def costruisci(isolati, ter, mesh_di, vicino, passaggi=None, negozi=None, extra=None):
    ptree = STRtree([p[0] for p in passaggi]) if passaggi else None
    ntree = STRtree([Point(s[0], s[1]) for s in negozi]) if negozi else None
    presi = set(); nf_tot = 0
    for o in isolati:
        BOCCHE = []          # aperture di questo isolato: (a, b, normale)
        S = [s for s in o["sag"]]; tutti = {s[0] for s in S}
        if o["facce"] is None:       # niente LiDAR: volume semplice
            F = []
            for i, t, p in S:
                try: liv = float(t.get("building:levels", "").split(";")[0])
                except ValueError: liv = 0
                try: hh = float(t.get("height", "").replace("m", ""))
                except ValueError: hh = liv * 3.3 + 1 if liv else (3 if t["building"] in ("garage", "shed", "garages") else 7.5)
                g = float(ter(p.centroid.x, p.centroid.y)); F.append((np.round(np.array(p.exterior.coords)[:-1], 2), [np.round(np.array(q.coords)[:-1], 2) for q in p.interiors], (0, 0, g + hh), p.area))
        else: F = o["facce"]
        if vicino: F = ritaglia(F)
        if not F: continue
        stree = STRtree([s[2] for s in S]); sb = [s[2] for s in S]
        # a quale edificio appartiene ogni falda
        rp = [Polygon(e, h).representative_point() if len(e) > 2 else Point(e[0]) for e, h, _, _ in F]
        pad = [int(stree.nearest(r)) for r in rp]
        # quote condivise ai vertici
        vz = defaultdict(list)
        for f, (e, hh, (a, b, c), _) in enumerate(F):
            for L in [e] + hh:
                for x, n in L.tolist(): vz[(x, n)].append((a * x + b * n + c, f))
        soglia = .5 if vicino else 1.3; Z = {}
        for v, L in vz.items():
            L.sort(); g = [L[0]]
            for q in L[1:] + [(1e9, -1)]:
                if q[0] - g[-1][0] > soglia or q[1] < 0:
                    z = sum(k[0] for k in g) / len(g)
                    for k in g: Z[(v, k[1])] = z
                    g = [q]
                else: g.append(q)
        g_is = float(ter(rp[0].x, rp[0].y))
        # ---- falde
        spigoli = defaultdict(list)
        for f, (e, hh, (a, b, c), ar) in enumerate(F):
            s = S[pad[f]]; mano = vicino and s[0] in A_MANO
            anl = []
            for L, fuori in [(e, True)] + [(q, False) for q in hh]:
                L = [tuple(p) for p in L.tolist()]; L = [p for k, p in enumerate(L) if p != L[k - 1]]
                if len(L) < 3: continue
                A = sum(L[k - 1][0] * L[k][1] - L[k][0] * L[k - 1][1] for k in range(len(L)))
                if (A > 0) != fuori: L.reverse()
                anl.append(L)
                for k in range(len(L)): spigoli[(min(L[k - 1], L[k]), max(L[k - 1], L[k]))].append((f, L[k - 1], L[k]))
            if not anl or mano: continue
            V = np.array([p for L in anl for p in L]); I = earcut.triangulate_float64(V, np.cumsum([len(L) for L in anl]).astype(np.uint32))
            if len(I) == 0: continue
            z = np.array([Z[((p[0], p[1]), f)] for L in anl for p in L]); nr = np.array([-a, -b, 1.]); nr /= np.linalg.norm(nr)
            g = math.hypot(a, b); quota = float(z.mean()) - float(ter(rp[f].x, rp[f].y)); sm = seme(s[0]) & 255
            if g > .06: d = np.array([a, b]) / g; u = V @ np.array([-d[1], d[0]]); v = (V @ d) * math.sqrt(1 + g * g)
            else: u, v = V[:, 0], V[:, 1]
            ub = np.floor(u.min() / 8) * 8; vb = np.floor(v.min() / 8) * 8
            mod = s[1]["building"] in ("industrial", "train_station") or (not vicino and ar > 1500)
            k = CORTE if quota < 2.4 else (PIANO if g < .07 or mod else TETTO)
            if s[0] == 102979678: k = RAME
            m = mesh_di(rp[f].x, rp[f].y)
            m.agg(np.c_[V, z], nr, np.c_[u - ub, v - vb], (k, sm, 0, 0), (0, 0, 0, seme(s[0], 3) & 255), (0, 0, 0, min(255, max(0, int(quota * 4)))), I); nf_tot += 1
        # ---- muri fra falde e bordi esterni
        bordi, info = [], []
        for (p, q), L in spigoli.items():
            if len(L) == 2:
                (f1, a1, b1), (f2, _, _) = L
                if vicino and S[pad[f1]][0] in A_MANO and S[pad[f2]][0] in A_MANO: continue
                za1, zb1, za2, zb2 = Z[(a1, f1)], Z[(b1, f1)], Z[(a1, f2)], Z[(b1, f2)]
                if max(abs(za1 - za2), abs(zb1 - zb2)) < (.06 if vicino else .5): continue
                if za1 + zb1 < za2 + zb2: a, b, za, zb, wa, wb, fa = b1, a1, zb2, za2, zb1, za1, f2
                else: a, b, za, zb, wa, wb, fa = a1, b1, za1, zb1, za2, zb2, f1
                l = math.hypot(b[0] - a[0], b[1] - a[1])
                if l < .02: continue
                n = np.array([(b[1] - a[1]) / l, -(b[0] - a[0]) / l, 0]); s = S[pad[fa]]
                if vicino and s[0] in A_MANO: continue
                lo = min(wa, wb); P = np.array([[*a, min(wa, za) - .05], [*b, min(wb, zb) - .05], [*b, zb], [*a, za]])
                dz = (za + zb - wa - wb) / 2; nb = max(1, int(l / 3)) if dz > 2.6 and l > 2.2 else 0
                m = mesh_di((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                U = np.array([[0, P[0, 2] - lo], [l, P[1, 2] - lo], [l, zb - lo], [0, za - lo]])
                m.agg(P, n, U, (CIECO, seme(s[0]) & 255, int(min(l / max(nb, 1), 12.7) * 20), 128), (nb, int(dz / 3.0) if nb else 0, 0, seme(s[0], 2) & 255), (0, 0, 0, 2), [0, 1, 2, 0, 2, 3])
            elif len(L) == 1:
                f, a, b = L[0]; bordi.append((a, b)); info.append((f, Z[(a, f)], Z[(b, f)]))
        # ---- facciate: raggruppa i bordi per lato dell'edificio
        for an in anelli(bordi):
            pts = [bordi[k][0] for k in an]; N = len(an)
            nor = []
            for k in an:
                a, b = bordi[k]; l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; nor.append(((b[1] - a[1]) / l, -(b[0] - a[0]) / l, l))
            area = sum(bordi[k][0][0] * bordi[k][1][1] - bordi[k][1][0] * bordi[k][0][1] for k in an) / 2; corte = area < 0
            grande = abs(area) > 90
            # lati: bordi consecutivi quasi allineati dello stesso edificio
            prop = [int(stree.nearest(Point((bordi[k][0][0] + bordi[k][1][0]) / 2 - nor[j][0] * .12, (bordi[k][0][1] + bordi[k][1][1]) / 2 - nor[j][1] * .12))) for j, k in enumerate(an)]
            rotto = [prop[j] != prop[j - 1] or nor[j][0] * nor[j - 1][0] + nor[j][1] * nor[j - 1][1] < .985 for j in range(N)]
            st = next((j for j in range(N) if rotto[j]), 0); lati, cur = [], []
            for q in range(N):
                j = (st + q) % N
                if rotto[j] and cur: lati.append(cur); cur = []
                cur.append(j)
            lati.append(cur)
            mit = []
            for j in range(N):       # vettore di gronda a ogni vertice
                a, b = nor[j - 1], nor[j]; d = 1 + a[0] * b[0] + a[1] * b[1]
                mit.append(((a[0] + b[0]) / d, (a[1] + b[1]) / d) if d > .35 else ((a[0] + b[0]) / .7, (a[1] + b[1]) / .7))
            for lato in lati:
                s = S[prop[lato[0]]]; i, t, pol = s
                if vicino and (i in A_MANO): continue
                if t["building"] == "roof":          # pensiline: niente pareti, solo la fascia del tetto e i pilastri
                    s_ = 0.; prossimo = 0.
                    for j in lato:
                        a, b = bordi[an[j]]; f, za, zb = info[an[j]]; l = nor[j][2]
                        if l < .05: continue
                        n = np.array([nor[j][0], nor[j][1], 0]); m = mesh_di((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                        m.agg(np.array([[*a, za - .45], [*b, zb - .45], [*b, zb], [*a, za]]), n, np.array([[s_, 0], [s_ + l, 0], [s_ + l, .45], [s_, .45]]), (CIECO, seme(i) & 255, 0, 0), (0, 0, 0, 9), (0, 0, 0, 4), [0, 1, 2, 0, 2, 3])
                        while vicino and prossimo <= s_ + l:
                            t_ = (prossimo - s_) / l; c = np.array([a[0] + (b[0] - a[0]) * t_, a[1] + (b[1] - a[1]) * t_]) - n[:2] * .45; zc = za + (zb - za) * t_ - .2; gz = float(ter(*c)); prossimo += 6.
                            if zc - gz < 1.8: continue
                            for h in range(6):
                                a0_, a1_ = h * math.pi / 3, (h + 1) * math.pi / 3; pa = c + .13 * np.array([math.cos(a0_), math.sin(a0_)]); pb = c + .13 * np.array([math.cos(a1_), math.sin(a1_)]); am = (a0_ + a1_) / 2
                                m.agg(np.array([[*pa, gz - .3], [*pb, gz - .3], [*pb, zc], [*pa, zc]]), np.array([math.cos(am), math.sin(am), 0]), np.array([[h * .13, 0], [h * .13 + .13, 0], [h * .13 + .13, zc - gz], [h * .13, zc - gz]]), (CIECO, 3, 0, 0), (0, 0, 0, 9), (0, 0, 0, 4), [0, 1, 2, 0, 2, 3])
                        s_ += l
                    continue
                mano = vicino and i in SOLO_TETTO
                Lt = sum(nor[j][2] for j in lato); a0 = bordi[an[lato[0]]][0]; b0 = bordi[an[lato[-1]]][1]; nx, nn = nor[lato[len(lato) // 2]][:2]
                xs = np.array([a0[0], (a0[0] + b0[0]) / 2, b0[0]]) + nx * 1.2; ns = np.array([a0[1], (a0[1] + b0[1]) / 2, b0[1]]) + nn * 1.2
                gg = ter(xs, ns); g0 = float(np.median(gg)); zt = [info[an[j]][1] for j in lato] + [info[an[lato[-1]]][2]]
                top = min(max(np.percentile(zt, 30), g0 + .1), max(zt)); H = top - g0
                centro = pol.centroid.x > -1200 and pol.centroid.x < 760 and -1100 < pol.centroid.y < 760 and vicino
                k = stile(i, t, pol.area, H, centro)
                if H < 2.2: k = CIECO
                # piani e campate
                if k in (PAL, BUG): h0, hp = 5.2 + rnd(i, 4) * 1.2, 4.4 + rnd(i, 5) * .8
                elif k == MOD: h0, hp = 3.8, 3.15
                elif k == CHIESA: h0, hp = 4.5, 5.5
                else: h0, hp = 3.9 + rnd(i, 4) * .9, 3.35 + rnd(i, 5) * .45
                ut = H - .55
                if ut < h0 + 2.3: nf = 1; h0 = max(min(ut, h0), 1.8)
                else: q = max(1, round((ut - h0) / hp)); hp = (ut - h0) / q; nf = q + 1
                hp = min(max(hp, 2.2), 6.3); h0 = min(h0, 8.4)
                pas = {PAL: 3.7, BUG: 4.3, MOD: 3.1, CHIESA: 6.0, OTT: 3.1}.get(k, 2.75) * (.92 + rnd(i, 6) * .2)
                nb = int(round(Lt / pas)); nb = 0 if Lt < 1.5 else max(1, min(nb, 250)); bw = Lt / max(nb, 1)
                if corte and not grande and k not in (CIECO,): pass
                sm = seme(i) & 255; col = seme(i, 2) & 255; mask = 0; porta = 255; fl = (1 if corte else 0)
                vf = FV.get(VERE.get(i)) if vicino and not corte and H > 9 and Lt > 2.2 else None
                if vf: k = PAL; nb = max(1, int(round(Lt / vf["passo"]))); bw = Lt / nb; nf = 6; h0 = min(8.4, H * .19); hp = min((H - .12 - h0) / 5, 6.3); fl |= (vf["i"] + 1) << 1
                strada = not corte and k not in (CIECO, CHIESA) and nb and not vf
                linea = LineString([bordi[an[j]][0] for j in lato] + [b0]); alzato = vicino and any(max(L_.distance(Point(a0)), L_.distance(Point(b0))) < 1.5 for L_, _ in ALZATI)
                FO = fori_del_lato(ptree, passaggi, linea, Lt) if ptree is not None and not alzato and H > 3.0 and Lt > 1.2 else []
                vietate = {ba for ba in range(nb) for q0, q1, _ in FO if (ba + 1) * bw > q0 - .4 and ba * bw < q1 + .4}
                if strada:
                    porta = next((q for q in ((seme(i, 7) + d) % nb for d in range(nb)) if q not in vietate), 255)
                    if ntree is not None and Lt > 2.5:
                        ls = LineString([a0, b0])
                        for q in ntree.query(ls, predicate="dwithin", distance=7.5):
                            if q in presi: continue
                            x, n, nome, tipo = negozi[q]; sx = (x - a0[0]) * (b0[0] - a0[0]) / Lt + (n - a0[1]) * (b0[1] - a0[1]) / Lt
                            if sx < -.5 or sx > Lt + .5: continue
                            nq = int(stree.nearest(Point(x, n)))
                            if S[nq][0] != i and sb[nq].distance(Point(x, n)) + .1 < pol.distance(Point(x, n)): continue
                            presi.add(q); ba = min(nb - 1, max(0, int(sx / bw)))
                            for _ in range(nb):
                                if not mask >> (ba % 16) & 1 and ba != porta and ba not in vietate: break
                                ba = (ba + 1) % nb
                            if ba in vietate: continue
                            mask |= 1 << (ba % 16)
                            if ba == porta: porta = 255
                            if i not in (1593627, 4101359, 483096018): extra["negozi"].append((round(a0[0] + (b0[0] - a0[0]) * (ba + .5) / nb, 2), round(a0[1] + (b0[1] - a0[1]) * (ba + .5) / nb, 2), round(g0, 2), round(nx, 3), round(nn, 3), round(bw, 2), round(h0, 2), nome, tipo, k))
                    if centro and k != MOD:           # botteghe senza nome lungo le strade del centro
                        for ba in range(min(nb, 16)):
                            if not mask >> ba & 1 and ba != porta and ba not in vietate and rnd(i, 100 + ba) < .16: mask |= 1 << ba; fl |= 0
                if extra is not None and k not in (CIECO, CHIESA) and nb and not mano:
                    extra["facciate"].append((a0[0], a0[1], b0[0], b0[1], g0, H, k, nb, nf, h0, hp, sm, col, mask, porta, fl))
                A_, B_, C_ = (k, sm, int(min(bw, 12.7) * 20), int(hp * 40)), (min(nb, 255), nf, int(h0 * 30), col), (mask & 255, mask >> 8, porta if porta < 255 else 255, fl)
                off = 0.; CAMP = []
                if FO and not mano:
                    cum = np.cumsum([0.] + [nor[j][2] for j in lato]); pal = [bordi[an[j]] for j in lato]
                    def pos(x_):
                        z_ = min(max(int(np.searchsorted(cum, x_, side="right")) - 1, 0), len(pal) - 1); (xa, ya), (xb, yb) = pal[z_]; f_ = (x_ - cum[z_]) / max(cum[z_ + 1] - cum[z_], 1e-6)
                        return (xa + (xb - xa) * f_, ya + (yb - ya) * f_), nor[lato[z_]][:2]
                    pos.L = Lt; terra = lambda x_: (lambda q_: float(ter(q_[0][0] + q_[1][0] * .8, q_[0][1] + q_[1][1] * .8)))(pos(x_))
                    ms = pos(Lt / 2)[0]; bugna = k in (POP, PAL, OTT, BUG) and not vf; hmin = max(terra((q0 + q1) / 2) - g0 + hp_ for q0, q1, hp_ in FO) + .45
                    yt = max(min(h0, H), hmin) if bugna else hmin; yt = min(yt, H - .02)
                    if vicino and saltato(a0, b0): FO = []
                    # campate intere da rifare in pietra, cosi' nessuna porta resta tagliata a meta'
                    G_ = []
                    for q0, q1, hp_ in FO:
                        c0, c1 = (max(0., min(bw * int((q0 - .4) / bw), q0 - .4)), min(Lt, max(bw * math.ceil((q1 + .4) / bw), q1 + .4))) if bugna and nb else (max(0., q0 - .5), min(Lt, q1 + .5))
                        if G_ and c0 < G_[-1][1] + .3: G_[-1][1] = max(c1, G_[-1][1]); G_[-1][2].append((q0, q1, hp_))
                        else: G_.append([c0, c1, [(q0, q1, hp_)]])
                    for c0, c1, L_ in G_:
                        if Lt - c1 < .6: c1 = Lt
                        if c0 < .6: c0 = 0.
                        tg = [c0] + [(L_[z_][1] + L_[z_ + 1][0]) / 2 for z_ in range(len(L_) - 1)] + [c1]; mm = mesh_di(*ms)
                        AA, BB, CC = ((BUG, sm, 0, int(hp * 40)), (0, 1, int(min(yt, 8.4) * 30), col), (0, 0, 255, fl & 1)) if bugna else ((k, sm, 0, int(hp * 40)), (0, 1, int(min(yt, 8.4) * 30), col), (0, 0, 255, fl))
                        for q0, q1, hp_ in L_: (pa, na), (pb, nb_) = pos(q0), pos(q1); BOCCHE.append((pa, pb, na, hp_))
                        for z_, (q0, q1, hp_) in enumerate(L_): fornice(mm, pos, terra, g0, q0, q1, hp_, tg[z_], tg[z_ + 1], yt, AA, BB, CC, sm)
                        CAMP.append((c0, c1, yt))
                        if bugna and yt < H - .5:          # fascia di pietra che chiude il bugnato
                            for za_, zb_ in zip(np.linspace(c0, c1, 4)[:-1], np.linspace(c0, c1, 4)[1:]):
                                (pa, na), (pb, nb_) = pos(za_), pos(zb_); f3 = lambda q_, n_, d_, y_: [q_[0] + n_[0] * d_, q_[1] + n_[1] * d_, g0 + y_]
                                mm.agg(np.array([f3(pa, na, .09, yt - .10), f3(pb, nb_, .09, yt - .10), f3(pb, nb_, .09, yt + .10), f3(pa, na, .09, yt + .10)]), np.array([*na, 0.]), np.array([[za_, 0], [zb_, 0], [zb_, .2], [za_, .2]]), (CHIESA, sm, 0, 0), (0, 1, 0, 0), (0, 0, 255, 0), [0, 1, 2, 0, 2, 3])
                                mm.agg(np.array([f3(pa, na, .09, yt + .10), f3(pb, nb_, .09, yt + .10), f3(pb, nb_, 0., yt + .12), f3(pa, na, 0., yt + .12)]), np.array([0, 0, 1.]), np.array([[za_, 0], [zb_, 0], [zb_, .1], [za_, .1]]), (CHIESA, sm, 0, 0), (0, 1, 0, 0), (0, 0, 255, 0), [0, 1, 2, 0, 2, 3])
                for j in lato:
                    a, b = bordi[an[j]]; f, za, zb = info[an[j]]; l = nor[j][2]
                    if l < .02: continue
                    n = np.array([nor[j][0], nor[j][1], 0]); ga, gb = ter(np.array([a[0], b[0]]) + n[0] * .8, np.array([a[1], b[1]]) + n[1] * .8)
                    pezzi = [(0., l, next((h_ for L_, h_ in ALZATI if vicino and max(L_.distance(Point(a)), L_.distance(Point(b))) < .6), None))]
                    if ptree is not None and not FO and not alzato:
                        ls = LineString([a, b])
                        for q in ptree.query(ls, predicate="intersects"):
                            it = ls.intersection(passaggi[q][0])
                            if it.length < .5: continue
                            pp = [ls.project(Point(k_)) for g_ in getattr(it, "geoms", [it]) for k_ in g_.coords]; q0, q1, np_ = min(pp), max(pp), []; e_ = lambda x_: (a[0] + (b[0] - a[0]) * x_ / l, a[1] + (b[1] - a[1]) * x_ / l); BOCCHE.append((e_(q0), e_(q1), tuple(n[:2]), passaggi[q][1]))
                            for (p0, p1, vv) in pezzi:
                                if vv is None and q0 < p1 and q1 > p0:
                                    if q0 > p0: np_.append((p0, q0, None))
                                    np_.append((max(p0, q0), min(p1, q1), passaggi[q][1]))
                                    if q1 < p1: np_.append((q1, p1, None))
                                else: np_.append((p0, p1, vv))
                            pezzi = np_
                    for c0, c1, yt in CAMP:          # sopra gli archi il muro riprende dalla quota della campata
                        q0, q1 = c0 - off, c1 - off; np_ = []
                        for (p0, p1, vv) in pezzi:
                            if vv is None and q0 < p1 and q1 > p0:
                                if q0 > p0: np_.append((p0, q0, None))
                                np_.append((max(p0, q0), min(p1, q1), ("z", g0 + yt)))
                                if q1 < p1: np_.append((q1, p1, None))
                            else: np_.append((p0, p1, vv))
                        pezzi = np_
                    if not mano and not (vicino and saltato(a, b)):
                        for p0, p1, ap in pezzi:
                            if p1 - p0 < .02: continue
                            t0, t1 = p0 / l, p1 / l; pa = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0); pb = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                            za_, zb_ = za + (zb - za) * t0, za + (zb - za) * t1; g_a, g_b = ga + (gb - ga) * t0, ga + (gb - ga) * t1
                            ba, bb = (g_a - .7, g_b - .7) if ap is None else ((ap[1], ap[1]) if isinstance(ap, tuple) else (g_a + ap, g_b + ap))
                            if za_ <= ba and zb_ <= bb: continue
                            P = np.array([[*pa, min(ba, za_)], [*pb, min(bb, zb_)], [*pb, zb_], [*pa, za_]]); U = np.array([[off + p0, P[0, 2] - g0], [off + p1, P[1, 2] - g0], [off + p1, zb_ - g0], [off + p0, za_ - g0]])
                            mesh_di((a[0] + b[0]) / 2, (a[1] + b[1]) / 2).agg(P, n, U, A_, B_, C_, [0, 1, 2, 0, 2, 3])
                    off += l
                    # ---- gronda
                    if vicino and H > 3 and l > .25 and (not corte or grande) and k != MOD and k != CHIESA and i not in A_MANO:
                        a_, b_, _ = F[f][2]; sp = {PAL: 1.05, BUG: 1.2, POP: .75, OTT: .7}.get(k, .4) * (.85 + rnd(i, 8) * .35)
                        if i == 477279033: sp = 1.2
                        if i in (1461712, 1461750) or len(_TT.query(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), predicate='dwithin', distance=.12)): sp = 0
                        if sp == 0: continue
                        sl = -(a_ * n[0] + b_ * n[1]); sl = min(max(sl, .05), .45); ma, mb = mit[j], mit[(j + 1) % N]
                        oa = (a[0] + ma[0] * sp, a[1] + ma[1] * sp, za - sl * sp + .05); ob = (b[0] + mb[0] * sp, b[1] + mb[1] * sp, zb - sl * sp + .05)
                        m = mesh_di((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); nt = np.array([n[0] * sl, n[1] * sl, 1]); nt /= np.linalg.norm(nt); ss = math.hypot(sp, sl * sp)
                        P = np.array([[*oa], [*ob], [*b, zb + .05], [*a, za + .05]]); o0 = off - l
                        m.agg(P, nt, np.array([[o0, 0], [off, 0], [off, ss], [o0, ss]]), (TETTO, sm, 0, 0), (0, 0, 0, seme(i, 3) & 255), (0, 0, 0, min(255, int(H * 4))), [0, 1, 2, 0, 2, 3])
                        sp2 = .16; Q = np.array([[*a, za - .34], [*b, zb - .34], [ob[0], ob[1], ob[2] - sp2], [oa[0], oa[1], oa[2] - sp2]]); nb_ = np.array([n[0] * .25, n[1] * .25, -.97])
                        m.agg(Q, nb_, np.array([[o0, 0], [off, 0], [off, sp], [o0, sp]]), (GRONDA, sm, int(min(sp, 3) * 50), k), (0, 0, 0, col), (0, 0, 0, 0), [0, 1, 2, 0, 2, 3], True)
                        R_ = np.array([[*oa[:2], oa[2] - sp2], [*ob[:2], ob[2] - sp2], [*ob], [*oa]])
                        m.agg(R_, n, np.array([[o0, 0], [off, 0], [off, sp2], [o0, sp2]]), (GRONDA, sm, 0, k), (0, 0, 0, col), (1, 0, 0, 0), [0, 1, 2, 0, 2, 3], True)
        # ---- interno dei sottopassi
        if ptree is not None:
            U_ = unary_union([p.buffer(.02) for p in sb])
            for q in ptree.query(U_, predicate="intersects"):
                c_, hp_, qg = passaggi[q]; mie = [B for B in BOCCHE if c_.buffer(.4).intersects(LineString([B[0], B[1]]))]
                # davanti a ogni bocca il corridoio e' largo almeno quanto l'arco
                bo = [Polygon([(B[0][0] + B[2][0] * .1, B[0][1] + B[2][1] * .1), (B[1][0] + B[2][0] * .1, B[1][1] + B[2][1] * .1), (B[1][0] - B[2][0] * 1.1, B[1][1] - B[2][1] * 1.1), (B[0][0] - B[2][0] * 1.1, B[0][1] - B[2][1] * 1.1)]) for B in mie]
                it = unary_union([c_] + [b_.buffer(0) for b_ in bo]).buffer(.3, join_style=2).buffer(-.3, join_style=2).intersection(U_).difference(PORTICO)      # sotto il portico degli Uffizi pareti e volte sono gia' modellate a mano
                bl = unary_union([LineString([B[0], B[1]]).buffer(.30, cap_style=2) for B in mie]) if mie else None
                orlo = U_.boundary.intersection(c_.buffer(-.15)).buffer(.35)
                for g in getattr(it, "geoms", [it]):
                    if g.geom_type != "Polygon" or g.area < 1.5: continue
                    g = g.simplify(.04).buffer(0)
                    if g.geom_type != "Polygon": continue
                    g = Polygon(g.exterior, [h for h in g.interiors if Polygon(h).area > .4]); g = g.segmentize(4.)
                    # il soffitto e' piano: segue il terreno medio li' intorno, non i gradini e gli scalini che il corridoio sfiora
                    x0_, y0_, x1_, y1_ = g.bounds; Q_ = np.stack(np.meshgrid(np.arange(x0_ + .5, x1_, 1.), np.arange(y0_ + .5, y1_, 1.)), -1).reshape(-1, 2); Q_ = Q_[shapely.contains_xy(g, Q_[:, 0], Q_[:, 1])] if len(Q_) else Q_; Q_ = Q_ if len(Q_) else np.array(g.representative_point().coords); QZ = ter(Q_[:, 0], Q_[:, 1])
                    def suolo_(p_): d_ = np.hypot(*(Q_ - p_).T); k_ = d_ < max(7., d_.min() + 3); w_ = np.exp(-(d_[k_] / 5) ** 2); o_ = np.argsort(QZ[k_]); c_w = np.cumsum(w_[o_]); return float(QZ[k_][o_][min(np.searchsorted(c_w, c_w[-1] * .5), len(o_) - 1)])
                    AN = [np.array(g.exterior.coords)[:-1]] + [np.array(h.coords)[:-1] for h in g.interiors]
                    AN = [R[::-1] if (Polygon(R).exterior.is_ccw != (k == 0)) else R for k, R in enumerate(AN)]          # il corridoio resta sempre a sinistra del bordo
                    V = np.vstack(AN); gz = np.array([suolo_(p_) for p_ in V]); m = mesh_di(g.centroid.x, g.centroid.y); I = earcut.triangulate_float64(V, np.cumsum([len(R) for R in AN]).astype(np.uint32))
                    m.agg(np.c_[V, gz + hp_], np.array([0, 0, -1.]), V - np.floor(V.min(0)), (VOLTA, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), np.asarray(I).reshape(-1, 3)[:, ::-1].ravel())
                    for R in AN:
                        for k in range(len(R)):
                            a, b = R[k], R[(k + 1) % len(R)]; l = np.hypot(*(b - a))
                            if l < .05: continue
                            n = np.array([-(b[1] - a[1]) / l, (b[0] - a[0]) / l, 0]); ls = LineString([a, b]); re_ = (ls.difference(bl) if bl is not None else ls).difference(orlo)          # sul filo della facciata la parete chiuderebbe l'uscita
                            for g_ in getattr(re_, "geoms", [re_]):
                                if g_.length < .05: continue
                                qa, qb = np.array(g_.coords[0]) + n[:2] * .03, np.array(g_.coords[-1]) + n[:2] * .03; ga, gb = suolo_(qa), suolo_(qb); fa, fb = min(ga, float(ter(*qa))), min(gb, float(ter(*qb))); l_ = g_.length
                                m.agg(np.array([[*qb, fb - .5], [*qa, fa - .5], [*qa, ga + hp_ + .02], [*qb, gb + hp_ + .02]]), n, np.array([[0, -.5], [l_, -.5], [l_, hp_], [0, hp_]]), (CIECO, 7, 0, 0), (0, 0, 0, 40), (0, 0, 0, 4), [0, 1, 2, 0, 2, 3])
    return nf_tot

def sottopassi():
    """Corridoi (poligono, altezza) dove una strada passa sotto un edificio."""
    P = []
    for w in osm("strade_vicine"):
        t = w["tags"]
        if w["id"] == 772990980: continue          # i portici di Piazza della Repubblica sono modellati a mano
        if t.get("tunnel") == "building_passage" or (t.get("tunnel") == "yes" and t["highway"] == "pedestrian" and "name" in t) or t.get("covered") in ("yes", "arcade", "colonnade") and t.get("tunnel") != "yes" and t.get("layer", "0") >= "0":
            if t.get("indoor") == "yes": continue
            x, n = da_lonlat([p["lon"] for p in w["geometry"]], [p["lat"] for p in w["geometry"]]); l = LineString(np.c_[x, n])
            if l.length < .5: continue
            largo = 1.9 if t["highway"] in ("residential", "service", "unclassified", "pedestrian", "tertiary", "living_street") else 1.25
            c = np.array(l.coords); e0, e1 = c[0] - c[1], c[-1] - c[-2]; c = np.vstack([c[0] + e0 / (np.hypot(*e0) + 1e-9) * .7, c, c[-1] + e1 / (np.hypot(*e1) + 1e-9) * .7])
            P.append((LineString(c).buffer(largo, cap_style=2, join_style=2), 3.9 if largo > 1.5 else 3.1, w["id"]))
    # corridoi affiancati (carreggiata e marciapiedi disegnati a parte) sono un passaggio solo
    U = unary_union([p[0].buffer(.65, join_style=2) for p in P]).buffer(-.65, join_style=2); T = STRtree([p[0] for p in P]); o = []
    for g in getattr(U, "geoms", [U]):
        k = [int(q) for q in T.query(g, predicate="intersects")]
        if k and g.area > 1: o.append((g, max(P[q][1] for q in k), P[k[0]][2]))
    return o

def leggi_negozi():
    L = []
    for n in osm("nodi_vicini"):
        t = n["tags"]; k = t.get("shop") or (t.get("amenity") if t.get("amenity") in ("restaurant", "cafe", "bar", "fast_food", "ice_cream", "pub", "pharmacy", "bank") else None)
        if not k or k in ("vacant", "no") or "name" not in t: continue
        x, y = da_lonlat(n["lon"], n["lat"])
        if VX0 < x < VX1 and VN0 < y < VN1: L.append((float(x), float(y), t["name"], k))
    return L

if __name__ == "__main__":
    t0 = time.time(); ter = Terreno(); quale = sys.argv[1] if len(sys.argv) > 1 else "vicini"
    M = {}
    if quale == "vicini":
        I = pickle.load(open(f"{CACHE}/isolati.pkl", "rb"))
        def mesh_di(x, n):
            k = (min(max(int((x - VX0) // TAS), 0), 12), min(max(int((n - VN0) // TAS), 0), 11))
            if k not in M: M[k] = Mesh(VX0 + (k[0] + .5) * TAS, VN0 + (k[1] + .5) * TAS, .01)
            return M[k]
        extra = dict(negozi=[], facciate=[]); costruisci(I, ter, mesh_di, True, sottopassi(), leggi_negozi(), extra); nome = "v"
        salva_cache("facciate", f=np.array(extra["facciate"], np.float64)); json.dump(extra["negozi"], open(f"{CACHE}/negozi.json", "w"), ensure_ascii=False)
        print(len(extra["negozi"]), "negozi sulle facciate,", len(extra["facciate"]), "facciate")
    else:
        I = pickle.load(open(f"{CACHE}/isolati_lontani.pkl", "rb"))
        def mesh_di(x, n):
            k = (int(x // 1024), int(n // 1024))
            if k not in M: M[k] = Mesh((k[0] + .5) * 1024, (k[1] + .5) * 1024, .025)
            return M[k]
        costruisci(I, ter, mesh_di, False); nome = "l"
    tot = tv = tt = 0; idx = []
    for k, m in sorted(M.items()):
        a = m.array(); y = a["p"][:, 1] * m.k
        # riordina gli indici cosi' come sono: i quad sono gia' vicini in memoria
        b = scrivi(f"{PUB}/{nome}_{k[0]}_{k[1]}.fz", {x: (a[x], "ds" if x in "pui" else "d") for x in a}, {"c": [m.cx, m.cn], "k": m.k, "b": m.base})
        idx.append([k[0], k[1], m.cx, m.cn, round(float(y.min()), 1), round(float(y.max()), 1), b]); tot += b; tv += m.n; tt += len(a["i"]) // 3
    json.dump(idx, open(f"{CACHE}/indice_{nome}.json", "w"))
    print(quale, len(M), "tasselli", tv, "vertici", tt, "triangoli", round(tot / 1e6, 2), "MB", round(time.time() - t0, 1), "s")
