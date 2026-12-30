"""Le statue di Firenze: scansioni vere messe in posa e completate con parti modellate. statue_pose.py [nomi] -> dati/cache/statue/<nome>.npz e foto/statue_pose.jpg
Dati di lavoro: davanti = -y, sinistra della figura = +x, alto = z."""
import sys, os, numpy as np
from statue import *
from sculture import *
st = lambda a, b: (lambda v: np.clip((v - a) / (b - a), 0, 1))
ha = lambda k: os.path.exists(f"{D}/{k}.stl") or os.path.exists(f"{O}/{k}_hi.npz")
def sposta(M, c=(0, 0, 0), k=1., r=(0, 0, 0), cen=(0, 0, 0)): V, F = M; return ((V - np.array(cen)) @ rot(*r).T * k + np.array(c)).astype(np.float32), F
OSSA = dict(bs=((.305, .178, .80), (.337, .225, .645), .045), as_=((.337, .225, .645), (.325, .02, .69), .036), bd=((.075, .165, .80), (.055, .18, .66), .045), ad=((.055, .18, .66), (.037, .05, .47), .034), t=((.19, .15, .80), (.185, .15, .60), .098), b=((.19, .15, .58), (.185, .15, .55), .085), cd=((.125, .14, .53), (.125, .13, .33), .066), sd=((.125, .14, .33), (.13, .17, .09), .044), cs=((.222, .14, .53), (.237, .115, .315), .064), ss=((.237, .115, .315), (.25, .27, .13), .042), ps=((.25, .27, .13), (.275, .235, .07), .035), tr=((.07, .28, .08), (.085, .23, .38), .050), te=((.185, .13, .88), (.185, .13, .96), .06))
def _dist(V, a, b, r): a, b = np.array(a), np.array(b); u = np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(V - a - u[:, None] * (b - a), axis=1) / r
def _lungo(V, a, b): a, b = np.array(a), np.array(b); return (V - a) @ (b - a) / ((b - a) @ (b - a))
def corpo(zoccolo=True, tronco=True, testa=False, sin=(0, 0, 0), avamb=(0, 0, 0), gamba=(0, 0, 0), destra=(0, 0, 0), des_av=(0, 0, 0)):
    """nudo in contrapposto (Doriforo). sin/destra = rotazioni del braccio alla spalla (rx, ry, rz), avamb/des_av al gomito, gamba = coscia, stinco, piede, apertura"""
    V, F = stl("KAS11")
    if not testa: V, F = taglia(V, F, lambda c: ~((c[:, 2] > .868 + (c[:, 1] - .14) * .25) & (c[:, 0] > .1) & (c[:, 0] < .27)))
    if not zoccolo: V, F = taglia(V, F, lambda c: c[:, 2] > .0705)
    W0 = V.astype(np.float64); E = {k: _dist(W0, *o) for k, o in OSSA.items()}; altri = lambda *q: np.min([E[k] for k in E if k not in q], 0); assi = np.eye(3)
    if not tronco: m = (E["tr"] < altri("tr") * 1.15) & (W0[:, 1] > .168) & (W0[:, 2] < .47) & (W0[:, 0] < .130); V, F = taglia(np.c_[V, m.astype(np.float32)], F, lambda c: c[:, 3] < .5); V = V[:, :3]; W0 = V.astype(np.float64); E = {k: _dist(W0, *o) for k, o in OSSA.items()}
    G = lambda *q: np.clip((altri(*q) - np.min([E[k] for k in q], 0)) / .5 + .5, 0, 1)          # quanto un punto appartiene a quelle ossa
    al = lambda k, p, q: np.clip((_lungo(W0, *OSSA[k][:2]) - p) / (q - p), 0, 1); fuori = lambda k, *q: np.where(np.min([E[x] for x in q], 0) < E[k], 1., 0.)
    w_as = G("bs", "as_") * np.maximum(fuori("bs", "as_") * al("as_", -.12, .22), 0); w_bs = G("bs", "as_") * np.maximum(al("bs", -.12, .38), fuori("bs", "as_")); w_ad = G("bd", "ad") * fuori("bd", "ad") * al("ad", -.12, .22); w_bd = G("bd", "ad") * np.maximum(al("bd", -.12, .38), fuori("bd", "ad"))
    for P, c, w in ((avamb, OSSA["bs"][1], w_as), (sin, OSSA["bs"][0], w_bs), (des_av, OSSA["bd"][1], w_ad), (destra, OSSA["bd"][0], w_bd)):
        for i in range(3):
            if P[i]: V = piega(V, np.array(c), assi[i], P[i], lambda _: w)
    if any(gamba):
        giu = fuori("cs", "ss", "ps"); GL = G("cs", "ss", "ps") * (W0[:, 2] > .069); w1 = GL * fuori("ss", "ps") * al("ps", -.4, .3) * giu; w2 = GL * np.maximum(giu * al("ss", -.14, .16), 0); w3 = GL * np.maximum(al("cs", -.05, .40), giu)
        for a, c, w, ax in ((gamba[2], OSSA["ps"][0], w1, 0), (gamba[1], OSSA["ss"][0], w2, 0), (gamba[0], OSSA["cs"][0], w3, 0), (gamba[3] if len(gamba) > 3 else 0, OSSA["cs"][0], w3, 1)):
            if a: V = piega(V, np.array(c), assi[ax], a, lambda _: w)
    L = lambda P: np.stack([np.linalg.norm(P[F[:, i]] - P[F[:, (i + 1) % 3]], axis=1) for i in range(3)], 1)
    l0, l1 = L(W0), L(V.astype(np.float64)); F_ = F[~((l1 > np.maximum(l0, .002) * 2.4) & (l1 > .010)).any(1)]; T = Sdf(.022); toppe = not tronco
    def gira(q, c, P):
        q = np.array(q, float)[None]
        for i in range(3):
            if P[i]: q = piega(q, np.array(c), assi[i], P[i], lambda _: np.ones(1))
        return q[0]
    for P, o, petto, fianco in ((sin, "bs", (.262, .165, .755), (.248, .155, .63)), (destra, "bd", (.113, .160, .755), (.122, .152, .63))):
        if max(map(abs, P)) > 60: toppe = True; S, e = np.array(OSSA[o][0]), gira(OSSA[o][1], OSSA[o][0], P); T.cap(S, S + (e - S) * .45, .047, .041); T.cap(S, petto, .046, .052); T.cap(petto, fianco, .052, .044)
    if not tronco: T.cap((.122, .148, .52), (.124, .140, .33), .049, .037)
    if any(gamba): toppe = True; T.cap((.213, .138, .545), (.226, .130, .46), .050, .052)
    if len(F_) < len(F): u, i = np.unique(F_, return_inverse=True); V, F = V[u], i.reshape(-1, 3).astype(np.int32)
    return unisci((V, F), T.mesh(.006)) if toppe else (V, F)
