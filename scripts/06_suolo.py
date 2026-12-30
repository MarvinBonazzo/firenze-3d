"""Suolo dell'area dettagliata: carreggiate e marciapiedi, verde, tipi di lastricato, collisioni,
grafo delle strade, lampioni, alberi, arredi, muri, binari."""
from comune import *
import sys, time, heapq, math, pickle, importlib, collections, shapefile
from numba import njit
from scipy import ndimage as ndi
from rasterio import features
from rasterio.transform import from_origin
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import STRtree
from pacco import scrivi
T4 = importlib.import_module("04_tetti"); T3 = importlib.import_module("03_terreno"); T5 = importlib.import_module("05_edifici")
t0 = time.time()
def log(*a): print(round(time.time() - t0, 1), *a, flush=True)
K = 2; W2, H2 = VW * K, VH * K; TR = from_origin(VX0, VN1, 1 / K, 1 / K); TR1 = from_origin(VX0, VN1, 1, 1)
def ras(geoms, touched=False, sh=(H2, W2), tr=TR):
    g = [(q, v) if not isinstance(q, tuple) else q for q, v in ((x, 1) for x in geoms)]
    g = [(a, v) for a, v in g if a is not None and not a.is_empty]
    return features.rasterize(g, sh, transform=tr, all_touched=touched, dtype=np.uint8) if g else np.zeros(sh, np.uint8)
def shp(n, f):
    r = shapefile.Reader(f"{DATI}/comune/{n}/{f}.shp", encoding="latin1"); utm = "UTM" in open(f"{DATI}/comune/{n}/{f}.prj").read()[:60]
    for s in r.iterShapeRecords():
        if s.shape.shapeType == 0 or not s.shape.points: continue
        p = np.array(s.shape.points); x, y = (p[:, 0] - E0, p[:, 1] - N0) if utm else da_gauss(p[:, 0], p[:, 1])
        if x.max() < VX0 - 60 or x.min() > VX1 + 60 or y.max() < VN0 - 60 or y.min() > VN1 + 60: continue
        z = getattr(s.shape, "z", None); pt = list(s.shape.parts) + [len(p)] if hasattr(s.shape, "parts") else [0, len(p)]
        yield s.record.as_dict(), np.c_[x, y], (np.array(z) if z is not None else None), pt
def linea(w): return np.c_[da_lonlat([p["lon"] for p in w["geometry"]], [p["lat"] for p in w["geometry"]])]

ter = T5.Terreno(); tc = cache("terreno"); acqua = tc["acqua"]; dtm = tc["dtm"]
S = [s for s in T4.sagome(["edifici_vicini"]) if s[2].intersects(box(VX0, VN0, VX1, VN1))]
NOCOL = {43284457, 787789877}      # loggia: si passa sotto
edi = ras([s[2] for s in S if s[0] not in NOCOL and s[1]["building"] not in ("roof",)]).astype(bool)
log("edifici", edi.sum() / 4)
STR = osm("strade_vicine")
CL = dict(motorway=7, trunk=7, primary=6, primary_link=6, secondary=5, secondary_link=5, tertiary=4, tertiary_link=4, unclassified=3, residential=3, living_street=3, service=2, pedestrian=1, footway=0, path=0, cycleway=0, steps=0, track=2, bridleway=0)
strade = []
for w in STR:
    t = w["tags"]; h = t["highway"]
    if h not in CL or len(w["geometry"]) < 2: continue
    if t.get("indoor") == "yes" or (t.get("tunnel") == "yes" and not (h == "pedestrian" and "name" in t)) or t.get("layer", "0")[:1] == "-" and t.get("tunnel"): continue
    if t.get("access") in ("no",) and h in ("service", "track"): continue
    strade.append((w, linea(w), CL[h]))
