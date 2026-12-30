"""Alberi, lampioni, arredi, binari del tram, percorso guidato, luci lontane."""
from comune import *
import sys, time, math, heapq, pickle, importlib, zlib
from scipy import ndimage as ndi
from shapely.geometry import LineString, Point, Polygon
from pacco import scrivi
S6 = None
T5 = importlib.import_module("05_edifici")
t0 = time.time(); rng = np.random.default_rng(1265)      # anno di nascita di Dante
def log(*a): print(round(time.time() - t0, 1), *a, flush=True)
ter = T5.Terreno(); Z = np.load(f"{CACHE}/suolo_tmp.npz"); col = np.load(f"{CACHE}/collisioni.npy"); edi = Z["edi"]; strada = Z["strada"]; gr = Z["gr"]; acqua = cache("terreno")["acqua"]
G = json.load(open(f"{CACHE}/grafo.json")); nodi = np.array(G["nodi"])
def cel(a, x, n, k=1):
    j, i = int((x - VX0) * k), int((VN1 - n) * k)
    return a[i, j] if 0 <= i < a.shape[0] and 0 <= j < a.shape[1] else 0
def shp(n, f):
    import shapefile
    r = shapefile.Reader(f"{DATI}/comune/{n}/{f}.shp", encoding="latin1"); utm = "UTM" in open(f"{DATI}/comune/{n}/{f}.prj").read()[:60]
    P, R = [], []
    for s in r.iterShapeRecords():
        if s.shape.points: P.append(s.shape.points[0]); R.append(s.record.as_dict())
    P = np.array(P); x, y = (P[:, 0] - E0, P[:, 1] - N0) if utm else da_gauss(P[:, 0], P[:, 1]); return np.c_[x, y], R
# ================= alberi
dsm = mosaico("dsm", VX0, VX1, VN0, VN1); dtm = mosaico("dtm", VX0, VX1, VN0, VN1); nd = np.where(Z["veg"], np.nan_to_num(dsm - dtm), 0); nd = np.minimum(nd, 34)
nds = ndi.gaussian_filter(nd, .8); mx = ndi.maximum_filter(nd, 5)
SP = [(1, ("cipress",)), (2, ("pino dom", "pino mar", "pino d'al")), (3, ("oliv",)), (4, ("cedro", "abete", "pino", "tasso", "sequoia", "tuia", "cryptomeria")), (5, ("lagerst", "ligustr", "alloro", "oleandro", "prunus", "mirabol", "ciliegio", "giuda", "melo", "pero", "nocciolo", "arancio", "melograno", "viburno", "corbezz")), (6, ("leccio", "sughera", "magnolia")), (7, ("platano",)), (8, ("palma", "phoenix", "trachy"))]
def specie(n):
    n = n.lower()
    for k, L in SP:
        if any(q in n for q in L): return k
    return 0
DK0 = cache("alti")["h"] > 0 if os.path.exists(f"{CACHE}/alti.npz") else np.zeros((VH, VW), bool)
A = []; occ = np.zeros((VH, VW), bool)
P, R = shp("alberi", "alberi_pubblici")
def segna(x, n, r):
    j, i, r = int(x - VX0), int(VN1 - n), int(r); occ[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1] = True
for (x, n), r in zip(P, R):
    if not (VX0 < x < VX1 and VN0 < n < VN1): continue
    if cel(edi, x, n, 2) or cel(acqua, x, n) or cel(DK0, x, n): continue
    k = {7: 0, 8: 7}.get(specie(r["NOME_COMUN"] or ""), specie(r["NOME_COMUN"] or "")); c = float(r["CIRCONF_CM"] or 0); h = float(cel(mx, x, n))
    if h < 2.5: h = min(3 + c / 14, 14) if c else 4          # piantato dopo il volo o potato
    h = min(h, {1: 24, 3: 6.5, 5: 7.5}.get(k, 28)); A.append((x, n, h, k)); segna(x, n, max(2, h * .2))