def testa_di(k, h, c, r=(0, 0, 0), base=0.):
    """testa scansionata: h = altezza della testa intera, c = dove va il collo; si butta via il piedistallo del busto"""
    V, F = stl(k); V, F = taglia(V, F, lambda q: q[:, 2] > base); m = V[(V[:, 2] < base + .08)].mean(0); return sposta((V, F), c, h / (1 - base), r, (m[0], m[1], base))
def david():
    if not ha("KAS2232"): return corpo(testa=True)
    B = corpo(zoccolo=False, sin=(-40, 12, 0), avamb=(-30, -10, 0), gamba=(-8, 4, -4, -7)); V, F = B; q = V[(V[:, 0] > .24) & (V[:, 1] < .16) & (V[:, 2] > .74)]; m = q[np.argmax(q[:, 2] - q[:, 1] * .3)]
    f = Sdf(.008); f.catena([m + [0, .01, .0], (.292, .12, .852), (.275, .185, .845), (.25, .228, .79), (.20, .245, .70), (.13, .235, .60), (.075, .20, .53), (.04, .10, .49)], [.013, .012, .012, .012, .012, .012, .011, .010], .006)
    r = Sdf(.02); r.cap((.10, .20, .045), (.27, .14, .045), .105, .115, None, ((0, 0, 1), 3.4)); r.cap((.08, .27, .045), (.26, .26, .04), .08, .08, None, ((0, 0, 1), 2.8)); r.cap((.14, .08, .04), (.29, .10, .04), .07, .07, None, ((0, 0, 1), 2.4))
    return [B, TESTA_DAVID((.186, .152, .862)), f.mesh(.0045), r.mesh(.007)]
def cavallo(alzata=1, cavaliere=True):
    """cavallo al passo (petto, dorso e zampe modellati) con testa e collo del cavallo di Marco Aurelio, che Giambologna prese a modello; metri"""
    Y = lambda f, z, x=0.: (x, -f, z); s = Sdf(.10); s.ell(Y(.50, 1.24), (.27, .36, .35)); s.ell(Y(-.02, 1.20), (.315, .60, .34)); s.ell(Y(-.62, 1.27), (.31, .40, .37)); s.ell(Y(.70, 1.18), (.21, .22, .26)); s.cap(Y(.55, 1.40), Y(.80, 1.62), .235, .185, .12); s.cap(Y(.25, 1.50), Y(-.35, 1.46), .16, .17)
    for lato in (-1, 1):
        x = .17 * lato; su = lato == alzata
        s.ell(Y(.52, 1.12, x * 1.05), (.12, .19, .30)); s.ell(Y(-.62, 1.12, x * 1.1), (.13, .26, .32))
        P = [(.46, 1.0), (.78, .86), (.86, .80), (.70, .50), (.66, .43), (.69, .34)] if su else [(.44, .98), (.50, .60), (.52, .52), (.50, .24), (.50, .17), (.56, .07)]
        s.catena([Y(f, z, x * (.95 if i else 1.)) for i, (f, z) in enumerate(P)], [.105, .066, .064, .042, .050, .058], .03); f, z = P[-1]; s.cap(Y(f + .01, z - .02, x * .95), Y(f + .045, z - .05, x * .95), .062, .078, .02)
        P = [(-.62, 1.05), (-.40, .92), (-.76, .60), (-.80, .53), (-.68, .24), (-.66, .17), (-.60, .07)] if su else [(-.62, 1.05), (-.34, .88), (-.62, .57), (-.65, .50), (-.44, .23), (-.41, .16), (-.34, .07)]
        s.catena([Y(f, z, x) for f, z in P], [.20, .125, .075, .066, .046, .052, .060], .04); f, z = P[-1]; s.cap(Y(f + .01, z - .02, x), Y(f + .045, z - .05, x), .062, .078, .02)
    s.catena([Y(-.92, 1.44), Y(-1.10, 1.40), Y(-1.20, 1.15), Y(-1.18, .80), Y(-1.10, .52)], [.07, .085, .10, .095, .02], .05)
    M = [s.mesh(.022, lambda G, D: np.where((G[:, 1] > 1.0) & (np.abs(D) < .1), .012 * np.sin(G[:, 0] * 70 + G[:, 2] * 9), 0))]; V, F = stl("KAS1133-2"); V, F = taglia(V, F, lambda c: c[:, 2] > .02); M.append(sposta((V, F), (0, -.55, 1.29), .92, (10, 0, 0), (V[:, 0].mean(), .62, .0)))
    if cavaliere:
        c = Sdf(.05); H = 1.62; c.ell((0, .02, H + .05), (.20, .17, .16)); c.cap((0, .0, H + .1), (0, -.02, H + .42), .165, .205, sch=((0, 1, 0), 1.25)); c.ell((0, -.03, H + .50), (.25, .155, .16)); c.cap((0, -.02, H + .60), (0, -.03, H + .74), .075, .07)
        for l in (-1, 1): c.ell((.25 * l, -.01, H + .60), (.10, .11, .09)); c.catena([(.13 * l, -.02, H + .02), (.33 * l, -.30, H - .16), (.36 * l, -.22, H - .52), (.36 * l, -.24, H - .64), (.37 * l, -.40, H - .70)], [.115, .095, .068, .05, .045], .03); c.ell((.24 * l, -.10, H + .0), (.13, .20, .12))
        c.catena([(-.27, -.02, H + .58), (-.42, -.14, H + .36), (-.36, -.44, H + .40)], [.075, .06, .045], .03); c.ell((-.36, -.49, H + .41), (.045, .055, .05)); c.cap((-.36, -.50, H + .20), (-.36, -.50, H + .74), .022, .026, .01)          # bastone del comando
        c.catena([(.27, -.02, H + .58), (.36, -.02, H + .33), (.16, -.30, H + .20)], [.075, .06, .045], .03); c.ell((.13, -.33, H + .20), (.045, .05, .05))
        c.catena([(0, .10, H + .60), (0, .17, H + .30), (0, .34, H + .03), (0, .62, H - .08)], [.17, .18, .20, .10], .06); c.ell((0, -.03, H + .68), (.13, .12, .05))
        M.append(c.mesh(.016, lambda G, D: np.where(np.abs(D) < .08, np.where(G[:, 1] > .10, .016 * np.sin(G[:, 0] * 34 + np.sin(G[:, 2] * 5) * 2), np.where((G[:, 2] < H + .06) & (G[:, 2] > H - .14), .008 * np.sin(np.arctan2(G[:, 0], G[:, 1]) * 26), 0)), 0)))
        M.append(testa_di("KAS1133-1", .40, (0, -.03, H + .665), (0, 0, -12), .36))
    return M