# ---- cordoli, muri
cord = [Polygon(p[pt[0]:pt[1]]).buffer(0) for r, p, z, pt in shp("manufatti_stradali", "mnStra_s") if len(p) > 3]
muri = []
for n, f, q in (("muri", "mDiv_t", "mDivtQe"), ("muri_sostegno", "muSos_s", "musosalt")):
    for r, p, z, pt in shp(n, f):
        if len(p) < 4: continue
        L = p[pt[0]:pt[1]]; zz = z[pt[0]:pt[1]]; b = r[q]
        g = ter(L[:, 0], L[:, 1]); base = np.minimum(g, b if b > 5 else g) - .3
        if len(L) > 3 and np.isfinite(zz).all() and (zz > 5).all(): muri.append((L, zz, base, n, [p[pt[i]:pt[i + 1]] for i in range(1, len(pt) - 1)]))
log("cordoli", len(cord), "muri", len(muri))
mp = [Polygon(L, [h for h in H if len(h) > 3]).buffer(0) for L, zz, b, n, H in muri]
# un muro blocca se supera il suolo di almeno 45 cm da entrambi i lati, o fa da parapetto
blocca = []
for (L, zz, b, n, H), P in zip(muri, mp):
    if P.area < .05: continue
    rp = np.array([[p.x, p.y] for p in [P.representative_point()]]); q = P.buffer(1.2).exterior; pp = np.array([q.interpolate(i / 12, normalized=True).coords[0] for i in range(12)])
    g = ter(pp[:, 0], pp[:, 1]); blocca.append(float(np.median(zz)) - np.percentile(g, 25) > .45)
mb = [P for P, b in zip([p for p in mp if p.area >= .05], blocca) if b]
murm = ras(mb, True).astype(bool); cordm = ras(cord, True).astype(bool)
# ---- verde
VERDE = {("landuse", "grass"): 1, ("leisure", "park"): 1, ("leisure", "garden"): 1, ("landuse", "flowerbed"): 1, ("landuse", "forest"): 3, ("natural", "wood"): 3, ("natural", "scrub"): 3, ("landuse", "orchard"): 4, ("landuse", "vineyard"): 5, ("landuse", "meadow"): 2, ("landuse", "farmland"): 2, ("landuse", "cemetery"): 1, ("amenity", "grave_yard"): 1, ("leisure", "pitch"): 6, ("leisure", "track"): 6, ("landuse", "village_green"): 1, ("landuse", "railway"): 9}
V = []
for e in osm("aree_vicine"):
    t = e.get("tags", {})
    if t.get("landuse") == "railway" and "tram" in str(t): continue
    for k, v in VERDE.items():
        if t.get(k[0]) == k[1]:
            try: V += [(p, v) for p in T3.poligoni(e) if not p.is_empty]
            except Exception: pass
            break
V.sort(key=lambda q: -q[0].area)
verde = features.rasterize(V, (H2, W2), transform=TR, dtype=np.uint8) if V else np.zeros((H2, W2), np.uint8)
acqua2 = np.kron(acqua, np.ones((K, K), bool))
log("verde", (verde > 0).sum() / 4)
# ---- carreggiata: distanza geodetica dall'asse, fermata da cordoli, case, muri e verde
LARG = {7: 9, 6: 9, 5: 8, 4: 7, 3: 5.2, 2: 3.2, 1: 40}
STON = ("sett", "paving_stones", "unhewn_cobblestone", "cobblestone", "pebblestone", "concrete:plates")
carr = [(l, c, w) for w, l, c in strade if c >= 1]
def pav(w, l):
    s = w["tags"].get("surface"); x, n = l.mean(0)
    if CL[w["tags"]["highway"]] < 4 and -900 < x < 600 and -700 < n < 480: return 1                       # nel centro storico si cammina sulla pietra anche dove OSM scrive asfalto
    if s in STON: return 1
    if s in ("asphalt", "concrete", "paved"): return 2
    if s in ("fine_gravel", "gravel", "compacted", "ground", "dirt", "earth", "unpaved", "grass"): return 3
    if w["tags"]["highway"] in ("pedestrian",): return 1
    return 1 if -900 < x < 600 and -700 < n < 500 and CL[w["tags"]["highway"]] < 4 else 2