pub = len(A); log("alberi pubblici", pub)
pk = (nds == ndi.maximum_filter(nds, 5)) & (nd > 3) & ~occ
aq = ndi.binary_dilation(acqua, iterations=6); XC, NC = np.meshgrid(VX0 + np.arange(VW) + .5, VN1 - np.arange(VH) - .5)
verde_vic = ndi.binary_dilation(gr > 0, iterations=3); centro = (XC > -1000) & (XC < 640) & (NC > -640) & (NC < 520)      # nel centro lastricato il LiDAR scambia ombrelloni, palchi e statue per alberi
chiuso = ndi.binary_dilation((col.reshape(VH, 2, VW, 2) == 1).mean((1, 3)) > .5, iterations=1); pk &= ~aq & ~(centro & ~verde_vic & ~(chiuso & (nd > 6))) & ~(~verde_vic & (nd < 5))
pz_ = ndi.binary_dilation(cache("alti")["h"] > 0, iterations=3) if os.path.exists(f"{CACHE}/alti.npz") else np.zeros_like(pk); pk &= ~pz_
ii, jj = np.nonzero(pk); o = np.argsort(-nds[ii, jj])
for i, j in zip(ii[o], jj[o]):
    if occ[i, j] or math.hypot(VX0 + j + 77, VN1 - i + 372) < 40: continue            # piazza della Signoria: niente alberi, il LiDAR prende per tali gli allestimenti
    h = float(nd[i, j]); x, n = VX0 + j + .5, VN1 - i - .5; g = gr[i, j]
    w = nd[max(0, i - 3):i + 4, max(0, j - 3):j + 4]; stretto = h > 8 and (w > h * .4).mean() < .42
    k = 3 if g == 4 and h < 8 else (1 if stretto else (4 if h > 17 and rng.random() < .25 else (6 if g == 3 and rng.random() < .6 else (5 if h < 5 else 0))))
    A.append((x, n, min(h, 28), k)); segna(x, n, {1: 1.6, 3: 2.4}.get(k, max(1.6, h * .17)))
A = np.array(A); log("alberi totali", len(A), np.bincount(A[:, 3].astype(int)))
# fuori dall'area dettagliata: alberi radi da LiDAR (dove c'e') e boschi OSM
T3 = importlib.import_module("03_terreno"); from rasterio import features; from rasterio.transform import from_origin
RR, PP = 8192, 8; KK = 2 * RR // PP
VL = []
MAP = {"forest": 3, "wood": 3, "scrub": 3, "orchard": 4, "vineyard": 5, "farmland": 2, "meadow": 2, "grass": 1, "park": 1}
for e in osm("verde_largo"):
    t = e.get("tags", {}); v = MAP.get(t.get("landuse")) or MAP.get(t.get("natural")) or MAP.get(t.get("leisure"))
    if v:
        try: VL += [(p, v) for p in T3.poligoni(e) if not p.is_empty]
        except Exception: pass
VL.sort(key=lambda q: -q[0].area); trl = from_origin(-RR, RR, PP, PP); vl = features.rasterize(VL, (KK, KK), transform=trl, dtype=np.uint8)
T4 = importlib.import_module("04_tetti"); I = pickle.load(open(f"{CACHE}/isolati_lontani.pkl", "rb")); ed = features.rasterize([(s[2], 1) for o in I for s in o["sag"]], (KK, KK), transform=trl, all_touched=True, dtype=np.uint8)
ed2 = ndi.gaussian_filter(ed.astype(np.float32), 5)
can = np.zeros((KK, KK), np.float32)
for i in range(0, KK, 128):
    for j in range(0, KK, 128):
        b = (-RR + j * PP, -RR + (j + 128) * PP, RR - (i + 128) * PP, RR - i * PP); d = mosaico("dsm", *b)
        if np.isnan(d).all(): continue
        d = np.nan_to_num(d - mosaico("dtm", *b)); can[i:i + 128, j:j + 128] = np.clip(d, 0, 30).reshape(128, PP, 128, PP).mean((1, 3))
can[ndi.binary_dilation(ed > 0)] = 0
xs = -RR + (np.arange(KK) + .5) * PP; ns = RR - (np.arange(KK) + .5) * PP; XX, NN = np.meshgrid(xs, ns)
dentro = (XX > VX0) & (XX < VX1) & (NN > VN0) & (NN < VN1); d0 = np.hypot(XX, NN)
bosco = np.maximum(np.clip(can / 8, 0, 1), np.where(vl == 3, .85, 0)); prob = np.where(dentro | (ed > 0), 0, np.where(vl == 3, .5, np.clip(can / 9, 0, .6)) + np.where(vl == 4, .35, 0) + np.where((vl == 0) & (ed2 < .02), .05, 0)) * np.clip(1.35 - d0 / 7000, .12, 1)
q = rng.random((KK, KK)) < prob; i, j = np.nonzero(q); L = np.c_[XX[i, j] + rng.uniform(-4, 4, len(i)), NN[i, j] + rng.uniform(-4, 4, len(i))]
hL = np.where(can[i, j] > 1.5, np.clip(can[i, j] * 1.5, 5, 22), rng.uniform(6, 13, len(i))); kL = np.where(vl[i, j] == 4, 3, np.where(rng.random(len(i)) < .2, 1, 0)); hL = np.where(kL == 3, 5, hL)
if len(L) > 26000: s = rng.permutation(len(L))[:26000]; L, hL, kL = L[s], hL[s], kL[s]
log("alberi lontani", len(L))
Y = ter(A[:, 0], A[:, 1]); YL = ter(L[:, 0], L[:, 1])
def ord_z(x, n):      # ordine per celle da 128 m: utile per il culling a gruppi
    c = ((np.floor((x - VX0) / 128)).astype(int) * 1000 + np.floor((n - VN0) / 128).astype(int)); return np.argsort(c, kind="stable")
