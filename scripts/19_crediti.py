"""Scrive src/foto.ts: titolo, autore, licenza e pagina di ogni foto di Wikimedia Commons stesa su palazzi, botteghe e monumenti"""
import json, os, re
from comune import DATI, RAD
F = json.load(open(f"{DATI}/foto/fonti.json")); LIC = {"CC0": "https://creativecommons.org/publicdomain/zero/1.0/", "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/", "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/"}
USATE = ("Via dei servi", "Ponte vecchio ", "Cathedralis Sanctae", "Façade cathédrale", "Firenze Battistero", "Firenze Basilica", "Firenze Palazzo Vecchio"); R = []
for k, v in F.items():
    if not k.startswith(USATE) or not os.path.exists(f"{DATI}/foto/{re.sub(r'[^A-Za-z0-9.]+', '_', k)}"): continue
    assert v["lic"] in LIC, (k, v["lic"]); R.append([re.sub(r"\.jpe?g$", "", k, flags=re.I), v["aut"], v["lic"], v["pag"]])
R.sort(key=lambda r: (r[0].startswith(("Via", "Ponte")), r[0]))
open(f"{RAD}/src/foto.ts", "w").write("// generato da scripts/19_crediti.py: foto di Wikimedia Commons usate per facciate, botteghe e monumenti\nexport const LICENZE: Record<string, string> = " + json.dumps(LIC, indent=2) + "\nexport const FOTO: [string, string, string, string][] = " + json.dumps(R, ensure_ascii=False, indent=2) + "\n"); print(len(R), "foto")