@njit(cache=True)
def geodetica(semi, barr, lim):
    H, W = barr.shape; D = np.full((H, W), np.float32(1e9)); own = np.full((H, W), -1, np.int32)
    q = [(np.float32(0), 0, 0, 0)]; q.pop()
    for k in range(len(semi)):
        x, y, i = semi[k]
        if 0 <= x < W and 0 <= y < H and not barr[y, x]: D[y, x] = 0; own[y, x] = i; heapq.heappush(q, (np.float32(0), int(x), int(y), int(i)))
    while q:
        d, x, y, i = heapq.heappop(q)
        if d > D[y, x]: continue
        for dx, dy, c in ((1, 0, 1.), (-1, 0, 1.), (0, 1, 1.), (0, -1, 1.), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
            u, v = x + dx, y + dy
            if 0 <= u < W and 0 <= v < H and not barr[v, u]:
                e = np.float32(d + c)
                if e < D[v, u] and e <= lim[i]: D[v, u] = e; own[v, u] = i; heapq.heappush(q, (e, u, v, i))
    return D, own
sem = []
for i, (l, c, w) in enumerate(carr):
    for a, b in zip(l[:-1], l[1:]):
        n = max(1, int(np.hypot(*(b - a)) * K * 1.5)); q = a + (b - a) * np.linspace(0, 1, n + 1)[:, None]
        sem += [((x - VX0) * K, (VN1 - y) * K, i) for x, y in q]
sem = np.array(sem).astype(np.int64)
eu = np.ones((H2, W2), bool); ok = (sem[:, 0] >= 0) & (sem[:, 0] < W2) & (sem[:, 1] >= 0) & (sem[:, 1] < H2); eu[sem[ok, 1], sem[ok, 0]] = False
E = ndi.distance_transform_edt(eu).astype(np.float32)
barr = edi | cordm | murm | (acqua2) | ((verde > 0) & (verde != 1))
# gli assi attraversano comunque i cordoli (passi carrabili)
D, own = geodetica(sem, barr, np.array([LARG[c] * K for _, c, _ in carr], np.float32))
strada = (D < 1e8) & (D < E * 1.28 + 3)
strada = ndi.binary_opening(strada, iterations=2) | (strada & (E < 3)); strada = ndi.binary_closing(strada, iterations=2) & ~edi & ~murm
log("carreggiata m2", strada.sum() / 4)
# ---- piazze e zone pedonali: tutto lastricato
def tipo_attorno(lista, f, base):
    m = np.zeros((VH, VW), np.uint8); G = [(LineString(l), f(w, l)) for l, c, w in lista]
    features.rasterize(G, out=m, transform=TR1, all_touched=True); idx = ndi.distance_transform_edt(m == 0, return_distances=True, return_indices=True)
    return m[tuple(idx[1])], idx[0], idx[1]
pst, dst, ist = tipo_attorno(carr, pav, 2)
# angolo della strada piu' vicina (0..180 gradi), pesato
ang = np.zeros((VH, VW), np.uint8); G = []
for l, c, w in carr + [(l, c, w) for w, l, c in strade if c == 0]:
    for a, b in zip(l[:-1], l[1:]):
        if np.hypot(*(b - a)) > 1: G.append((LineString([a, b]), 1 + int((math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180) / 180 * 254)))
features.rasterize(G, out=ang, transform=TR1, all_touched=True); ii = ndi.distance_transform_edt(ang == 0, return_distances=False, return_indices=True); ang = ang[tuple(ii)]
pie = [(l, c, w) for w, l, c in strade if c == 0]
ppi, dpi_, _ = tipo_attorno(pie, pav, 2)
# ---- vegetazione dal LiDAR
dsm = mosaico("dsm", VX0, VX1, VN0, VN1); nd = np.nan_to_num(dsm - np.nan_to_num(mosaico("dtm", VX0, VX1, VN0, VN1)))
edi1 = ndi.binary_dilation(edi.reshape(VH, 2, VW, 2).any((1, 3)), iterations=1); mur1 = murm.reshape(VH, 2, VW, 2).any((1, 3)); acq1 = acqua
str1 = strada.reshape(VH, 2, VW, 2).mean((1, 3)) > .5; ver1 = verde[::2, ::2]
cor1 = ras([LineString(l).buffer(5.5) for l in ([(-192, -531), (-96, -578)], [(-98, -580), (-94, -560)], [(-231, -626), (-246, -662)])]).astype(bool).reshape(VH, 2, VW, 2).any((1, 3))      # il Corridoio Vasariano non e' un albero
veg = (nd > 2.2) & ~edi1 & ~acq1 & ~cor1; veg = ndi.binary_opening(veg, iterations=1)
gy, gx = np.gradient(dtm); pend = ndi.gaussian_filter(np.hypot(gx, gy), 3)
libero = ~edi1 & ~str1 & ~acq1
lontano = ndi.distance_transform_edt(~str1) > 7
rad = ndi.gaussian_filter(veg.astype(np.float32), 5)
NDV = ndi.gaussian_filter(np.load(f"{CACHE}/ndvi.npz")["v"], 1.0); veg &= ndi.maximum_filter(NDV, 5) > .06      # l'infrarosso scarta le chiome finte: impalcature, cavi, cavalcavia
terra = libero & (ver1 == 0) & (lontano | (pend > .16)) & ((rad > .12) | (pend > .10) | (ndi.uniform_filter(ndi.binary_dilation(edi1, iterations=2).astype(np.float32), 61) < .22))
citt = (np.arange(VW)[None] + VX0 > -1050) & (np.arange(VW)[None] + VX0 < 700) & (VN1 - np.arange(VH)[:, None] < 560) & (VN1 - np.arange(VH)[:, None] > -760); terra &= ~(citt & (dtm > 46.2) & (dtm < 60) & (rad < .45))      # nel centro lastricato niente erba inventata lungo i muri
terra &= (ndi.maximum_filter(NDV, 3) > .07) & ((NDV > .27) | ~ndi.binary_dilation(str1, iterations=6))      # erba solo dove l'infrarosso la vede
bordi = (tc["m"] & ~acq1)                                      # rive e barre dell'Arno
gr = np.where(ver1 > 0, ver1, np.where(terra, 7, 0)).astype(np.uint8); gr[bordi] = 8; gr[str1 | edi1 & (ver1 == 0)] = 0; gr[(ndi.gaussian_filter(np.hypot(gx, gy), 1) > .48) & str1 & ~edi1 & ~acq1 & (ndi.maximum_filter(NDV, 11) > .10) & (ndi.uniform_filter(edi1.astype(np.float32), 9) < .15)] = 7      # scarpate dentro le piazze: siepi e terra, non lastricato in salita
from PIL import Image as _I, ImageDraw as _D
_m = _I.new("L", (VW, VH), 0); _D.Draw(_m).polygon([(x - VX0, VN1 - n) for x, n in PIAZZA_SMN[:3] + [(-530, 103), (-500, 103)] + PIAZZA_SMN[6:]], fill=1); gr[np.asarray(_m) > 0] = 0          # le aiuole vere sono modelli
log("verde totale", (gr > 0).sum())
# ---- distanze con segno
def sdf(m, k): return (ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)) / k
def q8(d, s): return np.clip(np.round(d * s + 128), 0, 255).astype(np.uint8)
giu = lambda a: a.reshape(VH, 2, VW, 2).mean((1, 3))
sS = giu(sdf(strada, K)); sG = sdf(ndi.binary_opening(gr > 0, iterations=1), 1); sE = giu(sdf(edi, K))
np.savez(f"{CACHE}/suolo_tmp.npz", strada=str1, edi=edi, gr=gr, sE=sE.astype(np.float32), veg=veg, murm=murm, verde=ver1)
centro = np.zeros((VH, VW), bool); xs = np.arange(VW) + VX0; ns = VN1 - np.arange(VH)
centro = (xs[None] > -1050) & (xs[None] < 700) & (ns[:, None] > -1000) & (ns[:, None] < 620)
marc = np.where(centro, 1, 2).astype(np.uint8); marc = np.where((dpi_ < 6) & (ppi == 3), 3, marc)
ids = (pst | marc << 2 | np.minimum(gr, 15) << 4).astype(np.uint8)
from PIL import Image
Image.fromarray(np.stack([q8(sS, 16), q8(sG, 16), q8(sE, 16)], -1)).save(f"{PUB}/suolo_a.webp", lossless=False, quality=88, method=6)
Image.fromarray(np.stack([ids, ang, np.zeros_like(ids)], -1)).save(f"{PUB}/suolo_b.webp", lossless=True, quality=100, method=6)
log("mappe del suolo", {f: round(os.path.getsize(f"{PUB}/{f}") / 1e6, 2) for f in ("suolo_a.webp", "suolo_b.webp")})
# ---- collisioni a 0,5 m: 0 libero, 1 bloccato, 2 scale (solo a piedi), 3 carreggiata per le auto
col = np.zeros((H2, W2), np.uint8)
aut = [(l, c, w) for l, c, w in carr if c >= 2 and w["tags"].get("motor_vehicle") not in ("no", "private") and w["tags"].get("access") not in ("private", "no")]
corr = ras([LineString(l).buffer(3.4 if c < 6 else 5) for l, c, w in aut]).astype(bool)
col[strada & corr] = 3; col[edi | murm] = 1
pas = T5.sottopassi(); pm = ras([p[0] for p in pas]).astype(bool); col[pm & (col == 1)] = 0
r = shapefile.Reader(f"{DATI}/comune/ponti/pont_se.shp", encoding="latin1"); pont = [Polygon(np.c_[da_gauss(*np.array(s.points).T)]).buffer(.3) for s in r.shapes()]
pm = ras([p for p in pont]).astype(bool); col[acqua2 & ~pm] = 1
sc = ras([LineString(l).buffer(max(1.4, float(w["tags"].get("width", "3").split(" ")[0].replace(",", ".") or 3) / 2 if w["tags"].get("width", "3").replace(".", "").isdigit() else 1.5), cap_style=2) for w, l, c in strade if w["tags"]["highway"] == "steps"]).astype(bool)
col[sc & (col != 1)] = 2
# varchi: dove un percorso a piedi attraversa un muro si passa
vie = ras([LineString(l).buffer(1.0 if c < 2 else 2.0) for w, l, c in strade if w["tags"].get("access") != "private"]).astype(bool)
v = vie & murm & ~edi; col[v] = np.where(sc[v], 2, 0)
np.save(f"{CACHE}/collisioni.npy", col); log("collisioni", np.bincount(col.ravel()))
# ---- grafo e nomi
nomi, ni = [], {}; nod, nk = {}, []
def nodo(i, p):
    if i not in nod: nod[i] = len(nk); nk.append(p)
    return nod[i]
