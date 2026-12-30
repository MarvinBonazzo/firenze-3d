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
# ogni monumento ricorda l'elenco delle foto con cui e' stato costruito: se l'elenco e' cambiato dopo, mostrerebbe la foto di un altro
from comune import DATI
ora = [[p['foto'], p['m'], *map(float, (*p['a'], *p['b'], p['y0'], p['y1']))] for p in json.load(open(f'{DATI}/monumenti_foto.json'))]; fatti = json.load(open(f'{CACHE}/monumenti_piani.json'))
vecchi = [m[0] for m in ind['m'] if fatti.get(m[0]) != ora]; assert not vecchi, f'foto cambiate dopo questi monumenti: {vecchi}. Rilanciare 11_monumenti.py senza argomenti'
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
# carreggiate sui ponti: le correzioni qui sopra le avevano cancellate
from shapely.geometry import LineString; from scipy import ndimage as ndi
G = json.load(open(f'{CACHE}/grafo.json')); nd = np.array(G['nodi']); PZ = ndi.binary_dilation(np.load(f'{CACHE}/alti.npz')['h'] > 0, iterations=22); PZ2 = np.kron(PZ, np.ones((2, 2), bool)); L_ = []
for v in G['vie']:
    if not v[3] or v[1] < 2: continue
    P = nd[v[7]]; i, j = np.clip((VN1 - P[:, 1]).astype(int), 0, PZ.shape[0] - 1), np.clip((P[:, 0] - VX0).astype(int), 0, PZ.shape[1] - 1)
    if PZ[i, j].any(): L_.append(LineString(P).buffer(3.6, cap_style=2))
r_ = features.rasterize([(p, 1) for p in L_], (H2, W2), transform=from_origin(VX0, VN1, .5, .5)).astype(bool); q_ = r_ & PZ2 & (c == 0); c[q_] = 3; print('carreggiata ripristinata sui ponti:', int(q_.sum() / 4), 'm2')
# l'ultima parola spetta ai muri disegnati e a cio' che si raggiunge davvero a piedi
from scalini import terreno_netto; from percorribile import finale
np.save(f'{CACHE}/collisioni_prima.npy', c); T_, SEL_ = terreno_netto(); prima_ = (c != 1).sum() / 4; c, *_ = finale(c, T_, np.load(f'{CACHE}/alti.npz')['h']); print('percorribile', prima_, '->', (c != 1).sum() / 4, 'm2')
h, w = c.shape; c = c.reshape(h, w // 4, 4); q = c[..., 0] | c[..., 1] << 2 | c[..., 2] << 4 | c[..., 3] << 6
scrivi(f'{PUB}/collisioni.fz', {'c': q.astype(np.uint8)}, {'w': w, 'h': h})
# superfici calpestabili sopra il terreno (ponti, pedane), ritagliate in riquadri
from scipy import ndimage as ndi
D = np.load(f'{CACHE}/alti.npz')['h']; L, k = ndi.label(D > 0, np.ones((3, 3))); A, M = {}, []
for i, s in enumerate(ndi.find_objects(L)):
    z = np.where(L[s] == i + 1, D[s], 0); A[f'z{i}'] = (np.round(z * 50).astype(np.uint16), 'dds'); M.append([VX0 + s[1].start, VN1 - s[0].start, z.shape[1], z.shape[0]])
scrivi(f'{PUB}/impalcati.fz', A, {'r': M}); print(len(M), 'impalcati')
print({n: os.path.getsize(f'{PUB}/{n}') for n in ('indice.json', 'collisioni.fz')})
# terreno disegnato, con lo scalino netto ai piedi dei muri
from comune import cache, VW, VH
LIV = (45.82, 41.60, 36.82)      # come in 03_terreno.py
t, sel = T_, SEL_
n = scrivi(f'{PUB}/terreno.fz', {'h': (np.round(t / .05).astype(np.uint16), 'dds')}, {'x0': VX0, 'n1': VN1, 'w': VW, 'h': VH, 'p': 1, 's': .05, 'liv': LIV}); print('terreno', round(n / 1e6, 2), 'MB; celle corrette', int(sel.sum()))
