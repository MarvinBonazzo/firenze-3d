"""Tetti veri dal LiDAR: per ogni isolato segmenta il DSM a 0,5 m in falde piane,
poi le ritaglia sulle sagome OpenStreetMap. Risultato in dati/cache/isolati.pkl"""
from comune import *
import sys, pickle, time, warnings
from numba import njit
from multiprocessing import Pool
from scipy import ndimage as ndi
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union, polygonize
from shapely import STRtree, prepare, contains_xy, make_valid, set_precision
from rasterio import features
from rasterio.transform import from_origin
warnings.filterwarnings("ignore")

# Corridoio Vasariano e i suoi cavalcavia: in OSM sono blocchi pieni appoggiati su strade e ponte; li modella 11_monumenti.py
FUORI = {21744598, 21744599, 21744600, 21744601, 1394832044, 1570365121, 2302811}
def sagome(files):
    """[(id, tags, Polygon)] da OSM"""
    out, visti = [], set()
    for f in files:
        try: E = osm(f)
        except FileNotFoundError: print("manca", f); continue
        for e in E:
            t = e.get("tags", {})
            if "building" not in t or (e["type"], e["id"]) in visti or e["id"] in FUORI: continue
            visti.add((e["type"], e["id"]))
            if t.get("location") == "underground" or t["building"] in ("no", "roof") and t.get("layer", "0") < "0": continue
            if e["type"] == "way":
                g = e["geometry"]
                if len(g) < 4: continue
                p = Polygon(np.c_[da_lonlat([q["lon"] for q in g], [q["lat"] for q in g])])
            else:
                o, i = [], []
                for m in e["members"]:
                    if m.get("geometry") and len(m["geometry"]) > 1:
                        (i if m.get("role") == "inner" else o).append(LineString(np.c_[da_lonlat([q["lon"] for q in m["geometry"]], [q["lat"] for q in m["geometry"]])]))
                if not o: continue
                p = unary_union(list(polygonize(unary_union(o))))
                if i: p = p.difference(unary_union(list(polygonize(unary_union(i)))))
            p = make_valid(p)
            for q in getattr(p, "geoms", [p]):
                if q.geom_type == "Polygon" and q.area > 4: out.append((e["id"], t, q))
    return out

@njit(cache=True)
def cresci(h, ok, gx, gy, res, tol, tolg, amin):
    """Crescita di regioni piane. lab: 0 = nessuna."""
    H, W = h.shape; lab = np.zeros((H, W), np.int32); piani = [(0.0, 0.0, 0.0)]
    ordine = np.argsort(res.ravel()); qx = np.empty(H * W, np.int32); qy = np.empty(H * W, np.int32); n = 0
    for k in ordine:
        y, x = k // W, k % W
        if res[y, x] > .12: break
        if lab[y, x] or not ok[y, x]: continue
        n += 1; a, b = gx[y, x], gy[y, x]; c = h[y, x] - a * x - b * y
        qx[0] = x; qy[0] = y; i, j = 0, 1; lab[y, x] = n
        s = np.zeros(9); prox = 12
        while i < j:
            x, y = qx[i], qy[i]; i += 1; z = h[y, x]
            s[0] += 1; s[1] += x; s[2] += y; s[3] += z; s[4] += x * x; s[5] += x * y; s[6] += y * y; s[7] += x * z; s[8] += y * z
            if s[0] >= prox:
                prox = int(s[0] * 1.5) + 1; m = s[0]; mx, my, mz = s[1] / m, s[2] / m, s[3] / m
                xx = s[4] / m - mx * mx; xy = s[5] / m - mx * my; yy = s[6] / m - my * my; xz = s[7] / m - mx * mz; yz = s[8] / m - my * mz
                d = xx * yy - xy * xy
                if d > 1e-3: a = (xz * yy - yz * xy) / d; b = (yz * xx - xz * xy) / d; c = mz - a * mx - b * my
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                u, v = x + dx, y + dy
                if 0 <= u < W and 0 <= v < H and ok[v, u] and not lab[v, u] and abs(h[v, u] - a * u - b * v - c) < tol and (res[v, u] > .12 or (abs(gx[v, u] - a) < tolg and abs(gy[v, u] - b) < tolg)):
                    lab[v, u] = n; qx[j] = u; qy[j] = v; j += 1
        if j < amin:
            for q in range(j): lab[qy[q], qx[q]] = -1
            n -= 1
        else: piani.append((a, b, c))
        # le celle scartate (-1) restano disponibili per la fase di riempimento
    for y in range(H):
        for x in range(W):
            if lab[y, x] < 0: lab[y, x] = 0
    return lab, np.array(piani)

