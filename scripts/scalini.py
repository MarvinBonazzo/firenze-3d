"""Terreno come viene disegnato: vicino ai muri la rampa di traverso, larga tre o quattro metri nel rilievo a maglie di un metro, diventa uno scalino"""
import numpy as np
from scipy import ndimage as ndi
from comune import cache, CACHE, VW, VH
def terreno_netto():
    t = cache("terreno")["dtm"].astype(np.float32).copy(); mur = np.load(f"{CACHE}/suolo_tmp.npz")["murm"].reshape(VH, 2, VW, 2).any((1, 3)); vic = ndi.binary_dilation(mur, iterations=3)
    sel = vic & (ndi.maximum_filter(t, 5) - ndi.minimum_filter(t, 5) > .8)
    for _ in range(3): a, b = ndi.minimum_filter(t, 3), ndi.maximum_filter(t, 3); t = np.where(sel, np.where(t < (a + b) / 2, a, b), t)
    return t, sel
