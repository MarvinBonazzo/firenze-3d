"""Scarica da OpenStreetMap (Overpass) i dati di Firenze. Un file per tema in dati/osm/. Rilanciabile."""
import sys, os, json, time, requests
from concurrent.futures import ThreadPoolExecutor
D = os.path.join(os.path.dirname(__file__), "..", "dati", "osm"); os.makedirs(D, exist_ok=True)
VICINO = "43.750,11.225,43.790,11.290"     # area dettagliata con margine
LARGO = "43.700,11.150,43.845,11.370"      # citta' e colline fino a Fiesole
S = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.private.coffee/api/interpreter"]   # copie pubbliche di Overpass
Q = {
 "edifici_vicini": f'(way["building"]({VICINO});relation["building"]({VICINO});way["building:part"]({VICINO}););out body geom;',
 "strade_vicine": f'way["highway"]({VICINO});out body geom;',
 "nodi_vicini": f'(node["highway"="street_lamp"]({VICINO});node["shop"]({VICINO});node["amenity"]({VICINO});node["tourism"]({VICINO});node["historic"]({VICINO});node["natural"="tree"]({VICINO});node["barrier"]({VICINO});node["entrance"]({VICINO});node["man_made"]({VICINO}););out body;',
 "aree_vicine": f'(way["leisure"]({VICINO});relation["leisure"]({VICINO});way["landuse"]({VICINO});relation["landuse"]({VICINO});way["natural"]({VICINO});relation["natural"]({VICINO});way["barrier"]({VICINO});way["amenity"]({VICINO});relation["amenity"]({VICINO});way["man_made"]({VICINO});way["historic"]({VICINO});relation["historic"]({VICINO});way["area:highway"]({VICINO});way["place"]({VICINO}););out body geom;',
 "rotaie": f'(way["railway"]({LARGO});relation["route"="tram"]({LARGO}););out body geom;',
 "acqua": f'(way["waterway"]({LARGO});way["natural"="water"]({LARGO});relation["natural"="water"]({LARGO}););out body geom;',
 "strade_larghe": f'way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|motorway_link|trunk_link|primary_link)$"]({LARGO});out body geom;',
 "verde_largo": f'(way["landuse"~"forest|orchard|vineyard|meadow|grass|farmland"]({LARGO});relation["landuse"~"forest|orchard|vineyard|farmland"]({LARGO});way["natural"~"wood|scrub"]({LARGO});relation["natural"~"wood|scrub"]({LARGO});way["leisure"="park"]({LARGO}););out body geom;',
}
lat = [43.700, 43.735, 43.760, 43.775, 43.790, 43.815, 43.845]; lon = [11.150, 11.205, 11.260, 11.310, 11.370]
for i in range(6):
    for j in range(4):
        Q[f"edifici_{i}{j}"] = f'(way["building"]({lat[i]},{lon[j]},{lat[i+1]},{lon[j+1]});relation["building"]({lat[i]},{lon[j]},{lat[i+1]},{lon[j+1]}););out body geom;'
def scarica(k):
    f = f"{D}/{k}.json"
    if os.path.exists(f): return k, "gia' presente"
    for t in range(6):
        try:
            r = requests.post(S[t % 2], data={"data": "[out:json][timeout:120];" + Q[k]}, timeout=150, headers={"User-Agent": "firenze-3d-data-prep/1.0"})
            if r.ok and '"elements"' in r.text[:900]:
                n = len(r.json()["elements"]); open(f, "w").write(r.text); return k, n
        except Exception as e: pass
        time.sleep(3 + 4 * t)
    return k, "FALLITO"
if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        for k, n in ex.map(scarica, Q): print(k, n, flush=True)