o = ord_z(A[:, 0], A[:, 1]); A, Y = A[o], Y[o]
scrivi(f"{PUB}/alberi.fz", dict(x=(np.round(A[:, 0] * 10).astype(np.int16), "ds"), n=(np.round(A[:, 1] * 10).astype(np.int16), "ds"), y=(np.round(Y * 50).astype(np.uint16), "ds"), h=np.round(np.clip(A[:, 2], 0, 31) * 8).astype(np.uint8), k=A[:, 3].astype(np.uint8),
    lx=(np.round(L[:, 0]).astype(np.int16), "ds"), ln=(np.round(L[:, 1]).astype(np.int16), "ds"), ly=(np.round(YL * 10).astype(np.uint16), "ds"), lh=np.round(hL * 8).astype(np.uint8), lk=kL.astype(np.uint8)))
np.save(f"{CACHE}/alberi.npy", A)
# ================= colori del terreno lontano (8 m) + densita' luminosa
C = {0: (150, 146, 104), 1: (112, 132, 72), 2: (160, 152, 98), 3: (62, 82, 46), 4: (134, 138, 92), 5: (138, 134, 80)}
im = np.zeros((KK, KK, 3), np.float32)
for k, c in C.items(): im[vl == k] = c
campi = ndi.zoom(rng.random((KK // 16, KK // 16)), 16, order=0); fine = rng.random((KK, KK)); im *= (.82 + .3 * campi + .1 * fine)[..., None]
urb = np.clip(ed2 * 3.2, 0, 1)[..., None]; im = im * (1 - urb * .75) + np.array([148, 138, 122]) * urb * .75
b = ndi.gaussian_filter(np.clip(bosco, 0, 1), .7)[..., None]; im = im * (1 - b * .85) + np.array([58, 78, 44]) * b * .85 * (.8 + .4 * fine[..., None])
fiu = features.rasterize([(T3.fiume(), 1)], (KK, KK), transform=trl, dtype=np.uint8) > 0; im[fiu] = (92, 104, 96)
# strade lontane e punti luce
ST = [w for w in osm("strade_larghe")]; luci = []; stl = []
for w in ST:
    p = np.c_[da_lonlat([q["lon"] for q in w["geometry"]], [q["lat"] for q in w["geometry"]])]; h = w["tags"]["highway"]; stl.append((LineString(p), 1))
    passo = {"motorway": 60, "trunk": 40, "primary": 32, "secondary": 34, "tertiary": 36}.get(h, 42); d = rng.uniform(0, passo)
    lit = w["tags"].get("lit")
    for a, c in zip(p[:-1], p[1:]):
        l = np.hypot(*(c - a))
        while d < l:
            x, n = a + (c - a) * d / l; d += passo
            if (VX0 + 8 < x < VX1 - 8 and VN0 + 8 < n < VN1 - 8) or abs(x) > 8100 or abs(n) > 8100: continue
            u = cel(ed2, 0, 0) if False else ed2[int((RR - n) / PP), int((x + RR) / PP)]
            if lit != "yes" and rng.random() > .12 + u * 14: continue
            luci.append((x + rng.uniform(-3, 3), n + rng.uniform(-3, 3), 7.5 + rng.random() * 2, 1 if rng.random() < .72 else 0))
        d -= l
sm = features.rasterize(stl, (KK, KK), transform=trl, all_touched=False, dtype=np.uint8) > 0; im[sm] = im[sm] * .6 + np.array([120, 116, 110]) * .4
luci = np.array(luci); 
if len(luci) > 30000: luci = luci[rng.permutation(len(luci))[:30000]]
gl = np.zeros((KK, KK), np.float32); np.add.at(gl, (((RR - luci[:, 1]) / PP).astype(int), ((luci[:, 0] + RR) / PP).astype(int)), 1); gl = ndi.gaussian_filter(gl, 1.6) * 9
from PIL import Image
Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(f"{CACHE}/lontano_disegnato.png")          # riserva: il sito usa l'ortofoto (16_ortofoto.py)
Image.fromarray(np.clip(gl * 255, 0, 255).astype(np.uint8)).resize((1024, 1024), Image.BOX).save(f"{PUB}/lontano_luci.webp", quality=75, method=6)
log("luci lontane", len(luci))
# ================= lampioni vicini
occL = {}
def lib(x, n, d):
    c = (int(x // 16), int(n // 16))
    return all((x - a) ** 2 + (n - b) ** 2 > d * d for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in occL.get((c[0] + i, c[1] + j), ()))
LA = []
def metti(x, n, y, k, a):
    if math.hypot(x - 693, n + 1083) < 13 or math.hypot(x + 88.8, n - 203.4) < 9: return          # niente pali davanti al punto panoramico
    occL.setdefault((int(x // 16), int(n // 16)), []).append((x, n)); LA.append((x, n, y, k, a))
VIE = sorted(G["vie"], key=lambda v: -v[1]); DK = np.load(f"{CACHE}/alti.npz")["h"] if os.path.exists(f"{CACHE}/alti.npz") else np.zeros((VH, VW), np.float32)
def suolo(x, n):          # impalcato del ponte se c'e', altrimenti terreno
    k = DK[min(max(int(VN1 - n), 0), VH - 1), min(max(int(x - VX0), 0), VW - 1)]; return float(k) if k > 0 else float(ter(x, n))
for nm, cl, bici, auto, ow, sca, pon, ids, wid in VIE:
    if cl == 0 and pon: continue
    p = nodi[ids]; passo = {6: 30, 5: 28, 4: 26, 3: 23, 2: 34, 1: 20, 0: 27}.get(cl, 26); d = passo * .4; lato = 1 if zlib.crc32(str(wid).encode()) & 1 else -1
    for a, b in zip(p[:-1], p[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        if l < .01: continue
        ux, un = (b[0] - a[0]) / l, (b[1] - a[1]) / l
        while d < l:
            x, n = a[0] + ux * d, a[1] + un * d; d += passo; lato = -lato
            for s in ((1, -1) if cl >= 5 else (lato, -lato)):
                px, pn = -un * s, ux * s; ok = None
                for q in np.arange(.5, 15, .5):
                    X, N = x + px * q, n + pn * q; c = cel(edi, X, N, 2); w = cel(acqua, X, N); 
                    if c: ok = ("muro", q) if q < 9.5 else None; break
                    if w and not pon: ok = ("palo", max(.5, q - 1.2)); break
                    if q > (1.2 if cl == 0 else 1.8) and not cel(strada, X, N): ok = ("palo", q + .4); break
                if not ok: continue
                X, N = x + px * ok[1], n + pn * ok[1]
                if ok[0] == "palo" and cel(edi, X + px * 1.6, N + pn * 1.6, 2): X += px * 1.2; N += pn * 1.2; ok = ("muro", ok[1])
                if ok[0] == "palo" and (cel(col, X, N, 2) == 1 and not pon): continue
                if not lib(X, N, passo * .62): continue
                if cl == 0 and gr[min(max(int(VN1 - N), 0), VH - 1), min(max(int(X - VX0), 0), VW - 1)] in (3, 4, 5, 7): continue
                y = suolo(X - px * .5, N - pn * .5); ang = math.atan2(-pn, -px)
                if ok[0] == "muro":
                    t = ok[1]
                    for f in np.arange(ok[1] - .6, ok[1] + 2.2, .1):          # contro il muro
                        if cel(edi, x + px * f, n + pn * f, 2): t = f; break
                    metti(x + px * (t - .15), n + pn * (t - .15), y + 5.1, 1, ang)
                else: metti(X, N, y, 2 if cl >= 4 and not (330 < X < 1300 and -1700 < N < -700) else 0, ang)
                if cl < 5: break
        d -= l
for e in osm("nodi_vicini"):
    if e["tags"].get("highway") == "street_lamp":
        x, n = map(float, da_lonlat(e["lon"], e["lat"]))
        if VX0 < x < VX1 and VN0 < n < VN1 and lib(x, n, 9) and not cel(edi, x, n, 2) and not cel(acqua, x, n): metti(x, n, float(ter(x, n)), 0, 0)
# Piazza della Repubblica ha i suoi candelabri a globi; in Piazza della Signoria niente pali davanti a Loggia, statue e Palazzo Vecchio
from shapely.geometry import Polygon as _Pg
_rep, _sig = _Pg([(-205, -128), (-118, -128), (-118, -248), (-205, -248)]), _Pg([(-52, -462), (12, -455), (18, -372), (-30, -372), (-52, -420)])
LA = [q for q in LA if not (q[3] != 1 and (_rep.contains(Point(q[0], q[1])) or _sig.contains(Point(q[0], q[1]))))]
for _x, _n in [(-193.5, -188.3 + d) for d in (-38, -15, 15, 38)] + [(-131.5, -202), (-131.5, -232), (-131.5, -155), (-160, -226.5)]: LA.append((_x, _n, float(ter(_x, _n)), 3, .4))
LA = np.array(LA)
# sui ponti i lampioni stanno ai lati, contro la spalletta: mai in mezzo alla carreggiata
import pickle
sp = 0
for P_, q_ in pickle.load(open(f"{CACHE}/collisioni_extra.pkl", "rb"))["impalcati"]:
    if not isinstance(q_, tuple): continue
    a_, t_, S_, _ = q_; a_, t_ = np.array(a_), np.array(t_); nr_ = np.array([t_[1], -t_[0]]); hw_ = abs((np.array(P_[0]) - a_) @ nr_); c_ = a_ + t_ * S_[-1] / 2
    if np.hypot(c_[0] + 222, c_[1] + 600) < 40: continue          # Ponte Vecchio ha le botteghe ai lati
    s_, d_ = (LA[:, :2] - a_) @ t_, (LA[:, :2] - a_) @ nr_; m_ = (s_ > -2) & (s_ < S_[-1] + 2) & (abs(d_) < hw_)
    for k_, i_ in enumerate(np.nonzero(m_)[0][np.argsort(s_[m_])]): LA[i_, :2] = a_ + t_ * s_[i_] + nr_ * (1 if k_ % 2 else -1) * (hw_ - .85); sp += 1
print("lampioni accostati alle spallette dei ponti:", sp)
log("lampioni vicini", len(LA), np.bincount(LA[:, 3].astype(int)))
np.save(f"{CACHE}/lampioni.npy", LA)
# ================= arredi: panchine, rastrelliere, motorini, dehors, auto in sosta
OG = []       # x, n, y, angolo, tipo : 0 panchina 1 bici 2 motorino 3 tavolino+sedie 4 ombrellone 5 auto 6 fioriera 7 cestino 8 fontanella 9 banco del mercato
def gradiente(x, n):
    g = [(cel(edi, x + dx, n + dy, 2), dx, dy) for r in (2, 4) for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, -r), (r, -r), (-r, r))]
    s = [(-dx, -dy) for c, dx, dy in g if c]; return math.atan2(sum(b for a, b in s), sum(a for a, b in s)) if s else rng.uniform(0, 6.28)
def libero(x, n, r=.5): return all(cel(col, x + a, n + b, 2) in (0, 3) for a, b in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)))
def add(x, n, a, k):
    if VX0 < x < VX1 and VN0 < n < VN1 and libero(x, n): OG.append((x, n, float(ter(x, n)), a % 6.2832, k)); return True
for e in osm("nodi_vicini"):
    t = e["tags"]; am = t.get("amenity")
    if am in ("bench", "bicycle_parking", "motorcycle_parking", "bicycle_rental", "waste_basket", "drinking_water"):
        x, n = map(float, da_lonlat(e["lon"], e["lat"])); a = gradiente(x, n)
        if am == "bench": add(x, n, math.radians(90 - float(t["direction"])) if t.get("direction", "x").isdigit() else a, 0)
        elif am == "waste_basket": add(x, n, a, 7)
        elif am == "drinking_water": add(x, n, a, 8)
        else:
            try: q = int(t.get("capacity", "8"))
            except ValueError: q = 8
            k = 2 if am == "motorcycle_parking" else 1
            for i in range(min(q, 12)):
                if rng.random() < .72: s = (i - min(q, 12) / 2) * (.95 if k == 2 else .62); add(x - math.sin(a) * s, n + math.cos(a) * s, a + rng.uniform(-.1, .1), k)
NG = json.load(open(f"{CACHE}/negozi.json"))
for x, n, g, nx, nn, bw, h0, nome, tipo, st in NG:
    if tipo in ("restaurant", "cafe", "bar", "pub", "ice_cream", "fast_food"):
        lungo = 0
        for q in np.arange(1, 11, .5):
            if cel(col, x + nx * q, n + nn * q, 2) == 1: break
            lungo = q
        if lungo < 5.5 or (tipo != "restaurant" and rng.random() < .35): continue
        file = 2 if lungo > 8 else 1; a = math.atan2(nn, nx); m = 2 if bw < 4 else 3
        for f in range(file):
            for i in range(-(m // 2), m - m // 2):
                X = x + nx * (1.7 + f * 1.9) - nn * i * 1.9; N = n + nn * (1.7 + f * 1.9) + nx * i * 1.9
                if cel(col, X, N, 2) != 1 and add(X, N, a + rng.uniform(-.2, .2), 3) and lungo > 7 and i % 2 == 0 and f == 0: OG.append((X + nx * .9, N + nn * .9, float(ter(X, N)), a, 4))
        if rng.random() < .5: add(x + nx * 1.2 - nn * (m * .95 + .5), n + nn * 1.2 + nx * (m * .95 + .5), a, 6)
# auto e motorini in sosta lungo il bordo delle strade carrabili
zona = lambda x, n: -1000 < x < 620 and -640 < n < 520      # ZTL: quasi solo motorini e bici
for nm, cl, bici, auto, ow, sca, pon, ids, wid in G["vie"]:
    if pon or cl not in (2, 3, 4) or not auto: continue
    p = nodi[ids]; L = LineString(p)
    if L.length < 25: continue
    for s in (-1, 1):
        if rng.random() < .4: continue
        d = 9.
        while d < L.length - 9:
            a, b = L.interpolate(d), L.interpolate(d + .5); ux, un = (b.x - a.x) / .5, (b.y - a.y) / .5; z = zona(a.x, a.y); mot = rng.random() < (.88 if z else .22)
            bordo = None
            for q in np.arange(1.5, 9, .25):
                X, N = a.x - un * s * q, a.y + ux * s * q
                if not cel(strada, X, N) or cel(col, X, N, 2) == 1: bordo = q; break
            if bordo and bordo > (3.4 if not mot else 2.6) and rng.random() < (.3 if z else .62):
                q = bordo - (1.15 if not mot else 1.1); X, N = a.x - un * s * q, a.y + ux * s * q; an = math.atan2(un, ux)
                if mot: add(X, N, an + s * 1.45 + rng.uniform(-.12, .12), 2); d += 1.05
                else: d += 5.6                                              # niente automobili in citta'
            else: d += 4 + rng.random() * 9
# mercato di San Lorenzo e Porcellino
for nome, tot in (("Via dell'Ariento", 34), ("Piazza del Mercato Centrale", 8)):
    if nome not in G["nomi"]: continue
    k = G["nomi"].index(nome); messi = 0
    for v in G["vie"]:
        if v[0] != k: continue
        L = LineString(nodi[v[7]]); d = 3.
        while d < L.length - 3 and messi < tot:
            a, b = L.interpolate(d), L.interpolate(d + .5); an = math.atan2(b.y - a.y, b.x - a.x); s = 1 if messi % 2 else -1
            if add(a.x - math.sin(an) * s * 2.4, a.y + math.cos(an) * s * 2.4, an, 9): messi += 1
            d += 1.9
O = np.array(OG); log("arredi", len(O), np.bincount(O[:, 4].astype(int)))
# ================= tram: solo binari in esercizio
R = [e for e in osm("rotaie") if e["type"] == "way" and e["tags"].get("railway") == "tram"]; tram = []
for e in R:
    p = np.c_[da_lonlat([q["lon"] for q in e["geometry"]], [q["lat"] for q in e["geometry"]])]
    if (np.abs(p[:, 0]) < 2600).any() and (np.abs(p[:, 1]) < 2600).any(): tram.append([e["id"], [[round(float(a), 2), round(float(b), 2)] for a, b in p]])
linee = []
for e in osm("rotaie"):
    if e["type"] != "relation" or e["tags"].get("ref") not in ("T1", "T2"): continue
    ways = [m for m in e["members"] if m["type"] == "way" and m.get("role", "") == "" and m.get("geometry")]; ids = {q["id"] for q in R}; P = []; pezzi = []
    for m in ways:
        g = [[round(float(a), 2), round(float(b), 2)] for a, b in np.c_[da_lonlat([q["lon"] for q in m["geometry"]], [q["lat"] for q in m["geometry"]])]]
        if m["ref"] not in ids: continue
        if P and math.dist(P[-1], g[0]) > math.dist(P[-1], g[-1]): g = g[::-1]
        elif not P and len(ways) > 1:
            g2 = np.c_[da_lonlat([q["lon"] for q in ways[1]["geometry"]], [q["lat"] for q in ways[1]["geometry"]])]
            if min(math.dist(g[0], g2[0]), math.dist(g[0], g2[-1])) < min(math.dist(g[-1], g2[0]), math.dist(g[-1], g2[-1])): g = g[::-1]
        if P and math.dist(P[-1], g[0]) > 60: pezzi.append(P); P = []
        P += g if not P else g[1:]
    pezzi.append(P); P = max(pezzi, key=len)
    q = [p for p in P if VX0 - 300 < p[0] < VX1 + 300 and VN0 - 300 < p[1] < VN1 + 300]
    if len(q) > 5: linee.append([e["tags"]["ref"], e["tags"]["name"], q]); log(e["tags"]["name"], len(P), "punti,", len(q), "in vista")
# fermate: nelle relazioni OSM delle linee
ferm = []
for e in osm("rotaie"):
    if e["type"] != "relation" or e["tags"].get("route") != "tram": continue
    for m in e["members"]:
        if m["type"] == "node" and m["role"].startswith("stop"):
            x, n = da_lonlat(m["lon"], m["lat"])
            if VX0 - 300 < x < VX1 + 300 and VN0 - 300 < n < VN1 + 300 and not any(math.hypot(x - f[0], n - f[1]) < 2 for f in ferm): ferm.append([round(float(x), 1), round(float(n), 1), ""])
log("fermate del tram", len(ferm))
# ================= percorso guidato in bici
EVITA = {"Via dei Bastioni", "Via di San Miniato al Monte", "Vicolo degli Adimari", "Vicolo dell'Onestà", "Chiasso dei Baroncelli", "Via Lambertesca", "Via dei Georgofili", "Via dei Girolami", "Via dei Renai", "Via delle Farine", "Via della Condotta"}
adj = {}
for k, v in enumerate(G["vie"]):
    nm, cl, bici, auto, ow, sca, pon, ids, wid = v
    if bici == 0: continue
    w = LineString(nodi[ids]).length if False else 1
    for a, b in zip(ids[:-1], ids[1:]):
        l = math.dist(nodi[a], nodi[b]); c = l * {0: 1.8, 1: 1.0, 2: 1.2, 3: 1.0, 4: 1.1, 5: 1.3, 6: 1.35}.get(cl, 1.2) * (3 if bici == 1 and cl == 0 else 1.5 if bici == 1 else 1) * (12 if G["nomi"][nm] in EVITA else 1)
        if ow != -1: adj.setdefault(a, []).append((b, c, k))
        if ow != 1 or cl <= 1: adj.setdefault(b, []).append((a, c, k))
        elif ow == 1: adj.setdefault(b, []).append((a, c * 6, k))
def vicino(x, n, nome=None):
    I_ = range(len(nodi)) if nome is None else sorted({i for v in G["vie"] if G["nomi"][v[0]] == nome for i in v[7]}); I_ = [i for i in I_ if i in adj]
    return min(I_, key=lambda i: math.hypot(nodi[i][0] - x, nodi[i][1] - n))
def cammino(a, b):
    D = {a: 0}; pr = {}; q = [(0, a)]
    while q:
        d, i = heapq.heappop(q)
        if i == b: break
        if d > D[i]: continue
        for j, c, k in adj.get(i, ()):
            if d + c < D.get(j, 1e18): D[j] = d + c; pr[j] = (i, k); heapq.heappush(q, (d + c, j))
    if b not in D: return None
    P = [b]; K_ = []
    while P[-1] != a: i, k = pr[P[-1]]; P.append(i); K_.append(k)
    return P[::-1], K_[::-1]
T_ = [("Via dei Cerretani", -127, 31), ("Piazza San Giovanni", -80, 27), ("Piazza del Duomo", -53, -2), ("Piazza San Giovanni", -81, -30), ("Via Roma", -127, -60), ("Via Roma", -126, -108), ("Calimala", -124, -255), ("Via Orsanmichele", -96, -255), ("Via dei Calzaiuoli", -54, -288), ("Via dei Calzaiuoli", -53, -345), ("Piazza della Signoria", -51, -364), ("Piazzale degli Uffizi", -12, -454), ("Piazzale degli Uffizi", -45, -589),
      ("Lungarno degli Archibusieri", -101, -570), ("Ponte Vecchio", -225, -620), ("Via dei Bardi", -200, -690), ("Lungarno Torrigiani", 60, -790), ("Lungarno Serristori", 450, -870), ("Lungarno Serristori", 600, -890), ("Lungarno Benvenuto Cellini", 950, -950), ("Piazza Francesco Ferrucci", 1190, -960),
      ("Viale Michelangiolo", 1330, -1150), ("Viale Michelangiolo", 1310, -1400), ("Viale Michelangiolo", 1000, -1230), ("Piazzale Michelangelo", 735, -1090)]
W_ = [vicino(x, n, nm if nm in G["nomi"] and nm != "Piazza della Signoria" else None) for nm, x, n in T_]; giro, vk = [W_[0]], []
for i in range(len(W_) - 1):
    r = cammino(W_[i], W_[i + 1])
    if r is None: log("INTERROTTO", T_[i][0], "->", T_[i + 1][0]); continue
    giro += r[0][1:]; vk += r[1]
seq = []; bic = {}
for a, b, k in zip(giro[:-1], giro[1:], vk):
    v = G["vie"][k]; nm = G["nomi"][v[0]] or "(senza nome)"; l = math.dist(nodi[a], nodi[b])
    if not seq or seq[-1][0] != nm: seq.append([nm, 0, set()])
    seq[-1][1] += l; seq[-1][2].add({0: "vietata", 1: "a mano", 2: "sì"}[v[2]] + (" contromano" if (v[4] == 1 and v[7].index(a) > v[7].index(b)) else ""))
for s in seq: print("   ", s[0], round(s[1]), "m", s[2])
# la mappa fa passare il lungarno dentro lo spigolo degli Uffizi: il percorso gira all'esterno, in mezzo alla strada
_uf = Polygon([(-65.7, -586.5), (-68.1, -594.0), (-17.2, -609.1), (-10.0, -590.0)]).buffer(2.0); gp = []
for p_, q_ in zip(nodi[giro][:-1], nodi[giro][1:]):
    l_ = LineString([p_, q_]); k_ = max(1, int(l_.length // 2)) if l_.intersects(_uf) else 1
    gp += [np.array(p_) + (np.array(q_) - np.array(p_)) * j / k_ for j in range(k_)]
gp.append(nodi[giro][-1]); gp = np.array([_uf.exterior.interpolate(_uf.exterior.project(Point(*p_))).coords[0] if _uf.contains(Point(*p_)) else tuple(p_) for p_ in gp])
gp = gp[np.r_[True, np.hypot(*np.diff(gp, axis=0).T) > .4]]
# si parte dalla visuale "Duomo e Battistero" del menu dei luoghi: verso la facciata, curva davanti al Campanile e via per Via Roma
_a = [(-108, -31.8), (-96, -25.8), (-84, -20.5), (-74, -16.4), (-65, -14.6), (-57.5, -17.2), (-55.5, -23.5), (-61, -28.6), (-70, -30)]; _k = int(np.argmin(np.where(np.arange(len(gp)) > len(gp) * 0, np.hypot(gp[:, 0] + 81, gp[:, 1] + 30), 1e9)[:60])); gp = np.vstack([_a, gp[_k:]])
if os.path.exists(f"{CACHE}/percorribile.npz"):          # il percorso tracciato sulla mappa sfiora colonne e spigoli: si tiene ad almeno un metro e mezzo da cio' che e' bloccato davvero
    from scipy import ndimage as ndi; o_ = np.load(f"{CACHE}/percorribile.npz")["o"] == 1; F_ = (ndi.distance_transform_edt(~o_) - ndi.distance_transform_edt(o_)).astype(np.float32) * .5; F_ = ndi.gaussian_filter(F_, .8); gy_, gx_ = np.gradient(F_)
    l_ = LineString(gp); q_ = np.array([l_.interpolate(s).coords[0] for s in np.arange(0, l_.length, 1.)] + [tuple(gp[-1])]); q0_ = q_.copy(); v_ = lambda A, q: ndi.map_coordinates(A, [(VN1 - q[:, 1]) * 2 - .5, (q[:, 0] - VX0) * 2 - .5], order=1)
    for _ in range(160):
        f_ = v_(F_, q_); g_x, g_n = v_(gx_, q_), -v_(gy_, q_); n_ = np.maximum(np.hypot(g_x, g_n), 1e-3); w_ = np.clip((1.5 - f_) / 1.5, 0, 1)[:, None] * .22; q_ += np.c_[g_x / n_, g_n / n_] * w_; q_[1:-1] = q_[1:-1] * .7 + (q_[:-2] + q_[2:]) * .15
    s_ = np.hypot(*(q_ - q0_).T); f_ = v_(F_, q_); log("percorso spostato al massimo di", round(float(s_.max()), 1), "m; punti a meno di 60 cm da un ostacolo:", int((f_ < .6).sum()), [tuple(np.round(p_).astype(int)) for p_ in q_[f_ < .6][::6]][:20]); gp = q_
log("percorso", round(LineString(gp).length), "m")
json.dump([[nm, round(l), sorted(s)] for nm, l, s in seq], open(f"{CACHE}/percorso_verifica.json", "w"), ensure_ascii=False)
# niente tavolini, bici o vasi in mezzo al percorso guidato
_lg = LineString(gp); _v = np.array([_lg.distance(Point(*q[:2])) for q in O]); print('oggetti tolti dal percorso:', int((_v < 2.3).sum())); O = O[_v >= 2.3]
# ================= uscita
vie = [[v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]] for v in G["vie"]]
json_meta = dict(nomi=G["nomi"], vie=vie, giro=[[float(a), float(b)] for a, b in gp], tram=tram, linee=linee, fermate=ferm, negozi=NG)
o = ord_z(LA[:, 0], LA[:, 1]); LA = LA[o]; o = ord_z(O[:, 0], O[:, 1]); O = O[o]; yL = ter(luci[:, 0], luci[:, 1]) + luci[:, 2]
i16 = lambda v, k: (np.clip(np.round(v * k), -32767, 32767).astype(np.int16), "ds")
b = scrivi(f"{PUB}/citta.fz", dict(nodi=(np.round(nodi * 10).astype(np.int16), "ds"), lx=i16(LA[:, 0], 16), ln=i16(LA[:, 1], 16), ly=i16(LA[:, 2], 50), lk=LA[:, 3].astype(np.uint8), la=np.round((LA[:, 4] % 6.2832) / 6.2832 * 255).astype(np.uint8),
    ox=i16(O[:, 0], 16), on=i16(O[:, 1], 16), oy=i16(O[:, 2], 50), oa=np.round(O[:, 3] / 6.2832 * 255).astype(np.uint8), ok=O[:, 4].astype(np.uint8),
    fx=i16(luci[:, 0], 3), fn=i16(luci[:, 1], 3), fy=i16(yL, 20), fk=luci[:, 3].astype(np.uint8)), json_meta)
log("citta.fz", b / 1e6, "MB; alberi.fz", os.path.getsize(f"{PUB}/alberi.fz") / 1e6)
