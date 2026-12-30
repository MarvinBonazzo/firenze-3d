"""Copia in AVIF delle foto piu' pesanti (meta' del peso a parita' di aspetto). Il sito usa queste e tiene le .webp per i browser che non leggono AVIF.
Rifa' solo quelle cambiate: 20_comprimi.py"""
import os, sys, time
from concurrent.futures import ProcessPoolExecutor
from comune import PUB
LISTA = dict(monumenti_a=60, monumenti_b=60, facciate_a=60, facciate_b=60, facciate_c=60, facciate_n_g=60, luce=62, orto=60, suolo_a=62, lontano=62)
def vecchia(n): a, w = f"{PUB}/{n}.avif", f"{PUB}/{n}.webp"; return not os.path.exists(a) or os.path.getmtime(a) < os.path.getmtime(w)
def fai(n):
    from PIL import Image
    im = Image.open(f"{PUB}/{n}.webp"); im.save(f"{PUB}/{n}.avif", quality=LISTA[n], speed=5, max_threads=2); return n, os.path.getsize(f"{PUB}/{n}.webp"), os.path.getsize(f"{PUB}/{n}.avif")
if __name__ == "__main__":
    t = time.time(); L = [n for n in LISTA if vecchia(n)]
    with ProcessPoolExecutor(4) as E:
        for n, a, b in E.map(fai, L): print(f"{n:14s} {a / 1e6:.2f} -> {b / 1e6:.2f} MB")
    print(len(L), "rifatte", round(time.time() - t), "s")
