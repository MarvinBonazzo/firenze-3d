"""dai difetti trovati ricava le inquadrature da fotografare: difetti_viste.py tipo quanti distanza uscita.json"""
import json, math, sys
t, n, dist, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; G = [g for g in json.load(open("dati/difetti.json")) if g["t"] == t]; o = []
for g in G:
    if all(math.hypot(g["x"] - q["x"], g["z"] - q["z"]) > dist for q in o): o.append(g)
json.dump([[g["da"][0], g["da"][1], round(math.degrees(math.atan2(g["x"] - g["da"][0], -(g["z"] - g["da"][1]))), 1)] for g in o[:n]], open(out, "w"))
for i, g in enumerate(o[:n]): print(i, g["x"], g["z"], "y", g["y"], "px", g["px"], "k", g["k"], g["k2"], end=" | ")
print("\ngruppi", len(o))
