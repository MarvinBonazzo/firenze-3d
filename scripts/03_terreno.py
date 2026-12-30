"""Terreno: vicino 1 m (LiDAR 2023), medio 16 m (LiDAR + Copernicus), lontano 96 m (Copernicus). Scava l'alveo dell'Arno."""
from comune import *
from pacco import scrivi
from scipy import ndimage as ndi
from rasterio import features
from rasterio.transform import from_origin, Affine
from shapely.geometry import Polygon, LineString, shape
from shapely.ops import unary_union, polygonize
import shapefile, sys
LIV = (45.82, 41.60, 36.82)     # quota dell'acqua: monte San Niccolo', centro, valle Santa Rosa
def poligoni(e):
    if e["type"] == "way":
        g = e["geometry"]; x, n = da_lonlat([p["lon"] for p in g], [p["lat"] for p in g]); return [Polygon(np.c_[x, n]).buffer(0)] if len(x) > 3 else []
    out, inn = [], []
    for m in e["members"]:
        if not m.get("geometry"): continue
        x, n = da_lonlat([p["lon"] for p in m["geometry"]], [p["lat"] for p in m["geometry"]])
        if len(x) > 1: (inn if m.get("role") == "inner" else out).append(LineString(np.c_[x, n]))
    f = lambda L: unary_union(list(polygonize(unary_union(L)))) if L else Polygon()
    return [f(out).difference(f(inn))]
def fiume():
    A = [e for e in osm("acqua") if e["id"] in (307416178, 308015774, 16358887)]
    return unary_union([p for e in A for p in poligoni(e)])
PESC_N = [(848, -862), (990, -787)]; PESC_R = [(-969, -330), (-863, -130)]
def livello(x, n):
    """0 monte, 1 centro, 2 valle"""
    s = lambda a, b: (b[0]-a[0])*(n-a[1]) - (b[1]-a[1])*(x-a[0])
    r = np.ones(np.shape(x), int); r = np.where(s(*PESC_N) < 0, 0, r); r = np.where(s(*PESC_R) > 0, 2, r); return r
def specchi(t, F):
    # superficie dell'acqua: tre specchi a quote diverse, divisi dalle pescaie
    import mapbox_earcut as ec
    from shapely.geometry import box
    def dirotto(l, L=600):
        (x0, y0), (x1, y1) = l; d = np.hypot(x1 - x0, y1 - y0); u, v = (x1 - x0) / d, (y1 - y0) / d; return (x0 - u * L, y0 - v * L), (x1 + u * L, y1 + v * L)
    a, b = dirotto(PESC_N); c_, d_ = dirotto(PESC_R); est = Polygon([a, b, (20000, b[1]), (20000, a[1])]); ovest = Polygon([c_, d_, (-20000, d_[1]), (-20000, c_[1])])
    G_ = F.buffer(.8).union(F.buffer(14).intersection(box(VX0 + 3, VN0 + 3, VX1 - 3, VN1 - 3)));      # un po' oltre la riva: la terra piu' alta la copre, cosi' il bordo dell'acqua e' quello vero
    parti = [(G_.intersection(est), LIV[0]), (G_.difference(est).difference(ovest), LIV[1]), (G_.intersection(ovest), LIV[2])]; VV, II, off = [], [], 0
    altre = [e for e in osm("acqua") if e.get("tags", {}).get("natural") == "water" and e["id"] not in (307416178, 308015774, 16358887)]
    for e in altre:
        for p in poligoni(e):
            if p.is_empty or p.area < 25 or abs(p.centroid.x) > 7500 or abs(p.centroid.y) > 7500: continue
            r = p.representative_point(); vic = VX0 < r.x < VX1 and VN0 < r.y < VN1
            if vic: parti.append((p, float(np.percentile(t[max(0, int(VN1 - p.bounds[3])):int(VN1 - p.bounds[1]) + 1, max(0, int(p.bounds[0] - VX0)):int(p.bounds[2] - VX0) + 1], 15)) + .12))
    for P_, z in parti:
        for g in getattr(P_, "geoms", [P_]):
            if g.geom_type != "Polygon" or g.area < 8: continue
            R_ = [np.array(g.exterior.simplify(.3).coords)[:-1]] + [np.array(i.coords)[:-1] for i in g.interiors]; V_ = np.concatenate(R_); I_ = ec.triangulate_float64(V_, np.cumsum([len(r) for r in R_]).astype(np.uint32))
            VV.append(np.c_[V_[:, 0], np.full(len(V_), z), -V_[:, 1]]); II.append(np.asarray(I_, np.uint32) + off); off += len(V_)
    scrivi(f"{PUB}/acqua.fz", {"p": np.concatenate(VV).astype(np.float32), "i": np.concatenate(II)})
