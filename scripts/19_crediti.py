"""Scrive src/foto.ts: titolo, autore, licenza e pagina di ogni foto di Wikimedia Commons stesa su palazzi, botteghe e monumenti.
Le foto usate si ricavano dagli script che le stendono, cosi' l'elenco non puo' restare indietro."""
import glob, importlib.util, json, os, re, sys
from comune import DATI, RAD
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f"{QUI}/facciate")
F = json.load(open(f"{DATI}/foto/fonti.json")); LIC = {"CC0": "https://creativecommons.org/publicdomain/zero/1.0/", "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/", "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/"}
T = "".join(open(f).read() for f in glob.glob(f"{QUI}/facciate/*.py") + [f"{QUI}/monumenti_misure.py"])
PRE = set(re.findall(r"foto ?= ?[\"']([^\"']+)[\"']", T)) | set(re.findall(r"dict\(f=[\"']([^\"']+)[\"']", T))
import palazzi; PRE |= {v["foto"] for v in palazzi.V.values()}; m = dict(); exec(open(f"{QUI}/monumenti_misure.py").read(), m); PRE |= {v["foto"] for v in m["FRONTI"].values()}
pul = lambda k: re.sub(r"[^A-Za-z0-9.]+", "_", k); FILE = sorted(os.listdir(f"{DATI}/foto")); R, visti = [], set()
for p in PRE:
    c = [k for k in F if re.search(re.escape(p).replace("\\*", ".*"), pul(k)) and pul(k) in FILE]
    if not c: print("DA GUARDARE: nessuna fonte per", p); continue
    visti |= set(sorted(c, key=lambda k: FILE.index(pul(k)))[:1])
visti |= {k for k in F if k.startswith("Ponte vecchio ") and pul(k) in FILE}          # le botteghe orafe
for k in visti: v = F[k]; assert v["lic"] in LIC, (k, v["lic"]); R.append([re.sub(r"\.jpe?g$", "", k, flags=re.I), v["aut"], v["lic"], v["pag"]])
R.sort(key=lambda r: (r[0].lower().startswith(("via", "ponte")), r[0]))
open(f"{RAD}/src/foto.ts", "w").write("// generato da scripts/19_crediti.py: foto di Wikimedia Commons usate per facciate, botteghe e monumenti\nexport const LICENZE: Record<string, string> = " + json.dumps(LIC, indent=2) + "\nexport const FOTO: [string, string, string, string][] = " + json.dumps(R, ensure_ascii=False, indent=2) + "\n"); print(len(R), "foto")
