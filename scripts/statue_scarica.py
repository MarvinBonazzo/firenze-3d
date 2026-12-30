"""Scarica da Wikimedia Commons le scansioni 3D dei calchi dello Statens Museum for Kunst (pubblico dominio). Uso: statue_scarica.py KAS11 KAS353 ..."""
import sys, json, os, time, urllib.request, urllib.parse, urllib.error
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dati", "statue"); H = {"User-Agent": "firenze-3d-data-prep/1.0"}; IDX = os.path.join(D, "fonti.json")
def apri(u, t=60):
    for k in range(9):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=t)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            time.sleep(max(int(e.headers.get("Retry-After") or 0), 45 * (k + 1)))
        except (urllib.error.URLError, TimeoutError): time.sleep(8)
    raise SystemExit("rete non disponibile")
api = lambda **q: json.load(apri("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(q, action="query", format="json", formatversion="2"))))
vuoti = set(sys.argv[1:]); T = json.load(open(IDX)) if os.path.exists(IDX) else {}
if vuoti - set(T):
    for pre in ("Michelangelo Buonarroti, ", "Ubekendt, "):
        c = {}
        while True:
            j = api(list="allimages", aiprefix=pre, ailimit="500", aiprop="size|url|extmetadata", **c)
            for i in j["query"]["allimages"]:
                n = i["name"]
                if not n.lower().endswith(".stl"): continue
                k = next((p for p in n.replace(",", "_").split("_") if p.startswith("KAS")), None); l = i["extmetadata"].get("LicenseShortName", {}).get("value", "")
                if k in vuoti and l in ("Public domain", "CC0"): T[k] = dict(file=n, url=i["url"], licenza=l, byte=i["size"])
            if "continue" not in j: break
            c = {k: v for k, v in j["continue"].items()}; time.sleep(1)
    json.dump(T, open(IDX, "w"), indent=1, ensure_ascii=False)
for k in sys.argv[1:]:
    p = f"{D}/{k}.stl"
    if k not in T: print("manca", k, flush=True); continue
    if os.path.exists(p) and os.path.getsize(p) == T[k]["byte"]: print("c'e'", k, flush=True); continue
    with apri(T[k]["url"], 120) as r, open(p + ".tmp", "wb") as f:
        while b := r.read(1 << 20): f.write(b)
    os.replace(p + ".tmp", p); print(k, os.path.getsize(p) // 1000000, "MB", T[k]["file"][:70], flush=True); time.sleep(40)