if __name__ == "__main__":
    if sys.argv[1:] == ["acqua"]: specchi(cache("terreno")["dtm"], fiume()); sys.exit()      # rifa' solo lo specchio dell'acqua
    dtm = mosaico("dtm", VX0, VX1, VN0, VN1); dsm = mosaico("dsm", VX0, VX1, VN0, VN1)
    F = fiume(); T = from_origin(VX0, VN1, 1, 1)
    m = features.rasterize([(F, 1)], (VH, VW), transform=T, all_touched=True).astype(bool)
    xs, ns = np.meshgrid(np.arange(VW) + VX0 + .5, VN1 - np.arange(VH) - .5)
    lv = np.array(LIV)[livello(xs, ns)]
    ponti = []
    r = shapefile.Reader(f"{DATI}/comune/ponti/pont_se.shp", encoding="latin1")
    for s in r.shapes():
        x, n = da_gauss(*np.array(s.points).T); ponti.append(Polygon(np.c_[x, n]).buffer(1.5))
    pm = features.rasterize([(p, 1) for p in ponti if p.intersects(F)], (VH, VW), transform=T, all_touched=True).astype(bool)
    soglia = np.where((livello(xs, ns) == 1) & (xs > 180), 1.25, .35)      # qui il LiDAR interpola fra le rive
    acqua = m & ((dtm < lv + soglia) | pm)
    acqua = ndi.binary_closing(acqua, iterations=2) & m; acqua = ndi.binary_opening(acqua, iterations=1)
    t = dtm.copy(); t[acqua] = lv[acqua] - 1.6
    # rive basse: il gradino del raster diventa una sponda morbida (dove c'e' un muro d'argine resta netto)
    k = ndi.distance_transform_edt(acqua) + ndi.distance_transform_edt(~acqua) <= 5; basso = ndi.maximum_filter(np.where(acqua, -99, dtm), 7) < lv + 3.2
    sf = np.minimum(ndi.gaussian_filter(ndi.gaussian_filter(acqua.astype(np.float32), 1.6) * 0 + t, 1.7), t + 9); w = ndi.gaussian_filter((k & basso).astype(np.float32), 1.0); t = t * (1 - w) + sf * w
    salva_cache("terreno", dtm=t, acqua=acqua, liv=lv.astype(np.float32), m=m)
    # medio
    R = 8192; P = 16; K = 2 * R // P
    big = np.full((K, K), np.nan, np.float32)
    for i in range(0, K, 64):
        for j in range(0, K, 64):
            a = mosaico("dtm", -R + j * P, -R + (j + 64) * P, R - (i + 64) * P, R - i * P)
            if np.isnan(a).all(): continue
            b = a.reshape(64, P, 64, P); cnt = (~np.isnan(b)).sum((1, 3))
            with np.errstate(all="ignore"):
                import warnings; warnings.simplefilter("ignore"); v = np.nanmean(b, (1, 3))
            big[i:i + 64, j:j + 64] = np.where(cnt > 100, v, np.nan)
    from pyproj import Transformer
    inv = Transformer.from_crs(25832, 4326, always_xy=True)
    cop = [(np.load(f"{CACHE}/cop_{e}.npz")) for e in ("10", "11")]
    A = np.concatenate([cop[0]["a"], cop[1]["a"]], 1); t0 = cop[0]["t"]
    def cope(x, n):
        lo, la = inv.transform(x + E0, n + N0)
        c = (np.asarray(lo) - t0[2]) / t0[0] - .5; r = (np.asarray(la) - t0[5]) / t0[4] - .5
        return ndi.map_coordinates(A, [r, c], order=1, mode="nearest")
    gx, gn = np.meshgrid(-R + (np.arange(K) + .5) * P, R - (np.arange(K) + .5) * P)
    c = ndi.gaussian_filter(cope(gx, gn), 1)
    buco = np.isnan(big); d = ndi.distance_transform_edt(~buco)     # sfuma verso Copernicus sul confine
    diff = np.where(buco, 0, np.nan_to_num(big) - c); idx = ndi.distance_transform_edt(buco, return_indices=True)
    off = diff[idx[1][0], idx[1][1]] * np.exp(-idx[0] / 12)
    med = np.where(buco, c + off, np.nan_to_num(big))
    fm = features.rasterize([(F, 1)], (K, K), transform=from_origin(-R, R, P, P)).astype(bool)
    med[fm] = np.minimum(med[fm], np.array(LIV)[livello(gx, gn)][fm] - 1.2)
    # lontano
    RL = 24576; KL = 512; PL = 2 * RL // KL
    lx, ln = np.meshgrid(-RL + (np.arange(KL) + .5) * PL, RL - (np.arange(KL) + .5) * PL)
    lon = ndi.gaussian_filter(cope(lx, ln), .5)
    salva_cache("medio", med=med, lon=lon)
    specchi(t, F)
    q = lambda a, s: np.clip(np.round(a / s), 0, 65535).astype(np.uint16)
    n1 = scrivi(f"{PUB}/terreno.fz", {"h": (q(t, .05), "dds")}, {"x0": VX0, "n1": VN1, "w": VW, "h": VH, "p": 1, "s": .05, "liv": LIV})
    n2 = scrivi(f"{PUB}/orizzonte.fz", {"med": (q(med, .1), "dds"), "lon": (q(lon, .1), "dds")}, {"R": R, "RL": RL, "s": .1})
    print("terreno", n1 / 1e6, "MB; orizzonte", n2 / 1e6, "MB; acqua", acqua.sum(), "m2; quote lontane", lon.min(), lon.max())
