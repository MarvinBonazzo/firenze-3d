# affianca screenshot per guardarli insieme: griglia.py uscita.jpg colonne larghezza file...
import sys; from PIL import Image
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = [Image.open(f).convert("RGB") for f in sys.argv[4:]]
I = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in I]; h = max(i.height for i in I); r = -(-len(I) // c)
G = Image.new("RGB", (w * c, h * r)); [G.paste(i, (k % c * w, k // c * h)) for k, i in enumerate(I)]; G.save(o, quality=88)