vieo = []
for w, l, c in strade:
    t = w["tags"]
    if l[:, 0].max() < VX0 or l[:, 0].min() > VX1 or l[:, 1].max() < VN0 or l[:, 1].min() > VN1: continue
    nm = t.get("name", ""); 
    if nm not in ni: ni[nm] = len(nomi); nomi.append(nm)
    scala = t["highway"] == "steps"; ow = 1 if t.get("oneway") in ("yes", "true", "1") or t.get("junction") == "roundabout" else (-1 if t.get("oneway") == "-1" else 0)
    bici = 0 if scala or t.get("bicycle") == "no" else (1 if t.get("bicycle") == "dismount" else (2 if c >= 1 or t.get("bicycle") in ("yes", "designated", "permissive") or t["highway"] == "cycleway" else 1))
    auto = 1 if c >= 2 and t.get("motor_vehicle") not in ("no", "private") and t.get("access") not in ("private", "no") and t["highway"] != "track" else 0
    vieo.append([ni[nm], c, bici, auto, ow, 1 if scala else 0, 1 if t.get("bridge") else 0, [nodo(a, (round(float(p[0]), 1), round(float(p[1]), 1))) for a, p in zip(w["nodes"], l)], w["id"]])
json.dump(dict(nomi=nomi, nodi=nk, vie=vieo), open(f"{CACHE}/grafo.json", "w"), ensure_ascii=False)
log("grafo", len(vieo), "vie", len(nk), "nodi")
pickle.dump(dict(muri=muri, blocca=blocca, scale=[(l, w["tags"]) for w, l, c in strade if w["tags"]["highway"] == "steps"]), open(f"{CACHE}/muri.pkl", "wb"))