def perseo():
    B = corpo(testa=True, zoccolo=False, tronco=False, sin=(-62, -28, 0), avamb=(12, 0, 0), destra=(-4, 6, 0), des_av=(-50, 0, 0)); V, F = B; el = Sdf(.012); el.ell((.185, .13, .965), (.058, .072, .05)); el.cap((.185, .10, 1.0), (.185, .19, .985), .010, .006)
    for l in (-1, 1): el.cap((.185 + .052 * l, .125, .975), (.185 + .10 * l, .165, 1.04), .016, .004, sch=((1, 0, 0), 2.2))
    i = np.argmin(V[:, 1] * 1. - V[:, 2] * .5 + (V[:, 0] < .28) * 9); m = V[i]; md = Sdf(.02); md.ell(m + [0, -.005, -.075], (.040, .048, .058)); rg = np.random.default_rng(4)
    for k in range(16): a = rg.uniform(0, 6.28); u = np.array([np.cos(a), np.sin(a), 0]); md.catena([m + [0, 0, -.045], m + u * .045 + [0, 0, -.04 + rg.uniform(-.02, .03)], m + u * .062 + [0, 0, -.075 + rg.uniform(-.02, .02)], m + u * .05 + [0, 0, -.12]], [.014, .010, .008, .004], .006)
    j = np.argmin(V[:, 1] + (V[:, 0] > .1) * 9 + (np.abs(V[:, 2] - .55) > .16) * 9); d = V[j]; sp = Sdf(.004); sp.cap(d + [.0, .01, 0], d + [.01, -.30, .10], .010, .004, sch=((1, 0, 0), .5)); sp.cap(d + [-.02, .005, .0], d + [.03, .005, .0], .008)
    c = Sdf(.03); c.catena([(.02, .12, .045), (.17, .20, .055), (.31, .17, .05)], [.052, .062, .055]); c.catena([(.31, .17, .05), (.40, .06, .06), (.31, -.03, .03)], [.045, .036, .022]); c.catena([(.30, .20, .04), (.42, .22, .03), (.44, .10, .02)], [.045, .034, .02]); c.catena([(.03, .08, .05), (-.05, .02, .02), (-.03, -.08, .01)], [.024, .018, .012]); c.catena([(.02, .16, .05), (-.06, .22, .0), (-.08, .24, -.10)], [.024, .018, .012]); c.ell((.17, .16, .0), (.24, .16, .035))
    return [B, el.mesh(.005), md.mesh(.0045), sp.mesh(.005), c.mesh(.008)]
def nettuno():
    B = corpo(zoccolo=False, tronco=False, avamb=(34, 0, 0), sin=(10, 0, 0), destra=(-8, 4, 0), des_av=(-14, 0, 0)); V, F = B; T = testa_di("KAS1133-1", .175, (.185, .155, .845), (0, 0, -28), .36); j = np.argmin(V[:, 2] + (V[:, 0] > .06) * 9 + (V[:, 2] < .43) * 9); d = V[j]; s = Sdf(.01); s.cap(d + [.0, .02, .03], d + [-.03, -.13, .05], .012); s.catena([(.31, .17, .845), (.25, .24, .80), (.17, .27, .70), (.10, .25, .55), (.16, .235, .40), (.2, .23, .22), (.2, .22, .06)], [.03, .05, .06, .065, .07, .07, .06], .04)
    co = Sdf(.012); [co.cap((.185 + .062 * np.cos(a), .15 + .07 * np.sin(a), 1.005), (.185 + .072 * np.cos(a), .15 + .08 * np.sin(a), 1.035), .012, .004) for a in np.linspace(0, 6.28, 12)[:-1]]
    return [B, T, s.mesh(.007, lambda G, D: np.where(np.abs(D) < .04, .006 * np.sin(G[:, 0] * 95 + G[:, 2] * 14), 0)), co.mesh(.006)]
def ercole():
    B = corpo(zoccolo=False, tronco=False, avamb=(28, 0, 0), sin=(-6, 0, 0), destra=(-10, -8, 0), gamba=(-14, -14, -14, -9)); V, F = B; T = testa_di("KAS1133-1", .165, (.185, .15, .845), (0, 0, 24), .36); j = np.argmin(V[:, 2] + (V[:, 0] > .06) * 9 + (V[:, 2] < .40) * 9); d = V[j]; s = Sdf(.012); s.cap(d + [0, .02, .03], d + [-.05, -.06, -.33], .014, .036)
    c = Sdf(.03); J = fk((.23, -.03, .20), (-.05, -.20, 1), (.55, -.25, .85), al=((.45, -.15, -1), (-.15, -.75, -.5)), ar=((-.40, -.2, -1), (.2, -.8, -.2)), ll=((.55, -1, .28), (.05, .35, -1)), lr=((-.55, -1, .20), (-.05, .45, -1)), s=.92); nudo(c, J, barba=True)
    c.ell((.2, -.02, .035), (.24, .24, .045)); return [B, T, s.mesh(.007), c.mesh(.008)]
def leone(palla=True):
    """leone stante che gira la testa, zampa sulla palla (Loggia dei Lanzi)"""
    Y = lambda f, z, x=0.: (x, -f, z); s = Sdf(.06); s.ell(Y(.36, .74), (.20, .28, .25)); s.ell(Y(-.05, .73), (.165, .42, .18)); s.ell(Y(-.48, .74), (.18, .24, .21)); s.ell(Y(.56, .92, .03), (.23, .24, .29)); s.ell(Y(.70, 1.05, .10), (.15, .17, .16)); s.ell(Y(.87, 1.0, .17), (.075, .11, .07), k=.035); s.ell(Y(.965, 1.035, .185), (.036, .025, .022), k=.012); s.ell(Y(.87, .915, .175), (.05, .085, .032), k=.018); s.ell(Y(.80, 1.115, .10), (.045, .045, .028), k=.02); s.ell(Y(.76, 1.105, .225), (.045, .045, .028), k=.02); s.ell(Y(.93, .955, .185), (.055, .07, .012), k=.012, togli=True); s.ell(Y(.845, 1.075, .115), (.02, .03, .016), k=.012, togli=True); s.ell(Y(.815, 1.07, .235), (.02, .03, .016), k=.012, togli=True)
    for l in (-1, 1):
        P = [(.38, .66), (.56, .52), (.70, .42)] if l == 1 and palla else [(.36, .62), (.34, .34), (.35, .08)]; s.catena([Y(f, z, .125 * l) for f, z in P], [.105, .075, .062], .04); f, z = P[-1]; s.ell(Y(f + .06, z - .02, .125 * l), (.075, .11, .05), k=.03)
        s.catena([Y(-.48, .68, .12 * l), Y(-.36 - .06 * l, .50, .13 * l), Y(-.60 - .06 * l, .28, .13 * l), Y(-.54 - .06 * l, .07, .13 * l)], [.14, .10, .06, .055], .04); s.ell(Y(-.47 - .06 * l, .05, .13 * l), (.07, .11, .045), k=.03); s.ell(Y(.66, 1.17, .10 + .10 * l), (.035, .025, .04), k=.02)
    s.catena([Y(-.68, .80), Y(-.86, .66), Y(-.88, .40), Y(-.78, .22), Y(-.70, .24)], [.04, .032, .028, .030, .05], .03)
    if palla: s.ell(Y(.76, .20, .125), (.185, .185, .185), k=.01)
    cr = lambda G, D: np.where((np.abs(D) < .09) & (-G[:, 1] > .30) & (-G[:, 1] < .80) & (G[:, 2] > .62), .020 * np.sin(G[:, 2] * 46 + np.sin(G[:, 0] * 21) * 1.7 - G[:, 1] * 18) * np.sin(G[:, 0] * 40 + G[:, 1] * 23), 0); return s.mesh(.011, cr)