@njit(cache=True)
def riempi(lab, h, P, dom, giri, lam):
    """Assegna le celle orfane al vicino col piano piu' adatto, poi liscia i confini (ICM)."""
    H, W = lab.shape
    for g in range(200):
        nuovo = lab.copy(); cambi = 0
        for y in range(H):
            for x in range(W):
                if lab[y, x] or not dom[y, x]: continue
                best, bl = 1e9, 0
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    u, v = x + dx, y + dy
                    if 0 <= u < W and 0 <= v < H and lab[v, u] > 0:
                        l = lab[v, u]; e = abs(P[l, 0] * x + P[l, 1] * y + P[l, 2] - h[y, x])
                        if e < best: best, bl = e, l
                if bl: nuovo[y, x] = bl; cambi += 1
        lab = nuovo
        if cambi == 0: break
    for g in range(giri):
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                l0 = lab[y, x]
                if not l0: continue
                v8 = (lab[y, x+1], lab[y, x-1], lab[y+1, x], lab[y-1, x], lab[y+1, x+1], lab[y-1, x-1], lab[y+1, x-1], lab[y-1, x+1])
                diverso = False
                for l in v8:
                    if l != l0: diverso = True
                if not diverso: continue
                best, bl = 1e9, l0
                for l in v8 + (l0,):
                    if l <= 0: continue
                    e = min(abs(P[l, 0] * x + P[l, 1] * y + P[l, 2] - h[y, x]), 1.5)
                    for q in range(8):
                        if v8[q] != l: e += lam if q < 4 else lam * .7
                    if e < best: best, bl = e, l
                lab[y, x] = bl
    return lab

