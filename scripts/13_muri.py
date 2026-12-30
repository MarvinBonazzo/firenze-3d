"""Muri, spallette, argini, scalinate a gradini e comignoli in tasselli da 512 m. Scrive public/d/w_*.fz e in cache indice_w.json"""
import pickle, json, time, glob, os, math
from comune import *
from modello import *
from pacco import scrivi
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree
from scipy import ndimage as ndi
t0 = time.time(); ter = T5.Terreno(); D = pickle.load(open(f"{CACHE}/muri.pkl", "rb")); LAT = 512; T = {}; _U = json.load(open(f"{CACHE}/impronte.json"))["Uffizi"][0]
VUOTE = Polygon(PIAZZA_SMN)          # qui muretti e avelli sono fatti a mano
TG = STRtree(T5.TAGLI + [LineString([(658.6, -1144.2), (665.6, -1120.4), (669.6, -1106.8), (677.4, -1077.6), (742, -1090), (742.3, -1083.6), (771.9, -1089.4), (771.4, -1097), (834.2, -1109.4)]).buffer(6.5), Polygon([_U[k] for k in (17, 20, 22, 24)]).convex_hull.buffer(7), Polygon([(-191, -527), (-100, -572), (-97, -563), (-91, -566), (-100, -581), (-193, -534)]), LineString([(-238, -640), (-245, -658)]).buffer(4)]); acqua = cache("terreno")["acqua"]
def tas(x, n):
    k = (int((x - VX0) // LAT), int((VN1 - n) // LAT))
    if k not in T: M = Mo(f"w{k}", VX0 + (k[0] + .5) * LAT, VN1 - (k[1] + .5) * LAT, 0); M.k = .02; T[k] = M
    return T[k]
dentro = lambda x, n: VX0 + 4 < x < VX1 - 4 and VN0 + 4 < n < VN1 - 4
bagn = lambda x, n: acqua[max(int(VN1 - n) - 5, 0):int(VN1 - n) + 6, max(int(x - VX0) - 5, 0):int(x - VX0) + 6].any()
from scalini import terreno_netto, spallette
TN, _ = terreno_netto(); HI, LO = ndi.maximum_filter(TN, 5), ndi.minimum_filter(TN, 5); pix = lambda A, V: A[np.clip((VN1 - V[:, 1]).astype(int), 0, VH - 1), np.clip((V[:, 0] - VX0).astype(int), 0, VW - 1)]; nz = 0; nm = nr_ = 0
STR = ndi.percentile_filter(TN, 85, 9); SPAL, DAC = spallette(TN, acqua)
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
SP_ = []; CASE = [s_[2] for o_ in pickle.load(open(f"{CACHE}/isolati.pkl", "rb")) for s_ in o_["sag"] if s_[1]["building"] != "roof"]; TC = STRtree(CASE); tolti = 0
def fitto(L, *Z, passo=2.5):
    """aggiunge vertici ai lati lunghi: il muro segue il terreno invece di restare teso da un capo all'altro"""
    o, z = [], [[] for _ in Z]
    for i in range(len(L)):
        j = (i + 1) % len(L); k = max(1, int(math.ceil(lung(L[i], L[j]) / passo)))
        for h in range(k):
            t = h / k; o.append(L[i] * (1 - t) + L[j] * t)
            for q, A in zip(z, Z): q.append(A[i] * (1 - t) + A[j] * t)
    return np.array(o), *[np.array(q) for q in z]
_pm = [Polygon(np.asarray(L, float)[:, :2]).buffer(0) for L, *_ in D["muri"]]; _tm = STRtree(_pm); GR = list(range(len(_pm)))
def _capo(i):
    while GR[i] != i: GR[i] = GR[GR[i]]; i = GR[i]
    return i
for _i, _p in enumerate(_pm):
    for _j in _tm.query(_p, predicate="dwithin", distance=.35):
        if _j > _i: GR[_capo(int(_j))] = _capo(_i)
def pezzi_muro():
    """i muri rilevati a volte attraversano le case o corrono sulla loro facciata, alti come il tetto: si tiene solo cio' che sta fuori"""
    global tolti
    for q, (L, top, bot, tipo, fori) in enumerate(D["muri"]):
        L = np.asarray(L, float); top = np.asarray(top, float); bot = np.asarray(bot, float); L, top, bot = L[:-1, :2], top[:-1], bot[:-1]
        if len(L) < 3: continue
        P = Polygon(L); k = TC.query(P, predicate="dwithin", distance=.5) if P.is_valid else []
        if not len(k): yield q, L, top, bot, tipo, fori; continue
        B = unary_union([CASE[i] for i in k]); E = P.difference(B.buffer(.02)); st = E.intersection(B.buffer(.5)); lungo_ = [g for g in getattr(st, "geoms", [st]) if g.geom_type == "Polygon" and g.area > .6]          # striscia stesa sulla facciata
        if lungo_: E = E.difference(unary_union(lungo_).buffer(.03))
        anello = LineString(np.vstack([L, L[:1]])); sv = np.r_[0, np.cumsum(np.hypot(*(np.roll(L, -1, 0) - L).T))]; lontano = np.array([B.distance(Point(p)) > 1.5 for p in L]); g_ = ter(L[:, 0], L[:, 1]); rif = float(np.percentile((top - g_)[lontano], 80)) if lontano.any() else 2.2; tolti += 1
        for g in getattr(E, "geoms", [E]):
            if g.geom_type != "Polygon" or g.area < .25: continue
            V = np.array(g.exterior.coords)[:-1]; s_ = np.array([anello.project(Point(p)) for p in V]); t2, b2 = np.interp(s_, sv, np.r_[top, top[0]]), np.interp(s_, sv, np.r_[bot, bot[0]]); vic = np.array([B.distance(Point(p)) < 1.5 for p in V]); gv = ter(V[:, 0], V[:, 1]); t2 = np.where(vic, np.minimum(t2, gv + max(rif, .5)), t2); b2 = np.minimum(b2, gv)
            yield q, V, t2, b2, tipo, [np.array(h.coords) for h in g.interiors]
for q, L, top, bot, tipo, fori in pezzi_muro():
    if len(L) < 3 or not all(dentro(*p) for p in L): continue
    P = Polygon(L); c = P.representative_point()
    if VUOTE.contains(c) or P.intersection(VUOTE).area > .5 * P.area: continue
    if len(TG.query(c, predicate="within")) or any(P.intersection(TG.geometries[k]).area > .35 * P.area for k in TG.query(P)): continue
    if not P.exterior.is_ccw: L, top, bot = L[::-1], top[::-1], bot[::-1]
    # spallette dell'Arno: sottili, con la strada da una parte e il salto dall'altra. Il rilievo a volte le gonfia: in realta' arrivano alla vita
    spal = q in SPAL; L, top, bot = fitto(L, top, bot)
    if spal: st = pix(STR, L); top = np.clip(top, st + .9, st + 1.1)
    M = tas(c.x, c.y); g = ter(L[:, 0], L[:, 1]); fiume = any(bagn(*p) for p in L[:: max(1, len(L) // 6)]); alt = top.max() - bot.min(); lun = P.length / 2
    m, M.w = (CONCI, 0) if fiume or tipo == "muri_sostegno" and _capo(q) % 3 else ((INTON, [7, 9, 3, 14][_capo(q) % 4]) if alt > 1.9 and top.max() < 62 and _capo(q) % 5 < 3 else (PIETRA, 0)); M.base = float(bot.min()); u = 0
    gi = np.min([ter(np.clip(L[:, 0] + r * np.cos(h), VX0 + 2, VX1 - 2), np.clip(L[:, 1] + r * np.sin(h), VN0 + 2, VN1 - 2)) for r in (3, 6, 9) for h in np.linspace(0, 2 * np.pi, 8, endpoint=False)], 0)      # il piede scende fin sotto il terreno piu' basso li' intorno
    b = np.minimum(np.minimum(bot, g) - .6, gi - .3); tp = np.maximum(top, g + .35) if not fiume else top
    for i in range(len(L)):
        j = (i + 1) % len(L); l = lung(L[i], L[j])
        if l < .05: continue
        z0, z1 = b[i], b[j]; k = max(1, int(l / 12)); a_, b_ = L[i], L[j]
        M.quad([*a_, z0], [*b_, z1], [*b_, tp[j]], [*a_, tp[i]], m, U=[[u, z0 - M.base], [u + l, z1 - M.base], [u + l, tp[j] - M.base], [u, tp[i] - M.base]]); u = (u + l) % 200
    hs = [np.asarray(h, float)[:, :2] for h in fori if len(h) > 3]; R = [L] + hs; V = np.concatenate(R); I = earcut.triangulate_float64(V, np.cumsum([len(r) for r in R]).astype(np.uint32))
    if len(I): zz = np.concatenate([tp] + [np.full(len(h), tp.mean()) for h in hs]); M.tri(np.c_[V, zz], V - np.floor(V.min(0) / 200) * 200, SERENA if alt < 6 or fiume else m, I, np.array([0, 0, 1.]))
    nm += 1
    if spal: SP_.append(P.buffer(.12, join_style=2))
    # scarpa: uno zoccolo sporgente copre il punto dove il terreno sale da un livello all'altro
    Z_ = P.buffer(.62, join_style=2, mitre_limit=1.5).simplify(.08)
    if Z_.geom_type != "Polygon": continue
    V = np.array(Z_.exterior.segmentize(3.0).coords)[:-1]; V = V if Polygon(V).exterior.is_ccw else V[::-1]; hi, lo = pix(HI, V), pix(LO, V)
    if (hi - lo).max() < .8: continue
    zt = np.where(hi - lo > .7, np.minimum(hi + .04, np.interp(np.arange(len(V)), np.arange(len(V)), hi + .04)), lo - .4); zt = np.minimum(zt, top.max() + .02); zb = lo - .8; u = 0; su = (hi - lo > .7) & ~(spal & (pix(TN, V) > hi - .6))      # solo dove c'e' davvero lo scalino, a entrambi i capi: altrimenti spunterebbero schegge oblique
    for i in range(len(V)):
        j = (i + 1) % len(V); l = lung(V[i], V[j])
        if l < .05 or not (su[i] and su[j]): u += l; continue
        M.quad([*V[i], zb[i]], [*V[j], zb[j]], [*V[j], zt[j]], [*V[i], zt[i]], m, U=[[u, zb[i] - M.base], [u + l, zb[j] - M.base], [u + l, zt[j] - M.base], [u, zt[i] - M.base]]); u = (u + l) % 200
        e_ = V[j] - V[i]; r_ = np.array([-e_[1], e_[0]]) / l * .8; M.quad([*V[i], zt[i]], [*V[j], zt[j]], [*(V[j] + r_), zt[j]], [*(V[i] + r_), zt[i]], m, U=[[u, 0], [u + l, 0], [u + l, .8], [u, .8]], N=np.array([0, 0, 1.]))
    nz += 1
# marciapiede in pietra dal lato della strada: i parapetti che si toccano fanno un pezzo solo, cosi' agli angoli non resta un buco
from shapely.ops import unary_union
_un = unary_union(SP_)
for P in getattr(_un, "geoms", [_un]):
    P = P.buffer(-.12, join_style=2); P = max(P.geoms, key=lambda g_: g_.area) if hasattr(P, "geoms") else P; P = orient(P.simplify(.12)); V = np.array(P.exterior.segmentize(1.5).coords)[:-1]
    if len(V) < 4: continue
    e = np.roll(V, -1, 0) - V; nl = np.c_[e[:, 1], -e[:, 0]] / np.maximum(np.hypot(*e.T), 1e-6)[:, None]; pv = np.roll(nl, 1, 0); nv = nl + pv; nv = nv / np.maximum((nv * nl).sum(1), .7)[:, None]; fuo = lambda r: V + nv * r          # spigoli a filo
    zs = pix(STR, V); alto = (pix(TN, fuo(2.2)) > zs - .5) & (pix(TN, fuo(3.4)) > zs - .7); K_ = 9; zs = np.convolve(np.pad(zs, K_ // 2, mode="wrap"), np.ones(K_) / K_, "valid") + .09; o_ = fuo(1.35); u = 0
    for i in range(len(V)):
        j = (i + 1) % len(V); l = lung(V[i], V[j])
        if not (alto[i] and alto[j]) or l < .05 or (o_[j] - o_[i]) @ (V[j] - V[i]) <= 0: continue
        M = tas(*V[i]); M.w = 0; M.quad([*V[i], zs[i]], [*o_[i], zs[i]], [*o_[j], zs[j]], [*V[j], zs[j]], LASTRE, U=[[u, 0], [u, 1.35], [u + l, 1.35], [u + l, 0]], N=np.array([0, 0, 1.])); M.quad([*o_[i], zs[i] - .5], [*o_[j], zs[j] - .5], [*o_[j], zs[j]], [*o_[i], zs[i]], SERENA); u = (u + l) % 200; nr_ += l
print("muri rifilati sulle case", tolti, "scarpe", nz, "marciapiedi", round(nr_), "m")
# scalinate: ogni gradino segue il profilo del terreno
ng = 0; ED = STRtree([p for p in T5.TAGLI])
for ln, tg in D["scale"]:
    ln = np.asarray(ln, float)
    if len(ln) < 2 or not all(dentro(*p) for p in ln): continue
    S = LineString(ln); lt = S.length
    if lt < 1.2 or tg.get("tunnel") or str(tg.get("layer", "0")).startswith("-") or tg.get("indoor"): continue
    try: w = float(str(tg.get("width", "")).replace("m", "").replace(",", "."))
    except ValueError: w = 3.0 if lt > 12 else 2.4
    w = min(max(w, 1.2), 9); s = np.linspace(0, lt, max(int(lt / .5), 3)); pt = np.array([S.interpolate(k).coords[0] for k in s]); z = ter(pt[:, 0], pt[:, 1]); z = np.convolve(np.pad(z, 2, mode="edge"), np.ones(5) / 5, "valid"); dz = abs(z[-1] - z[0])
    if dz < .3: continue
    if z[-1] < z[0]: pt, z = pt[::-1], z[::-1]
    z = np.maximum.accumulate(z); n = max(int(round(dz / .165)), 2); M = tas(*pt[len(pt) // 2]); M.base = float(z[0]); M.w = 0
    lv = z[0] + (np.arange(n + 1)) * dz / n; so = np.interp(lv, z + np.arange(len(z)) * 1e-6, s)
    for k in range(n):
        s0, s1 = so[k], so[k + 1]
        if s1 - s0 < .02: continue
        a = np.array([np.interp(s0, s, pt[:, i]) for i in (0, 1)]); b = np.array([np.interp(s1, s, pt[:, i]) for i in (0, 1)]); e = b - a; l = np.hypot(*e)
        if l < .02: continue
        r = np.array([e[1], -e[0]]) / l * w / 2; h = lv[k + 1] + .03; A, B, C, E = a + r, b + r, b - r, a - r
        M.quad([*E, h - .32], [*A, h - .32], [*A, h], [*E, h], SERENA, N=np.array([-e[0] / l, -e[1] / l, 0]), det=True); M.quad([*A, h], [*B, h], [*C, h], [*E, h], LASTRE, U=[[0, s0], [w, s0], [w, s1], [0, s1]], N=np.array([0, 0, 1.]), det=True)
        for p, q_, sg in ((A, B, 1), (C, E, -1)): M.quad([*p, h - .8], [*q_, h - .8], [*q_, h], [*p, h], SERENA, det=True)
    ng += n
# comignoli rilevati dal LiDAR
nc = 0; occ = set()
for o in pickle.load(open(f"{CACHE}/isolati.pkl", "rb")):
    for x, n, z, h, ar in (o.get("cam") or []):
        if not (.8 < h < 2.4 and ar <= 5) or not dentro(x, n) or T5.seme(int(x * 4), int(n * 4)) % 100 > 15: continue
        k = (int(x / 5), int(n / 5))
        if k in occ or len(TG.query(Point(x, n), predicate="within")): continue
        occ.add(k); sd = T5.seme(int(x * 4), int(n * 4)); M = tas(x, n); an = float(np.degrees(o.get("ang", 0) or 0)) + (sd >> 8) % 12; M.w = [3, 7, 9, 5, 13][sd % 5]; M.base = z - 1; l, p = .55 + (sd >> 4) % 5 * .12, .5
        zt = z + min(h, 1.7) * .75; M.scatola((x, n), an, l, p, z - .9, zt, INTON if sd % 4 else MATTONE, det=True); M.scatola((x, n), an, l + .24, p + .24, zt, zt + .1, COPPI, det=True); nc += 1
        if sd % 3 == 0: M.scatola((x, n), an, l * .7, p * .7, zt + .1, zt + .38, MATTONE, det=True); M.scatola((x, n), an, l + .1, p + .1, zt + .38, zt + .46, COPPI, det=True)
for f in glob.glob(f"{PUB}/w_*.fz"): os.remove(f)
idx = []; tot = 0
for (i, j), M in sorted(T.items()):
    if not M.I and not M.D: continue
    if not M.I: M.I, M.D = [np.zeros(0, np.int64)], M.D
    a = M.array(); b = scrivi(f"{PUB}/w_{i}_{j}.fz", {x: (a[x], "ds" if x in "pui" else "d") for x in a}, {"c": [M.cx, M.cn], "k": M.k, "b": M.base}); idx.append((i, j, M.cx, M.cn, b)); tot += b
json.dump(idx, open(f"{CACHE}/indice_w.json", "w")); print("muri", nm, "gradini", ng, "comignoli", nc, "tasselli", len(idx), round(tot / 1e6, 2), "MB", round(time.time() - t0, 1), "s")