_u = lambda v: np.array(v, float) / np.linalg.norm(v)
def fk(p, sp=(0, 0, 1), hd=None, al=((.25, 0, -1), (.1, -.2, -1)), ar=((-.25, 0, -1), (-.1, -.2, -1)), ll=((.12, -.05, -1), (0, .05, -1)), lr=((-.12, -.05, -1), (0, .05, -1)), s=1., asse=(1, 0, 0), pie=(0, -1, -.1)):
    """scheletro: bacino, direzione della schiena, della testa, di braccia (omero, avambraccio) e gambe (coscia, stinco). Altezza della figura = s"""
    p = np.array(p, float); sp = _u(sp); L = np.array(asse, float); L = _u(L - sp * (L @ sp)); hd = sp if hd is None else _u(hd); c = p + sp * .30 * s; J = dict(p=p, c=c, m=p + sp * .15 * s, n=c + sp * .030 * s, t=c + sp * .034 * s + hd * .078 * s, hd=hd, L=L, f=np.cross(L, sp), sp=sp, s=s)
    for k, q, (a, b) in (("l", 1, al), ("r", -1, ar)): S = c + L * q * .112 * s - sp * .012 * s; e = S + _u(a) * .172 * s; h = e + _u(b) * .145 * s; J["b" + k] = (S, e, h, h + _u(b) * .045 * s)
    for k, q, (a, b) in (("l", 1, ll), ("r", -1, lr)): S = p + L * q * .052 * s - sp * .02 * s; e = S + _u(a) * .245 * s; h = e + _u(b) * .235 * s; J["g" + k] = (S, e, h, h + _u(pie) * .085 * s)
    return J
TESTE = []; _T = {}
def testa_vera(J, tipo, k=1.):
    """una testa scansionata (Marco Aurelio, Ercole Lansdowne, Apollo) orientata come la testa dello scheletro"""
    if tipo not in _T:
        n, tieni, cen, alt, rz = dict(barba=("KAS1133-1", lambda c: (c[:, 2] > .37) & ~((c[:, 2] < .50) & (c[:, 1] > .235 + (c[:, 2] - .37) * .6)), (.235, .235, .72), .60, 0), uomo=("KAS828", lambda c: (c[:, 2] > .40) & ~((c[:, 2] < .52) & (c[:, 1] > .43)), (.24, .27, .70), .60, 0), donna=("KAS353", lambda c: (c[:, 2] > .872) & (c[:, 0] > .1) & (c[:, 0] < .3) & (c[:, 1] < .28) & (c[:, 1] > .05), (.195, .165, .935), .128, -60))[tipo]
        V, F = taglia(*stl(n), tieni); _T[tipo] = ((V - np.array(cen)) @ rot(0, 0, rz).T / alt, F)
    V, F = _T[tipo]; hd = J["hd"]; Lh = _u(J["L"] - hd * (J["L"] @ hd)); R = np.c_[Lh, np.cross(hd, Lh), hd]; TESTE.append(((V * .140 * J["s"] * k @ R.T + J["t"] + hd * .012 * J["s"]).astype(np.float32), F))
def nudo(S, J, donna=False, barba=False, capelli=True, cappa=False, testa=None):
    s = J["s"]; L, f, sp = J["L"], J["f"], J["sp"]; R = np.c_[L, -f, sp]; ang = lambda: None
    def el(c, r, k=.025, togli=False): S.v.append(("t" if togli else "e", np.array(c, float), np.array(r, float) * s, R, None, k * s, None))
    front = f if f @ np.array([0, -1, 0]) > 0 or True else -f
    el(J["c"] - sp * .085 * s, (.098 - .012 * donna, .066, .115), .04); el(J["m"] - sp * .01 * s, (.076 - .008 * donna, .056, .075), .04); el(J["p"], (.082 + .008 * donna, .064, .066), .04)
    for q in (-1, 1): el(J["p"] + L * q * .042 * s - front * .035 * s - sp * .02 * s, (.045, .045, .05), .03); el(J["c"] + L * q * .045 * s + front * .052 * s - sp * (.068 + .012 * donna) * s, (.036, .024 + .018 * donna, .034), .016 if donna else .03)
    S.cap(J["c"] - sp * .02 * s, J["t"] - J["hd"] * .03 * s, .046 * s, .038 * s, .03 * s); S.cap(J["p"] + sp * .02 * s, J["c"] - sp * .06 * s, (.070 - .006 * donna) * s, (.078 - .008 * donna) * s, .04 * s, (tuple(f), 1.28)); [S.cap(J["n"], J["c"] + L * q * .095 * s, .030 * s, .036 * s, .03 * s) for q in (-1, 1)]; S.cap(J["c"] - sp * .10 * s - f * .060 * s, J["p"] - f * .052 * s + sp * .03 * s, .010 * s, .008 * s, .012 * s)
    hd = J["hd"]; Lh = _u(L - hd * (L @ hd)); fh = np.cross(Lh, hd); Rh = np.c_[Lh, -fh, hd]; H = lambda c, r, k=.012, togli=False: S.v.append(("t" if togli else "e", J["t"] + (np.array(c, float) - J["t"]) * 1.14, np.array(r, float) * s * 1.14, Rh, None, k * s, None)); t = J["t"]
    H(t + hd * .006 * s, (.026, .032, .040)); testa_vera(J, testa or ("barba" if barba else "donna" if donna else "uomo"))
    m = .92 if donna else 1.
    for k in "lr":
        a, e, h, d = J["b" + k]; S.v.append(("e", a, np.array([.041, .041, .043]) * s * m, np.eye(3), None, .03 * s, None)); S.cap(a, a + (e - a) * .55, .034 * s * m, .036 * s * m, .015 * s); S.cap(a + (e - a) * .55, e, .034 * s * m, .025 * s * m, .015 * s); S.cap(e, e + (h - e) * .35, .026 * s * m, .029 * s * m, .015 * s); S.cap(e + (h - e) * .35, h, .028 * s * m, .017 * s * m, .015 * s); S.cap(h, d, .019 * s, .017 * s, .012 * s)
        w = _u(d - h); g = _u(np.cross(w, [.3, .5, .8])); [S.cap(d + g * (i - 1.5) * .008 * s, d + w * (.030 - .004 * abs(i - 1.2)) * s + g * (i - 1.5) * .010 * s, .0062 * s, .005 * s, .004 * s) for i in range(4)]
        a, e, h, d = J["g" + k]; S.cap(a, a + (e - a) * .4, .066 * s, .064 * s, .035 * s); S.cap(a + (e - a) * .4, e, .062 * s, .040 * s, .03 * s); S.v.append(("e", e, np.array([.038, .038, .040]) * s, np.eye(3), None, .02 * s, None)); S.cap(e, e + (h - e) * .32, .038 * s, .044 * s, .02 * s); S.cap(e + (h - e) * .32, h, .043 * s, .022 * s, .02 * s); S.cap(h, d, .025 * s, .018 * s, .015 * s)
    return S