def fondi(lab, P):
    """Unisce falde vicine praticamente complanari."""
    n = len(P); H, W = lab.shape
    pr = []
    for (A, B, dy, dx) in ((lab[:, :-1], lab[:, 1:], 0, .5), (lab[:-1], lab[1:], .5, 0)):
        y, x = np.nonzero((A != B) & (A > 0) & (B > 0)); a, b = A[y, x], B[y, x]
        z = lambda l: P[l, 0] * (x + dx) + P[l, 1] * (y + dy) + P[l, 2]
        pr.append(np.c_[np.minimum(a, b), np.maximum(a, b), np.abs(z(a) - z(b))])
    Q = np.concatenate(pr)
    if not len(Q): return lab
    key = Q[:, 0] * n + Q[:, 1]; u, inv = np.unique(key, return_inverse=True)
    dz = np.bincount(inv, Q[:, 2]) / np.bincount(inv); pad = list(range(n)); cont = np.bincount(lab.ravel(), minlength=n)
    def r(i):
        while pad[i] != i: i = pad[i]
        return i
    for k in np.argsort(dz):
        a, b = int(u[k] // n), int(u[k] % n)
        if dz[k] < .16 and np.hypot(P[a, 0] - P[b, 0], P[a, 1] - P[b, 1]) < .055:
            a, b = r(a), r(b)
            if a != b:
                if cont[a] < cont[b]: a, b = b, a
                pad[b] = a; cont[a] += cont[b]
    return np.array([r(i) for i in range(n)], np.int32)[lab]

def catene(lab, P, tol, tolc):
    """Confini fra regioni come linee semplificate (nodi fissi agli incroci), in pixel."""
    H, W = lab.shape; seg = {}
    adj = {}
    def add(a, b): adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    ys, xs = np.nonzero(lab[:, 1:] != lab[:, :-1])
    for y, x in zip(ys.tolist(), xs.tolist()): add((x + 1, y), (x + 1, y + 1))
    ys, xs = np.nonzero(lab[1:] != lab[:-1])
    for y, x in zip(ys.tolist(), xs.tolist()): add((x, y + 1), (x + 1, y + 1))
    usati, L = set(), []
    def cammina(a, b):
        c = [a, b]; usati.add((a, b)); usati.add((b, a))
        while len(adj[b]) == 2:
            n = adj[b][0] if adj[b][0] != a else adj[b][1]
            if (b, n) in usati: break
            usati.add((b, n)); usati.add((n, b)); a, b = b, n; c.append(b)
        return c
    for a in adj:
        if len(adj[a]) != 2:
            for b in adj[a]:
                if (a, b) not in usati: L.append(cammina(a, b))
    for a in adj:
        for b in adj[a]:
            if (a, b) not in usati: L.append(cammina(a, b))
    out = []
    for c in L:
        l = LineString(c); k = len(c) // 2; (xa, ya), (xb, yb) = c[k - 1], c[k]; tt = tol
        l1, l2 = (lab[min(ya, yb), xa - 1], lab[min(ya, yb), xa]) if xa == xb and xa > 0 else (lab[ya - 1, min(xa, xb)], lab[ya, min(xa, xb)]) if ya > 0 else (0, 0)
        if l1 > 0 and l2 > 0:                       # colmi e compluvi (quote continue): linee piu' dritte
            q = np.array(c[::max(1, len(c) // 8)], float) - .5; dz = np.abs((P[l1, 0] - P[l2, 0]) * q[:, 0] + (P[l1, 1] - P[l2, 1]) * q[:, 1] + P[l1, 2] - P[l2, 2])
            if np.median(dz) < .5: tt = tolc
        tol_, tol = tol, tt
        if c[0] == c[-1]:      # anello: due meta' per non farlo collassare
            k = len(c) // 2
            for q in (c[:k + 1], c[k:]):
                if len(q) > 1: out.append(LineString(q).simplify(tol))
        else: out.append(l.simplify(tol))
        tol = tol_
    return out

def isolato(arg):
    """Un isolato: lista di sagome + finestra DSM. Ritorna facce [(poligono esterno coords, fori, piano locale (a,b,c))]"""
    k, polys, passo, par = arg
    U = unary_union([p.buffer(.03, join_style=2) for p in polys]); U = make_valid(U)
    if U.geom_type != "Polygon":
        U = unary_union([g for g in getattr(U, "geoms", [U]) if g.geom_type in ("Polygon", "MultiPolygon")])
    x0, n0, x1, n1 = U.bounds; m = 3
    x0, n0, x1, n1 = np.floor(x0) - m, np.floor(n0) - m, np.ceil(x1) + m, np.ceil(n1) + m
    dsm = mosaico("dsm05" if passo == .5 else "dsm", x0, x1, n0, n1); dtm = mosaico("dtm05" if passo == .5 else "dtm", x0, x1, n0, n1)
    if dsm.size == 0 or np.isnan(dsm).mean() > .3: return k, None, None
    idx = ndi.distance_transform_edt(np.isnan(dsm), return_distances=False, return_indices=True); dsm = dsm[tuple(idx)]
    dtm = np.where(np.isnan(dtm), np.nanmin(dtm) if not np.isnan(dtm).all() else dsm.min(), dtm)
    T = from_origin(x0, n1, passo, passo)
    dentro = features.rasterize([(U, 1)], dsm.shape, transform=T, all_touched=False).astype(bool)
    if dentro.sum() < 6: return k, None, None
    h = ndi.median_filter(dsm, 3)
    # fuori dalla sagoma estende le quote interne: evita che la strada "tiri giu'" il bordo del tetto
    nucleo = ndi.binary_erosion(dentro, iterations=1) if dentro.sum() > 60 else dentro
    if nucleo.sum() < 6: nucleo = dentro
    i2 = ndi.distance_transform_edt(~nucleo, return_distances=False, return_indices=True); he = h[tuple(i2)]
    r = 2 if passo == .5 else 1; n = 2 * r + 1; q = np.arange(-r, r + 1); s2 = n * (q ** 2).sum()
    gx = ndi.convolve(he, np.tile(q, (n, 1))[::-1, ::-1] / s2); gy = ndi.convolve(he, np.tile(q[:, None], (1, n))[::-1, ::-1] / s2)
    mu = ndi.uniform_filter(he, n); v = ndi.uniform_filter(he ** 2, n) - mu ** 2 - (gx ** 2 + gy ** 2) * (q ** 2).mean()
    res = np.sqrt(np.clip(v, 0, None)); res[~nucleo] = 9
    lab, P = cresci(he.astype(np.float64), nucleo, gx.astype(np.float64), gy.astype(np.float64), res.astype(np.float64), par["tol"], par["tolg"] * passo, par["amin"])
    if len(P) < 2:
        z = float(np.median(h[nucleo])); P = np.array([[0, 0, 0], [0, 0, z]]); lab = np.where(nucleo, 1, 0).astype(np.int32)
    dom = ndi.binary_dilation(dentro, iterations=int(2 / passo))
    lab = riempi(lab, he.astype(np.float64), P, dom, par["giri"], par["lam"])
    # unisce regioni minuscole rimaste
    cont = np.bincount(lab.ravel(), minlength=len(P)); picc = np.nonzero((cont < par["amin"]) & (cont > 0))[0]; picc = picc[picc > 0]
    if len(picc) and (cont[1:] >= par["amin"]).any():
        lab2 = np.where(np.isin(lab, picc), 0, lab); lab = riempi(lab2.astype(np.int32), he.astype(np.float64), P, dom, 1, par["lam"])
    lab = fondi(lab, P); cont = np.bincount(lab.ravel(), minlength=len(P))
    # piani in coordinate locali: z = a x + b n + c
    a = P[:, 0] / passo; b = -P[:, 1] / passo; c = P[:, 2] - P[:, 0] * (x0 / passo + .5) + P[:, 1] * (n1 / passo - .5)
    # z(px,py) = P0*px + P1*py + P2 ; px=(x-x0)/passo-.5 ; py=(n1-n)/passo-.5
    c = P[:, 2] + P[:, 0] * (-x0 / passo - .5) + P[:, 1] * (n1 / passo - .5)
    pend = np.hypot(a, b); ripidi = pend > 1.6                       # falde irreali: appiattite sulla mediana
    for l in np.nonzero(ripidi)[0]:
        z = h[(lab == l) & dentro]; a[l] = b[l] = 0; c[l] = np.median(z) if len(z) else c[l]
    L = [LineString(np.c_[x0 + np.array(l.coords)[:, 0] * passo, n1 - np.array(l.coords)[:, 1] * passo]) for l in catene(lab, P, par["semp"] / passo, par["semc"] / passo) if l.length > 0]
    bordo = U.boundary
    N = unary_union([set_precision(bordo, .01)] + [set_precision(l, .01) for l in L])
    prepare(U); F = []
    H_, W_ = lab.shape
    for f in polygonize(N):
        rp = f.representative_point()
        if f.area < .02 or not U.contains(rp): continue
        # etichetta di maggioranza
        x_, n_ = rp.x, rp.y
        if f.area > 1.5:
            bx0, bn0, bx1, bn1 = f.bounds; j0, j1 = int((bx0 - x0) / passo), int((bx1 - x0) / passo) + 1; i0, i1 = int((n1 - bn1) / passo), int((n1 - bn0) / passo) + 1
            sub = lab[max(i0, 0):i1, max(j0, 0):j1]
            X, Y = np.meshgrid(x0 + (np.arange(sub.shape[1]) + max(j0, 0) + .5) * passo, n1 - (np.arange(sub.shape[0]) + max(i0, 0) + .5) * passo)
            mm = contains_xy(f, X, Y); vals = sub[mm]; vals = vals[vals > 0]
            l = np.bincount(vals).argmax() if len(vals) else 0
        else: l = lab[min(max(int((n1 - n_) / passo), 0), H_ - 1), min(max(int((x_ - x0) / passo), 0), W_ - 1)]
        if l == 0: l = cont[1:].argmax() + 1
        F.append((np.round(np.array(f.exterior.coords)[:-1], 2), [np.round(np.array(i.coords)[:-1], 2) for i in f.interiors], (float(a[l]), float(b[l]), float(c[l])), float(f.area)))
    # comignoli e altane: residui positivi piccoli
    zf = P[lab, 0] * np.arange(W_)[None] + P[lab, 1] * np.arange(H_)[:, None] + P[lab, 2]
    cam = []
    if passo == .5:
        rr = (dsm - zf > .7) & (dsm - zf < 3.5) & nucleo; ll, nn = ndi.label(rr)
        if nn:
            ar = np.bincount(ll.ravel()); mx = ndi.maximum(dsm - zf, ll, np.arange(nn + 1)); cm = ndi.center_of_mass(rr, ll, np.arange(1, nn + 1))
            for q_ in range(1, nn + 1):
                if 1 <= ar[q_] <= 14:
                    cy, cx = cm[q_ - 1]; cam.append((round(x0 + (cx + .5) * passo, 2), round(n1 - (cy + .5) * passo, 2), float(zf[int(cy), int(cx)]), float(mx[q_]), int(ar[q_])))
    return k, F, cam

def gruppi(S, tocco=.25):
    """isolati = componenti di sagome che si toccano"""
    g = [s[2] for s in S]; t = STRtree(g); a, b = t.query(g, predicate="dwithin", distance=tocco)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, l = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(g), len(g))), directed=False)
    G = {}
    for i, k in enumerate(l): G.setdefault(int(k), []).append(i)
    return list(G.values())

VIC = dict(tol=.28, tolg=.22, amin=14, giri=6, lam=.22, semp=.7, semc=1.3)      # area dettagliata, DSM 0,5 m
LON = dict(tol=.7, tolg=.4, amin=24, giri=4, lam=.5, semp=2.0, semc=3.0)       # resto della citta', DSM 1 m
def lontani():
    t0 = time.time(); V = box(VX0, VN0, VX1, VN1); files = ["edifici_vicini"] + [f"edifici_{i}{j}" for i in range(6) for j in range(4)]
    S = sagome(files); S = [s for s in S if not V.contains(s[2].representative_point()) and s[2].area > 18]
    G = gruppi(S, .4); print(len(S), "sagome lontane,", len(G), "isolati", round(time.time() - t0, 1), "s", flush=True)
    lavori = [(k, [S[i][2].simplify(.8) for i in g], 1.0, LON) for k, g in enumerate(G)]; lavori.sort(key=lambda l: -len(l[1]))
    with Pool(8) as p: R = p.map(isolato, lavori, chunksize=16)
    out = [dict(sag=[S[i] for i in G[k]], facce=F, cam=None) for k, F, c in R]
    pickle.dump(out, open(f"{CACHE}/isolati_lontani.pkl", "wb"))
    print("facce", sum(len(o["facce"] or []) for o in out), "senza LiDAR", sum(o["facce"] is None for o in out), round(time.time() - t0, 1), "s")
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "lontani": lontani(); sys.exit()
    t0 = time.time(); prova = len(sys.argv) > 1 and sys.argv[1] == "prova"
    S = sagome(["edifici_vicini"]); B = box(VX0, VN0, VX1, VN1)
    S = [s for s in S if B.contains(s[2].representative_point())]
    if prova: x0, x1, n0, n1 = map(float, sys.argv[2:6]); BB = box(x0, n0, x1, n1); S = [s for s in S if BB.intersects(s[2])]
    G = gruppi(S); print(len(S), "sagome,", len(G), "isolati", round(time.time() - t0, 1), "s", flush=True)
    G.sort(key=lambda g: -sum(S[i][2].area for i in g))
    lavori = [(k, [S[i][2] for i in g], .5, VIC) for k, g in enumerate(G)]
    cresci(np.zeros((4, 4)), np.ones((4, 4), bool), np.zeros((4, 4)), np.zeros((4, 4)), np.zeros((4, 4)), .3, .2, 2)
    with Pool(8) as p: R = p.map(isolato, lavori, chunksize=4)
    out = [dict(sag=[S[i] for i in G[k]], facce=F, cam=c) for k, F, c in R]
    pickle.dump(out, open(f"{CACHE}/isolati{'_prova' if prova else ''}.pkl", "wb"))
    print("facce", sum(len(o["facce"] or []) for o in out), "senza LiDAR", sum(o["facce"] is None for o in out), "comignoli", sum(len(o["cam"] or []) for o in out), round(time.time() - t0, 1), "s")
