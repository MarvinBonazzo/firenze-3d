# Ultimo passo: indici dei tasselli, collisioni compresse, parapetti. Va rilanciato dopo ogni modifica ai dati.
import json, pickle, os, numpy as np
from comune import CACHE, PUB
from pacco import scrivi
ind = {k: json.load(open(f'{CACHE}/indice_{k}.json')) for k in 'vl'}
ind['v'] = [t for t in ind['v'] if os.path.exists(f'{PUB}/v_{t[0]}_{t[1]}.fz')]
ind['l'] = [t for t in ind['l'] if os.path.exists(f'{PUB}/l_{t[0]}_{t[1]}.fz')]
p = f'{CACHE}/monumenti.json'
q = f'{CACHE}/indice_w.json'; ind['w'] = json.load(open(q)) if os.path.exists(q) else []
ind['m'] = json.load(open(p)) if os.path.exists(p) else []
json.dump(ind, open(f'{PUB}/indice.json', 'w'), separators=(',', ':'))
c = np.load(f'{CACHE}/collisioni.npy').astype(np.uint8)
print('collisioni', c.shape, np.bincount(c.ravel()))
# correzioni dei monumenti: portici percorribili, colonne e statue piene
from rasterio import features; from rasterio.transform import from_origin; from shapely.geometry import Polygon
import pickle; from comune import VX0, VN1
X = pickle.load(open(f'{CACHE}/collisioni_extra.pkl', 'rb')); H2, W2 = c.shape
ras = lambda P, t=False: features.rasterize([(Polygon(p).buffer(0), 1) for p in P], (H2, W2), transform=from_origin(VX0, VN1, .5, .5), all_touched=t).astype(bool)
lib = [q[2] if len(q) == 3 and isinstance(q[1], str) else q for q in X['libero']]; b = ras(X['blocco']); c[b] = 1; m = ras(lib); c[m & (c == 1) & ~ras([q for q in X['blocco']])] = 0
for q in X['libero']:
    if len(q) == 3 and isinstance(q[1], str): c[ras([q[2]])] = 0
h, w = c.shape; c = c.reshape(h, w // 4, 4); q = c[..., 0] | c[..., 1] << 2 | c[..., 2] << 4 | c[..., 3] << 6
scrivi(f'{PUB}/collisioni.fz', {'c': q.astype(np.uint8)}, {'w': w, 'h': h})
# superfici calpestabili sopra il terreno (ponti, pedane), ritagliate in riquadri
from scipy import ndimage as ndi
D = np.load(f'{CACHE}/alti.npz')['h']; L, k = ndi.label(D > 0, np.ones((3, 3))); A, M = {}, []
for i, s in enumerate(ndi.find_objects(L)):
    z = np.where(L[s] == i + 1, D[s], 0); A[f'z{i}'] = (np.round(z * 50).astype(np.uint16), 'dds'); M.append([VX0 + s[1].start, VN1 - s[0].start, z.shape[1], z.shape[0]])
scrivi(f'{PUB}/impalcati.fz', A, {'r': M}); print(len(M), 'impalcati')
print({n: os.path.getsize(f'{PUB}/{n}') for n in ('indice.json', 'collisioni.fz')})