PIEGHE = lambda f=60, a=.007, z0=-9, z1=9: (lambda G, D: np.where((np.abs(D) < .06) & (G[:, 2] > z0) & (G[:, 2] < z1), a * (np.sin(np.arctan2(G[:, 0], G[:, 1] + .02) * f / 4.5 + np.sin(G[:, 2] * 11) * 1.3) + .5 * np.sin(G[:, 2] * 31 + G[:, 0] * 23)), 0))
def veste(S, J, piedi, ampio=1., k=.04):
    """panneggio dai fianchi ai piedi, con pieghe tubolari, e corpetto"""
    s = J["s"]; p = np.array(piedi, float); u = _u(p - J["p"]); e1 = _u(np.cross(u, [.31, 1, .2])); e2 = np.cross(u, e1); S.cap(J["c"] - J["sp"] * .03 * s, J["m"], .092 * s, .078 * s, k * s); S.cap(J["m"], J["p"], .080 * s, .092 * s, k * s); S.cap(J["p"], (J["p"] + p) / 2, .088 * s, .085 * s * ampio, k * s); S.cap((J["p"] + p) / 2, p, .085 * s * ampio, .095 * s * ampio, k * s)
    for i in range(11): w = i * 2 * np.pi / 11 + .3 * np.sin(i * 5.); r = (.082 + .012 * np.sin(i * 7.)) * s; d = e1 * np.cos(w) + e2 * np.sin(w); S.catena([J["p"] + d * r * .9, (J["p"] + p) / 2 + d * r * (1.0 + .12 * np.sin(i * 3.)) * ampio, p + d * r * 1.28 * ampio], [.012 * s, .017 * s, .024 * s], .012 * s)
    return S
def matrona(k, al, ar, hd):
    if ha(k): return stl(k)
    S = Sdf(.025); J = fk((0, .02, .54), (0, -.02, 1), hd, al=al, ar=ar); nudo(S, J, donna=True); veste(S, J, (0, .02, .06), 1.15); S.catena([J["c"] + [.10, .02, .02], J["m"] + [.02, -.075, .02], J["p"] + [-.09, -.05, .02], J["p"] + [-.02, .10, .0]], [.03, .035, .04, .03], .03); S.ell((0, .02, .02), (.17, .16, .03)); return [S.mesh(.008, PIEGHE(75, .006, .05, .80))]
def matrona_a(): return matrona("KAS252", ((.3, -.25, -1), (-.9, -.5, .25)), ((-.25, -.05, -1), (.3, -.4, -.8)), (.25, -.15, 1))
def matrona_b(): return matrona("KAS199", ((.25, -.1, -1), (.05, -.3, -1)), ((-.3, -.3, -1), (.75, -.35, .85)), (-.2, -.2, 1))
def dante():
    """Dante di Enrico Pazzi: toga fino ai piedi, mantello raccolto sul braccio, corona d'alloro, aquila al fianco"""
    S = Sdf(.025); J = fk((0, .02, .54), (0, 0, 1), (.28, -.18, 1), al=((.35, -.10, -1), (-.55, -.85, .15)), ar=((-.28, .0, -1), (.35, -.75, -.25))); nudo(S, J); veste(S, J, (0, .02, .07), 1.30); S.catena([J["c"] + [.11, .03, .03], J["c"] + [.03, -.085, -.06], J["m"] + [-.09, -.075, -.03], J["p"] + [-.13, .0, -.02], J["p"] + [-.12, .06, -.30]], [.045, .04, .04, .045, .035], .03); S.catena([J["bl"][2], J["bl"][2] + [.02, .02, -.18], J["bl"][2] + [.03, .06, -.36]], [.035, .05, .045], .03); S.catena([J["c"] + [-.10, .04, .02], J["c"] + [0, .09, .0], J["c"] + [.10, .04, .02]], [.045, .05, .045], .03); S.catena([(0, .11, .76), (0, .14, .4), (0, .15, .08)], [.08, .11, .14], .04)
    A = Sdf(.02); A.ell((-.21, -.05, .17), (.065, .06, .12)); A.ell((-.21, -.09, .31), (.035, .042, .036)); A.catena([(-.21, -.125, .315), (-.21, -.15, .30), (-.21, -.152, .285)], [.014, .010, .004], .008)
    for q in (-1, 1): A.catena([(-.21 + .05 * q, -.04, .26), (-.21 + .085 * q, -.03, .19), (-.21 + .06 * q, .0, .06)], [.035, .035, .012], .02)
    S.ell((-.03, .0, .02), (.27, .23, .035)); return [S.mesh(.008, PIEGHE(80, .006, .05, .84)), A.mesh(.007, lambda G, D: .004 * np.sin(G[:, 2] * 150) * (np.abs(D) < .03))]
def lorenzo(): V, F = stl("KAS113"); return np.c_[-V[:, 2], -V[:, 0], V[:, 1]], F          # seduto, rivolto in avanti
def rilievo(k, fondo, cornice):
    """i profeti del coro del Duomo sono bassorilievi: si stacca la figura dalla lastra e le si ridà spessore, per le nicchie"""
    V, F = stl(k); V, F = taglia(V, F, lambda c: (c[:, 1] < fondo) & ~(((c[:, 0] < .045) | (c[:, 0] > .335) | (c[:, 2] > .955) | (c[:, 2] < .035)) & (c[:, 1] > cornice))); from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    n = len(V); _, l = connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n))); b = np.bincount(l[F[:, 0]]).argmax(); V, F = taglia(np.c_[V, (l == b).astype(np.float32)], F, lambda c: c[:, 3] > .5); V = V[:, :3].copy(); V[:, 1] *= 2.7; return V, F
def profeta(): return rilievo("KAS1690", .049, .036)
def profeta2(): return rilievo("KAS1691", .047, .030)
def apollo(): return stl("KAS353")
def togato():
    """vecchio avvolto nel mantello, braccia raccolte sul petto (l'Inverno del ponte, uomini illustri)"""
    S = Sdf(.025); J = fk((0, .02, .54), (0, -.04, 1), (-.2, -.28, 1), al=((.35, -.25, -1), (-.9, -.45, .15)), ar=((-.35, -.25, -1), (.85, -.45, .35))); nudo(S, J, barba=True); veste(S, J, (0, .02, .07), 1.22); S.catena([J["c"] + [.11, .03, .03], J["c"] + [.02, -.095, -.03], J["m"] + [-.09, -.075, .0], J["p"] + [-.12, .02, .0]], [.045, .04, .045, .04], .03); S.catena([J["c"] + [-.11, .03, .03], J["c"] + [-.03, -.09, -.08], J["m"] + [.09, -.07, -.03], J["p"] + [.12, .02, -.05], (.12, .05, .2)], [.045, .04, .045, .045, .04], .03); S.catena([J["c"] + [-.10, .04, .02], J["c"] + [0, .09, .0], J["c"] + [.10, .04, .02]], [.05, .055, .05], .03); S.catena([(0, .10, .76), (0, .11, .4), (0, .11, .08)], [.08, .10, .12], .04); S.ell((0, .02, .02), (.19, .18, .035)); return [S.mesh(.008, PIEGHE(80, .0065, .05, .84))]
