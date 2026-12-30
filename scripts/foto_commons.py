"""Scarica da Wikimedia Commons le foto indicate e ne registra autore, licenza e pagina in dati/foto/fonti.json.
Accetta solo CC0, pubblico dominio e CC BY. Uso: foto_commons.py "Titolo.jpg" ...   (oppure - per leggere i titoli da stdin, uno per riga)"""
import json, os, re, sys, time, requests
from comune import DATI
S = requests.Session(); S.headers["User-Agent"] = "firenze-3d-data-prep/1.0"; A = "https://commons.wikimedia.org/w/api.php"; D = f"{DATI}/foto"; FF = f"{D}/fonti.json"
LARGO = 3840          # basta per le nostre texture e pesa poco sui loro server
OK = re.compile(r"^(cc0|public domain|cc by \d)", re.I); nome = lambda t: re.sub(r"[^A-Za-z0-9.]+", "_", t)
def get(u, **k):
    for i in range(8):
        r = S.get(u, timeout=60, **k)
        if r.status_code == 200: return r
        s = int(r.headers.get("retry-after", 10)) + 5 * i; print("   attesa", r.status_code, s, "s", flush=True); time.sleep(s)          # si aspetta quanto chiede Wikimedia
    print("RINUNCIO", r.status_code, u, flush=True)
if __name__ == "__main__":
    T = [t.strip() for t in (sys.stdin if sys.argv[1:] == ["-"] else sys.argv[1:]) if t.strip()]; F = json.load(open(FF)) if os.path.exists(FF) else {}
    for i in range(0, len(T), 20):
        j = get(A, params=dict(action="query", format="json", titles="|".join("File:" + t for t in T[i:i + 20]), prop="imageinfo", iiprop="extmetadata|size|url", iiurlwidth=LARGO, iiextmetadatafilter="LicenseShortName|Artist")).json()
        for p in j["query"]["pages"].values():
            t = p["title"][5:]
            if "imageinfo" not in p: print("NON TROVATA", t); continue
            q = p["imageinfo"][0]; l = q["extmetadata"]["LicenseShortName"]["value"]; a = re.sub(r"\s+", " ", re.sub("<.*?>", "", q["extmetadata"].get("Artist", {}).get("value", ""))).strip()
            if not OK.match(l): print("SCARTATA", l, t); continue
            F[t] = dict(lic=l, aut=a, pag=q["descriptionurl"], u=(q.get("thumburl") if q["width"] > LARGO else q["url"]).split("?")[0], w=q["width"], h=q["height"]); f = f"{D}/{nome(t)}"
            if not os.path.exists(f) or not os.path.getsize(f):
                r = get(F[t]["u"]); time.sleep(6)
                if not r: continue
                open(f, "wb").write(r.content)
            json.dump(F, open(FF, "w"), ensure_ascii=False, indent=1)
            print(l, "|", a[:28], "|", nome(t), os.path.getsize(f) // 1000, "kB", flush=True)