def dante_l(): return dante()[:1]
def matrona_l(): return stl("KAS199")
def porcellino(): return stl("KAS2157")
def testacavallo(): V, F = stl("KAS1133-2"); return taglia(V, F, lambda c: c[:, 2] > .02)
def satiro():
    S = Sdf(.03); J = fk((0, 0, .30), (.05, -.12, 1), (.2, -.3, 1), al=((.5, -.1, .55), (-.2, -.5, .9)), ar=((-.6, .1, -.8), (.5, -.5, -.4)), ll=((.35, -1, .30), (.05, .35, -1)), lr=((-.35, -1, .12), (.1, .2, -1)), s=1.15); nudo(S, J, barba=True)
    for q in (-1, 1): h = J["t"] + np.array([.028 * q, -.02, .05]); S.catena([h, h + [.018 * q, .0, .05], h + [.03 * q, .03, .07]], [.011, .008, .003], .006)
    for k in "lr": a, e, h, d = J["g" + k]; S.cap(e, h, .056, .045, .02)
    S.ell((0, .03, .13), (.22, .20, .15)); return S.mesh(.011, lambda G, D: np.where((G[:, 2] < .36) & (np.abs(D) < .05), .006 * np.sin(G[:, 0] * 95 + G[:, 2] * 40) * np.sin(G[:, 2] * 85 + G[:, 1] * 50), 0))
def fiume():
    S = Sdf(.03); J = fk((.0, .0, .17), (-.75, .05, .75), (-.1, -.35, 1), al=((.55, -.35, .2), (.7, -.4, .5)), ar=((-.75, .1, -.75), (-.4, -.5, -.05)), ll=((1, -.25, .45), (.55, -.15, -1)), lr=((1, -.35, .02), (1, -.1, -.10)), s=1.25, asse=(.6, -.2, .7)); nudo(S, J, barba=True); S.catena([(-.45, .12, .10), (.0, .14, .09), (.55, .02, .06)], [.13, .15, .08]); S.ell((-.52, .02, .16), (.10, .13, .10)); return S.mesh(.011, lambda G, D: np.where((G[:, 1] > .06) & (np.abs(D) < .05), .008 * np.sin(G[:, 0] * 26 + G[:, 2] * 40), 0))
def allegoria():
    """figura sdraiata sul fianco, appoggiata a un gomito, come quelle delle tombe medicee"""
    S = Sdf(.03); J = fk((.0, .0, .17), (-.80, .05, .62), (.25, -.45, 1), al=((.62, -.42, -.30), (.75, -.35, -.10)), ar=((-.55, .05, -.85), (.55, -.62, -.12)), ll=((.85, -.25, .62), (.45, -.10, -1)), lr=((1, -.35, .02), (1, -.1, -.08)), s=1.25, asse=(.6, -.2, .7)); nudo(S, J, barba=True); S.catena([(-.55, .14, .08), (.0, .14, .07), (.55, .04, .05), (1.0, -.06, .03)], [.13, .15, .10, .06]); S.ell((-.62, .04, .12), (.15, .14, .10)); return S.mesh(.011, lambda G, D: np.where((G[:, 1] > .06) & (np.abs(D) < .05), .008 * np.sin(G[:, 0] * 26 + G[:, 2] * 40), 0))
def fanciullo(): S = Sdf(.03); J = fk((0, 0, .47), (.06, -.05, 1), (.2, -.2, 1), al=((.6, -.2, .7), (-.3, -.3, 1)), ar=((-.5, -.2, -.7), (.4, -.7, .2))); nudo(S, J); return S.mesh(.009)
def mostri():
    S = Sdf(.06); S.catena([(0, 0, 0), (.02, 0, .35), (-.02, 0, .7), (0, 0, 1.0)], [.34, .20, .24, .30]); S.ell((0, 0, .02), (.42, .42, .16)); rg = np.random.default_rng(2)
    for q in (-1, 1):
        S.ell((.72 * q, 0, .98), (.46, .40, .17)); S.ell((.76 * q, 0, 1.12), (.38, .32, .14), togli=True, k=.03); S.ell((1.10 * q, 0, 1.06), (.12, .22, .10))
        S.catena([(.16 * q, .10 * q, 1.0), (.26 * q, .16 * q, 1.25), (.10 * q, .20 * q, 1.45), (.05 * q, .02, 1.62), (.20 * q, -.05 * q, 1.82), (.42 * q, -.05 * q, 1.80)], [.17, .15, .13, .12, .13, .09], .05); S.ell((.24 * q, -.05 * q, 1.86), (.14, .13, .13)); S.ell((.47 * q, -.05 * q, 1.80), (.09, .075, .045), k=.03); S.ell((.47 * q, -.05 * q, 1.72), (.08, .06, .025), k=.02)
        for e in (-1, 1): S.catena([(.18 * q, -.05 * q + .09 * e, 1.92), (.10 * q, -.05 * q + .17 * e, 2.02)], [.04, .01], .02); S.ell((.31 * q, -.05 * q + .085 * e, 1.89), (.03, .025, .03), k=.012)
        S.catena([(.1 * q, -.18 * q, .95), (.3 * q, -.32 * q, .7), (.12 * q, -.42 * q, .42), (-.12 * q, -.34 * q, .25)], [.13, .10, .08, .05], .05)
        for k in range(5): a = rg.uniform(0, 6.28); S.catena([(0, 0, 2.0 + .0 * k), (.08 * np.cos(a), .08 * np.sin(a), 2.14), (.16 * np.cos(a), .16 * np.sin(a), 2.22 + .04 * k)], [.06, .035, .008], .03)
    return S.mesh(.022, lambda G, D: np.where(np.abs(D) < .1, .014 * np.sin(G[:, 2] * 30 + np.sin(G[:, 0] * 9) * 2) * (np.abs(G[:, 0]) > .35) + .012 * np.sin(G[:, 0] * 31 + G[:, 2] * 12) * np.sin(G[:, 1] * 33 - G[:, 2] * 24), 0))
def marzocco():
    S = Sdf(.05); S.ell((0, .22, .26), (.21, .24, .24)); S.catena([(0, .18, .32), (0, .02, .62), (0, -.05, .86)], [.20, .18, .17]); S.ell((0, -.06, .92), (.20, .19, .21)); S.ell((0, -.12, 1.06), (.125, .13, .13)); S.ell((0, -.235, 1.02), (.065, .07, .055), k=.03); S.ell((0, -.225, .965), (.045, .06, .025), k=.015); S.ell((0, -.30, 1.045), (.03, .015, .017), k=.01)
    for q in (-1, 1): S.catena([(.12 * q, -.02, .62), (.13 * q, -.12, .34), (.13 * q, -.12, .07 if q < 0 else .42)], [.08, .06, .05], .04); S.ell((.13 * q, -.17, .045 if q < 0 else .42), (.06, .09, .045), k=.03); S.catena([(.17 * q, .20, .26), (.21 * q, -.02, .30), (.19 * q, .06, .06)], [.14, .09, .055], .04); S.ell((.19 * q, -.04, .04), (.06, .11, .04), k=.03); S.ell((.095 * q, -.09, 1.17), (.03, .022, .036), k=.015); S.ell((.05 * q, -.225, 1.085), (.016, .02, .013), k=.01, togli=True); S.ell((.05 * q, -.20, 1.115), (.035, .03, .02), k=.015)
    S.ell((.14, -.22, .22), (.15, .035, .22), k=.01); S.ell((0, .08, -.0), (.30, .40, .035), k=.02); return S.mesh(.011, lambda G, D: np.where((np.abs(D) < .06) & (G[:, 2] > .62) & (G[:, 1] > -.2) & (G[:, 2] < 1.18), .013 * np.sin(G[:, 2] * 42 + np.sin(G[:, 0] * 25) * 1.5) * np.sin(np.arctan2(G[:, 0], G[:, 1]) * 11), 0))
def giuditta():
    S = Sdf(.025); J = fk((0, .10, .62), (0, -.06, 1), (-.05, -.25, 1), al=((.55, -.45, -.65), (-.45, -.85, -.35)), ar=((-.65, .25, .75), (.15, .25, 1)), s=.98); nudo(S, J, donna=True, capelli=False); veste(S, J, (0, .13, .12), 1.0); S.ell(J["t"] + [0, .02, .02], (.058, .06, .06), k=.02); h = J["br"][3]; S.catena([h, h + [.10, .06, .03], h + [.24, .12, -.02]], [.011, .012, .004], .004)
    H = Sdf(.03); K = fk((0, -.14, .27), (.05, -.12, 1), (.65, -.3, .5), al=((.35, -.1, -1), (.1, -.2, -1)), ar=((-.5, -.1, -1), (-.1, -.3, -1)), ll=((.45, -1, -.05), (.1, .2, -1)), lr=((-.45, -1, -.05), (-.1, .2, -1)), s=.88); nudo(H, K, barba=True); H.ell((0, -.02, .09), (.25, .22, .10)); return [S.mesh(.008, PIEGHE(70, .0075, .1, .95)), H.mesh(.009)]
def sabine():
    B = corpo(testa=True, zoccolo=False, tronco=False, sin=(-118, -12, 0), avamb=(-10, 0, -20), destra=(-128, 14, 0), des_av=(-24, 0, 0)); B = sposta(B, (0, 0, .05), .98); W = Sdf(.025); J = fk((.20, .00, 1.02), (.42, .02, 1), (-.35, .15, 1), al=((.55, .15, 1), (.1, -.1, 1)), ar=((-.7, .25, .5), (-.55, .0, .85)), ll=((.10, -.75, -.75), (-.25, .55, -1)), lr=((-.35, -.75, -.50), (-.1, .45, -1)), s=.92, asse=(.75, .55, -.2)); nudo(W, J, donna=True)
    V = Sdf(.03); K = fk((.18, -.10, .25), (.05, -.05, 1), (.35, -.2, .8), al=((.55, -.35, .55), (-.6, -.25, .8)), ar=((-.5, -.3, .1), (-.3, -.5, .8)), ll=((.45, -1, -.12), (-.1, .55, -1)), lr=((-.55, -.75, .22), (.1, .5, -1)), s=.90); nudo(V, K, barba=True); V.ell((.18, .02, .04), (.27, .28, .07)); return [B, W.mesh(.0085), V.mesh(.009)]
def nesso():
    Y = lambda f, z, x=0.: (x, -f, z); C = Sdf(.07); C.ell(Y(.30, .58), (.20, .24, .24)); C.ell(Y(-.10, .52), (.21, .42, .22)); C.ell(Y(-.52, .52), (.22, .28, .25))
    for l in (-1, 1): C.catena([Y(.36, .5, .14 * l), Y(.62, .36 + .1 * l, .16 * l), Y(.44, .10 + .05 * l, .16 * l), Y(.52, .05, .16 * l)], [.10, .06, .038, .045], .03); C.catena([Y(-.55, .45, .15 * l), Y(-.30, .36, .19 * l), Y(-.58, .20, .19 * l), Y(-.44, .05, .19 * l)], [.15, .09, .05, .045], .03)
    C.catena([Y(-.76, .62), Y(-.95, .48), Y(-.92, .2)], [.05, .06, .02], .03); J = fk(Y(.36, .70), (.15, .55, .75), (.2, .75, .45), al=((.6, .3, -.5), (.2, -.4, -.8)), ar=((-.5, -.2, .6), (.1, .5, .9)), s=1.12); J["gl"] = J["gr"] = tuple(np.array(Y(.34, .55)) + np.array([0, 0, -.01 * i]) for i in range(4)); nudo(C, J, barba=True); C.ell(Y(-.1, .06), (.42, .75, .07), k=.05)
    B = corpo(testa=True, zoccolo=False, tronco=False, sin=(-30, 20, 0), avamb=(-20, 0, 0), destra=(-158, 10, 0), des_av=(-42, 0, 0), gamba=(-26, 18, 0, 0)); V = B[0]; i = np.argmax(V[:, 2]); m = V[i]; B = sposta(B, (.34, .10, .06), 1.18, (0, 0, -70), (.19, .15, .06)); c = Sdf(.02); h = B[0][np.argmax(B[0][:, 2])]; c.cap(h + [.02, 0, -.03], h + [-.12, .34, .10], .018, .045); return [C.mesh(.015), B, c.mesh(.01)]
def menelao():
    B = corpo(testa=True, zoccolo=False, tronco=False, sin=(-8, -6, 0), avamb=(18, 0, -30), destra=(-26, 0, 0), des_av=(-16, 0, 34), gamba=(-30, -24, -10, -10)); el = Sdf(.012); el.ell((.185, .14, .965), (.062, .078, .055)); el.catena([(.185, .05, 1.02), (.185, .14, 1.065), (.185, .24, 1.0), (.185, .27, .90)], [.012, .02, .02, .012], .01); P = Sdf(.03); J = fk((.23, -.16, .20), (-.12, -.10, 1), (-.75, -.3, .25), al=((.55, -.2, -.9), (.1, -.2, -1)), ar=((-.5, -.2, -1), (0, -.1, -1)), ll=((.35, -1, -.18), (.15, -.8, -.45)), lr=((-.25, -1, -.10), (-.05, -.7, -.65)), s=.95); nudo(P, J); P.ell((.18, .02, .04), (.27, .34, .06)); return [B, el.mesh(.006), P.mesh(.009)]
def polissena():
    B = corpo(testa=True, zoccolo=False, tronco=False, sin=(-30, -14, 0), avamb=(-8, 0, -22), destra=(-150, 0, 0), des_av=(-30, 0, 0), gamba=(-22, -12, -12, -8)); el = Sdf(.012); el.ell((.185, .14, .965), (.060, .075, .053)); el.catena([(.185, .05, 1.02), (.185, .14, 1.07), (.185, .25, 1.0)], [.01, .018, .012], .01); W = Sdf(.025); J = fk((.38, -.02, .72), (.30, -.05, 1), (.6, -.1, .7), al=((.7, .1, .7), (.3, -.1, 1)), ar=((-.6, .3, .3), (-.5, -.3, .3)), ll=((.35, -.5, -.85), (.3, .2, -1)), lr=((.05, -.6, -.75), (.25, .2, -1)), s=.90); nudo(W, J, donna=True); veste(W, J, (.62, -.12, .22), .75)
    E = Sdf(.03); K = fk((.10, -.36, .34), (.15, .10, 1), (.3, .3, .9), al=((.5, .2, .75), (.1, .5, .7)), ar=((-.3, .5, .6), (.1, .6, .6)), s=.86); nudo(E, K, donna=True, capelli=False); veste(E, K, (.02, -.42, .08), 1.05); D_ = Sdf(.03); Q_ = fk((.32, .30, .10), (1, .1, .08), (1, -.2, -.1), al=((.2, -.8, .1), (.5, -.6, -.3)), ar=((.4, .6, -.2), (.8, .1, -.1)), ll=((-1, -.1, .1), (-1, .1, -.12)), lr=((-1, .15, .35), (-.5, .1, -1)), s=.9, asse=(0, -1, .2)); nudo(D_, Q_); D_.ell((.25, .0, .02), (.52, .50, .06)); return [B, el.mesh(.006), W.mesh(.009, PIEGHE(55, .007, .1, .85)), E.mesh(.010, PIEGHE(55, .007, 0, .5)), D_.mesh(.011)]
def TESTA_DAVID(c):
    """la testa vera del David (calco SMK KAS2232): via il busto, girata verso la sua sinistra"""
    V, F = taglia(*stl("KAS2232"), lambda q: (q[:, 2] > .285 + (q[:, 0] - .30) * .22) & ~((q[:, 2] < .37) & ((q[:, 1] < .175) | (q[:, 1] > .555))) & ~((q[:, 0] > .615) & (q[:, 2] < .42))); return sposta((V, F), c, .236, (0, 0, 90), (.47, .37, .33))
FARE = dict(david=(david, 10000), perseo=(perseo, 10000), nettuno=(nettuno, 8000), ercole=(ercole, 9000), cavallo=(cavallo, 14000), leone=(leone, 5000), porcellino=(porcellino, 14000), profeta=(profeta, 3000), profeta2=(profeta2, 3000), apollo=(apollo, 7000), togato=(togato, 3000), matrona_l=(matrona_l, 2200), dante_l=(dante_l, 3000), lorenzo_l=(lorenzo, 3200), lorenzo=(lorenzo, 5000), testacavallo=(testacavallo, 2600), satiro=(satiro, 2200), fiume=(fiume, 2600), allegoria=(allegoria, 3200), fanciullo=(fanciullo, 1600), mostri=(mostri, 6000), marzocco=(marzocco, 4000), giuditta=(giuditta, 7000), sabine=(sabine, 13000), nesso=(nesso, 9000), menelao=(menelao, 9000), polissena=(polissena, 13000), matrona_a=(matrona_a, 4500), matrona_b=(matrona_b, 4500), dante=(dante, 9000))
def alleggerisci(P, n, nt=0):
    """ogni pezzo ha la sua parte di triangoli, secondo la superficie: altrimenti i dettagli delle scansioni li prendono tutti"""
    area = lambda V, F: float(np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum()) / 2
    a = [area(*m) ** .8 * (1.0 + .5 * (len(m[1]) > 1.5e5)) for m in P]; T = []
    for i, (m, w) in enumerate(zip(P, a)):
        V, F = m; k = 700 if i >= len(P) - nt else int((n - 700 * nt) * w / sum(a[:len(a) - nt])); N = normali(V, F); v, f = fs.simplify(V.astype(np.float32), F.astype(np.int32), max(0., 1 - k / len(F))) if len(F) > k else (V, F); d, i = cKDTree(V).query(v, k=4); w_ = 1 / (d + 1e-4); q = (N[i] * w_[..., None]).sum(1); q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); g = normali(v, f); s = (q * g).sum(1) < .1; q[s] = g[s]; T.append((v, f, q))
    V, F = unisci(*[t[:2] for t in T]); return V, F, np.concatenate([t[2] for t in T])
def ombra(V, N, F, hi, k=72, passi=26):
    """quanto cielo vede ogni punto: scuro nelle pieghe, chiaro dove sporge"""
    P = hi; lo = P.min(0) - .02; e = np.ptp(P, 0).max(); g = 110; vx = e * 1.06 / g; O_ = np.zeros((g + 2,) * 3, bool); q = ((P - lo) / vx).astype(int); O_[q[:, 0], q[:, 1], q[:, 2]] = True; i = np.arange(k) + .5; ph = np.arccos(1 - 2 * i / k); th = np.pi * (1 + 5 ** .5) * i; S = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]; r = np.zeros(len(V)); t = np.zeros(len(V))
    for d in S:
        c = N @ d; w = np.clip(c, 0, 1) * (1.25 if d[2] > 0 else .75); ok = w > 0; l = np.ones(len(V))
        for j in range(1, passi):
            p = V + N * vx * 1.7 + d * vx * (j ** 1.12 + .6); u = ((p - lo) / vx).astype(int); m = ((u >= 0) & (u < g + 2)).all(1) & ok; h = np.zeros(len(V), bool); h[m] = O_[u[m, 0], u[m, 1], u[m, 2]]; l[h] = 0
        r += l * w; t += w
    return r / np.maximum(t, 1e-6)
if __name__ == "__main__":
    R = []
    for k in sys.argv[1:] or list(FARE):
        TESTE.clear(); f, n = FARE[k]; P = f(); P = P if isinstance(P, list) else [P]; nt = len(TESTE); P = [taglia(*m, lambda c: c[:, 2] > .004) for m in P] + TESTE; n += 500 * nt; M = unisci(*P); V, F, N = alleggerisci(P, n, nt); a = ombra(V, N, F, M[0]); np.savez_compressed(f"{O}/{k}.npz", V=V, F=F, N=N, a=a); print(k, len(M[1]), "->", len(F), "ombra", round(float(a.mean()), 2), flush=True); r = np.hstack([disegna(V, F, N, g, 420, .25 + .75 * a) for g in (180, 225, 270, 0)]); r = Image.fromarray(r.astype(np.uint8)); ImageDraw.Draw(r).text((8, 8), k, fill=255); R.append(np.array(r))
    m = (len(R) + 1) // 2; W = np.zeros((420 * m, 3360), np.uint8)
    for i, r in enumerate(R): W[420 * (i // 2):420 * (i // 2 + 1), 1680 * (i % 2):1680 * (i % 2 + 1)] = r
    Image.fromarray(W).save(os.environ.get("FOTO", f"{Q}/foto/statue_pose.jpg"), quality=90)
