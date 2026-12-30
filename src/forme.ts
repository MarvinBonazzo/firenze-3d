import * as T from 'three'
// Piccolo costruttore di oggetti: scatole, cilindri e solidi torniti con colore, materiale e parte animata.
// Materiali: 0 opaco, 1 tinta A, 2 tinta B, 3 metallo, 4 vetro, 5 luce calda di notte, 6 luce rossa, 7 faro, 8 fogliame, 9 dorato
export type Mat = 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9
export class Forma {
  P: number[] = []; N: number[] = []; C: number[] = []; I: number[] = []; n = 0; parte = 0; m = new T.Matrix4(); private pila: T.Matrix4[] = []
  su(x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) { this.pila.push(this.m.clone()); this.m.multiply(new T.Matrix4().compose(new T.Vector3(x, y, z), new T.Quaternion().setFromEuler(new T.Euler(rx, ry, rz)), new T.Vector3(1, 1, 1))); return this }
  giu() { this.m = this.pila.pop()!; return this }
  private v(p: T.Vector3, q: T.Vector3, c: number, m: number) { p.applyMatrix4(this.m); q.transformDirection(this.m); this.P.push(p.x, p.y, p.z); this.N.push(q.x, q.y, q.z); this.C.push((c >> 16) & 255, (c >> 8) & 255, c & 255, m * 16 + this.parte); return this.n++ }
  scatola(x: number, y: number, z: number, w: number, h: number, d: number, c = 0xffffff, m: Mat = 0, st = 1, sd = st) {       // st, sd: rastremazione in alto
    const a = w / 2, b = h / 2, e = d / 2, q = [[-a, -b, -e], [a, -b, -e], [a, -b, e], [-a, -b, e], [-a * st, b, -e * sd], [a * st, b, -e * sd], [a * st, b, e * sd], [-a * st, b, e * sd]].map(p => new T.Vector3(p[0] + x, p[1] + y, p[2] + z))
    for (const f of [[0, 1, 2, 3], [7, 6, 5, 4], [4, 5, 1, 0], [5, 6, 2, 1], [6, 7, 3, 2], [7, 4, 0, 3]]) {
      const n = q[f[1]].clone().sub(q[f[0]]).cross(q[f[2]].clone().sub(q[f[0]])).normalize(), k = f.map(i => this.v(q[i].clone(), n.clone(), c, m)); this.I.push(k[0], k[1], k[2], k[0], k[2], k[3])
    } return this
  }
  // solido di rotazione attorno a y; prof = [raggio, quota]; sx, sz schiacciano la sezione
  tornio(x: number, y: number, z: number, prof: number[][], k = 8, c = 0xffffff, m: Mat = 0, sx = 1, sz = 1) {
    const r0 = this.n, q = prof.length
    for (let i = 0; i < q; i++) { const a = prof[Math.max(i - 1, 0)], b = prof[Math.min(i + 1, q - 1)], dr = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dr, dy) || 1
      for (let j = 0; j <= k; j++) { const t = j / k * 2 * Math.PI, s = Math.sin(t), o = Math.cos(t); this.v(new T.Vector3(x + o * prof[i][0] * sx, y + prof[i][1], z + s * prof[i][0] * sz), new T.Vector3(o * dy / l / sx, -dr / l, s * dy / l / sz).normalize(), c, m) } }
    for (let i = 0; i < q - 1; i++) for (let j = 0; j < k; j++) { const a = r0 + i * (k + 1) + j, b = a + k + 1; this.I.push(a, b, a + 1, a + 1, b, b + 1) } return this
  }
  tubo(a: number[], b: number[], r0: number, r1 = r0, k = 6, c = 0xffffff, m: Mat = 0) {
    const A = new T.Vector3(...a as [number, number, number]), d = new T.Vector3(...b as [number, number, number]).sub(A), l = d.length(), qt = new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d.clone().normalize())
    this.pila.push(this.m.clone()); this.m.multiply(new T.Matrix4().compose(A, qt, new T.Vector3(1, 1, 1))); this.tornio(0, 0, 0, [[.001, 0], [r0, 0], [r1, l], [.001, l]], k, c, m); return this.giu()
  }
  arto(a: number[], b: number[], r0: number, r1: number, c: number, m: Mat = 0, k = 7) {                                                                 // tubo con estremita' tonde
    const A = new T.Vector3(...a as [number, number, number]), d = new T.Vector3(...b as [number, number, number]).sub(A), l = d.length(), qt = new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d.clone().normalize())
    this.pila.push(this.m.clone()); this.m.multiply(new T.Matrix4().compose(A, qt, new T.Vector3(1, 1, 1))); this.tornio(0, 0, 0, [[.001, -r0 * .8], [r0 * .75, -r0 * .55], [r0, 0], [(r0 + r1) / 2 * 1.04, l * .5], [r1, l], [r1 * .7, l + r1 * .5], [.001, l + r1 * .75]], k, c, m); return this.giu()
  }
  ruota(x: number, y: number, z: number, r: number, w: number, c = 0x1a1a1a, asse: 'x' | 'z' = 'z', piena = true) {
    this.su(x, y, z, asse === 'z' ? Math.PI / 2 : 0, 0, asse === 'x' ? Math.PI / 2 : 0)
    if (piena) { this.tornio(0, 0, 0, [[.001, -w / 2], [r * .6, -w / 2], [r * .62, -w * .45], [r * .9, -w / 2], [r, -w * .3], [r, w * .3], [r * .9, w / 2], [r * .62, w * .45], [r * .6, w / 2], [.001, w / 2]], 14, c); this.tornio(0, 0, 0, [[.001, -w * .53], [r * .58, -w * .53]], 10, 0x8a8d90, 3); this.tornio(0, 0, 0, [[r * .58, w * .53], [.001, w * .53]], 10, 0x8a8d90, 3) }
    else { this.tornio(0, 0, 0, [[r - w, 0], [r, -w], [r + w, 0], [r, w], [r - w, 0]], 16, c); for (let i = 0; i < 6; i++) { const t = i / 6 * Math.PI * 2; this.tubo([0, 0, 0], [Math.cos(t) * r, 0, Math.sin(t) * r], .006, .006, 3, 0xb0b2b5, 3) } }
    return this.giu()
  }
  carta(p: T.Vector3, r: T.Vector3, u: T.Vector3, n: T.Vector3, c: number, uv: number) {                                                                 // foglia: quad con uv nascosti in parte/colore
    const q = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => { this.parte = uv * 4 + (a > 0 ? 1 : 0) + (b > 0 ? 2 : 0); return this.v(p.clone().addScaledVector(r, a).addScaledVector(u, b), n.clone(), c, 8) }); this.parte = 0; this.I.push(q[0], q[1], q[2], q[0], q[2], q[3]); return this
  }
  geo() {
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(this.P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(this.N, 3))
    const c = new T.BufferAttribute(new Uint8Array(this.C), 4, true); g.setAttribute('aC', c); g.setIndex(this.I); return g
  }
}

// ------------------------------------------------ arredi
const LEG = 0x6b4a2e, VERDE = 0x1e2725, FER = 0x3a3d3f
export const panchina = () => { const f = new Forma(); for (const x of [-.75, .75]) f.scatola(x, .22, 0, .12, .44, .42, 0x8d8a82).scatola(x, .62, -.2, .07, .5, .06, FER, 3); for (const z of [-.14, 0, .14]) f.scatola(0, .46, z, 1.9, .045, .11, LEG); for (const y of [.64, .8]) f.scatola(0, y, -.23, 1.9, .1, .035, LEG); return f }
export function bici(f = new Forma(), ruote = 0) {                       // avanti = +z
  const R = .34, t = f.parte; f.parte = ruote ? 10 : t; f.ruota(0, R, -.52, R - .02, .022, 0x1c1c1c, 'x', false); f.parte = ruote ? 11 : t; f.ruota(0, R, .54, R - .02, .022, 0x1c1c1c, 'x', false); f.parte = t
  const S = [0, .92, -.2], B = [0, .3, -.06], H = [0, .84, .36], A = [0, R, -.52], D = [0, R, .54]
  f.tubo(S, B, .018, .018, 6, 0xffffff, 1).tubo(B, H, .021, .021, 6, 0xffffff, 1).tubo([0, .82, -.17], H, .018, .018, 6, 0xffffff, 1).tubo(B, A, .012, .012, 5, 0xffffff, 1).tubo([0, .8, -.17], A, .01, .01, 5, 0xffffff, 1).tubo([0, .96, .33], [0, .7, .41], .02, .02, 6, FER, 3)
  for (const x of [-.04, .04]) f.tubo([x, .72, .41], [x, R, .54], .011, .011, 5, FER, 3)
  f.tubo([-.27, 1.0, .24], [0, .97, .33], .012, .012, 5, FER, 3).tubo([.27, 1.0, .24], [0, .97, .33], .012, .012, 5, FER, 3).scatola(0, .95, -.22, .15, .05, .26, 0x3b2a20).scatola(0, .82, .52, .3, .2, .24, 0x8a6a45).tubo([0, .3, -.06], [.09, .16, -.02], .01, .01, 4, FER, 3)
  f.parte = 0; f.scatola(0, .68, .46, .07, .07, .06, 0xfff0d0, 7).scatola(0, .62, -.72, .06, .05, .03, 0xc03020, 6); return f
}
/** Manubrio visto da chi pedala: origine sull'attacco, avanti = +z. Braccia sottili come lo stickman. */
export function manubrio() {
  const f = new Forma(), CR = 0xc9ccd0, CU = 0x6e4426, VIM = 0xa9824f, VIM2 = 0x8d6a3e, NE = 0x17181b
  const curva = (P: number[][], r: number, c: number, m: Mat, k = 9) => { for (let i = 0; i < P.length - 1; i++) f.arto(P[i], P[i + 1], r, r, c, m, k) }
  f.tubo([0, -.34, .10], [0, .0, 0], .017, .017, 12, 0xffffff, 1).tubo([0, -.05, .012], [0, .012, 0], .021, .021, 14, CR, 3).tubo([0, .012, -.002], [0, .03, .03], .014, .014, 10, CR, 3)
  for (const s of [-1, 1]) {
    curva([[0, .034, .036], [s * .07, .036, .040], [s * .14, .052, .030], [s * .20, .066, -.004], [s * .245, .068, -.055], [s * .268, .064, -.115]], .0112, CR, 3)
    f.arto([s * .262, .065, -.098], [s * .292, .058, -.212], .0165, .0175, CU, 0, 12); f.tubo([s * .2915, .058, -.211], [s * .2935, .0575, -.219], .0195, .0195, 12, 0x3a2414)
    for (let i = 0; i < 5; i++) { const t = .14 + i * .17; f.tubo([s * (.262 + .030 * t), .065 - .007 * t, -.098 - .114 * t], [s * (.262 + .030 * (t + .02)), .065 - .007 * t, -.098 - .114 * (t + .02)], .0182, .0182, 12, 0x54331b) }
    curva([[s * .222, .058, -.012], [s * .262, .044, -.052], [s * .286, .036, -.118], [s * .300, .034, -.168]], .0052, CR, 3, 7); f.scatola(s * .222, .062, -.014, .022, .020, .030, 0x2b2d30, 3)                            // leva del freno
    curva([[s * .214, .058, .010], [s * .17, .075, .085], [s * .08, .045, .128], [s * .02, -.06, .10]], .0030, 0x1b1c1e, 0, 6)                                                                                       // filo del freno
    f.arto([s * .279, .078, -.150], [s * .272, .066, -.128], .021, .017, NE, 0, 12); f.arto([s * .281, .076, -.158], [s * .245, .02, -.42], .0175, .019, NE, 0, 12); f.arto([s * .245, .02, -.42], [s * .20, .10, -.80], .019, .024, NE, 0, 12)     // mano e braccio
    f.arto([s * .292, .072, -.128], [s * .287, .044, -.118], .0085, .0075, NE, 0, 8); f.arto([s * .262, .080, -.128], [s * .250, .052, -.106], .0085, .0075, NE, 0, 8)
  }
  f.tornio(-.135, .066, .026, [[.030, -.008], [.033, .0], [.031, .013], [.023, .023], [.010, .028], [.001, .029]], 20, 0xd8b257, 3).tornio(-.135, .092, .026, [[.005, 0], [.005, .006], [.001, .009]], 8, CR, 3).tubo([-.105, .066, .020], [-.078, .062, .006], .004, .006, 7, 0x2b2d30, 3)    // campanello
  // cestino di vimini
  const X = .165, Y0 = -.17, Y1 = .035, Z0 = .115, Z1 = .345, st = .84
  for (let j = 0; j <= 7; j++) { const t = j / 7, k = st + (1 - st) * t, y = Y0 + (Y1 - Y0) * t, x = X * k, a = (Z0 + Z1) / 2 - (Z1 - Z0) / 2 * k, b = (Z0 + Z1) / 2 + (Z1 - Z0) / 2 * k, r = j === 7 ? .0095 : .0062, c = j === 7 ? VIM2 : j & 1 ? VIM : 0x9c7645; f.arto([-x, y, a], [x, y, a], r, r, c, 0, 7); f.arto([-x, y, b], [x, y, b], r, r, c, 0, 7); f.arto([-x, y, a], [-x, y, b], r, r, c, 0, 7); f.arto([x, y, a], [x, y, b], r, r, c, 0, 7) }
  const cz = (Z0 + Z1) / 2, dz = (Z1 - Z0) / 2; for (let i = 0; i <= 8; i++) { const x = -X + 2 * X * i / 8; for (const s of [-1, 1]) f.tubo([x * st, Y0, cz + s * dz * st], [x, Y1, cz + s * dz], .0042, .0042, 5, VIM2) } for (let i = 1; i < 6; i++) { const z = -dz + 2 * dz * i / 6; for (const s of [-1, 1]) f.tubo([s * X * st, Y0, cz + z * st], [s * X, Y1, cz + z], .0042, .0042, 5, VIM2) }
  f.scatola(0, Y0 + .002, cz, X * 2 * st, .008, dz * 2 * st, 0x7d5c34); f.tornio(.05, Y0 + .01, cz + .01, [[.001, 0], [.052, .012], [.060, .055], [.040, .10], [.001, .112]], 14, 0xc8562c).tornio(-.055, Y0 + .01, cz - .02, [[.001, 0], [.048, .010], [.054, .048], [.036, .088], [.001, .098]], 14, 0xd9a441)                 // due arance e un pane
  f.tubo([-.09, Y0 + .02, cz + .06], [-.02, Y1 + .12, cz + .02], .026, .022, 12, 0xc9975a); f.tornio(-.018, Y1 + .118, cz + .02, [[.022, 0], [.014, .02], [.001, .026]], 12, 0xb98246)
  f.su(0, -.06, .105, Math.PI / 2, 0, 0); f.tornio(0, 0, 0, [[.001, -.04], [.028, -.03], [.040, .0], [.042, .012]], 16, CR, 3); f.giu()
  // parafango e ruota davanti
  const R = .35, yr = -.72, zr = .245; for (let i = 0; i < 13; i++) { const a = -.55 + i * .16, b = a + .16; f.tubo([0, yr + Math.cos(a) * R, zr + Math.sin(a) * R], [0, yr + Math.cos(b) * R, zr + Math.sin(b) * R], .024, .024, 8, 0xffffff, 1) }
  f.ruota(0, yr, zr, .325, .020, 0x1c1c1c, 'x', false); for (const x of [-.05, .05]) f.tubo([x * .6, -.34, .10], [x, yr, zr], .010, .008, 7, CR, 3)
  return f
}
export function motorino() {
  const f = new Forma(); f.ruota(0, .24, -.58, .24, .11, 0x1a1a1a, 'x').ruota(0, .24, .62, .24, .11, 0x1a1a1a, 'x')
  f.scatola(0, .5, -.44, .34, .42, .8, 0xffffff, 1, .8, .9).scatola(0, .3, .1, .36, .1, .6, 0xffffff, 1).scatola(0, .62, .42, .42, .66, .12, 0xffffff, 1, .72).scatola(0, .78, -.38, .3, .1, .78, 0x2a211d).tubo([0, .24, .62], [0, 1.0, .4], .035, .035, 6, 0x777a7d, 3)
  f.tubo([-.32, 1.02, .3], [.32, 1.02, .3], .018, .018, 5, 0x222222).scatola(0, 1.0, .42, .26, .16, .14, 0xffffff, 1).scatola(0, 1.0, .5, .14, .1, .03, 0xfff4dc, 4).scatola(0, .62, -.86, .16, .06, .03, 0xb02018, 6).scatola(0, .96, -.8, .34, .28, .3, 0x202122).tubo([.32, 1.02, .3], [.38, 1.24, .32], .008, .008, 4, FER, 3).scatola(.39, 1.27, .32, .12, .08, .02, 0x99a0a6, 3); return f
}
export function tavolo() { const f = new Forma(); f.tornio(0, 0, 0, [[.001, 0], [.22, 0], [.22, .03], [.03, .05], [.03, .7], [.36, .71], [.36, .74], [.001, .74]], 12, 0x4a4238); f.scatola(0, .755, 0, .5, .02, .5, 0xf4efe4).tornio(0, .77, 0, [[.03, 0], [.035, .08], [.001, .08]], 6, 0xffb060, 5)
  for (const a of [0, Math.PI]) { f.su(0, 0, 0, 0, a, 0); f.scatola(0, .45, .62, .4, .04, .4, 0xffffff, 1).scatola(0, .72, .81, .4, .42, .03, 0xffffff, 1); for (const x of [-.17, .17]) for (const z of [.45, .79]) f.scatola(x, .22, z, .03, .44, .03, FER, 3); f.giu() } return f }
export function ombrellone() { const f = new Forma(); f.scatola(0, .05, 0, .6, .1, .6, 0x77736a).tubo([0, 0, 0], [0, 2.55, 0], .03, .03, 6, LEG); f.tornio(0, 2.15, 0, [[1.75, -.02], [1.72, 0], [.9, .28], [.001, .55]], 4, 0xf2e8d2, 1).tornio(0, 2.15, 0, [[.001, .5], [.88, .24], [1.7, -.03]], 4, 0xcfc4ac, 1).tornio(0, 1.95, 0, [[1.74, 0], [1.76, .2]], 4, 0xffffff, 1).tornio(0, 2.05, 0, [[.05, 0], [.07, .08], [.001, .12]], 6, 0xffc27a, 5); return f }
// superficie liscia tesa fra file di punti (righe lungo z, colonne lungo il profilo): normali calcolate sulle differenze
function telo(f: Forma, G: number[][][], c: number, m: Mat, chiari?: (i: number, j: number) => boolean) {
  const a = f as any, V = (p: number[]) => new T.Vector3(p[0], p[1], p[2]), R = G.length, K = G[0].length, id: number[][] = []
  for (let i = 0; i < R; i++) { id.push([]); for (let j = 0; j < K; j++) { const u = V(G[Math.min(i + 1, R - 1)][j]).sub(V(G[Math.max(i - 1, 0)][j])), v = V(G[i][Math.min(j + 1, K - 1)]).sub(V(G[i][Math.max(j - 1, 0)])); let n = v.cross(u); if (n.lengthSq() < 1e-9) n = new T.Vector3(0, 1, 0); id[i].push(a.v(V(G[i][j]), n.normalize(), c, m)) } }
  for (let i = 0; i < R - 1; i++) for (let j = 0; j < K - 1; j++) if (!chiari || chiari(i, j)) f.I.push(id[i][j], id[i][j + 1], id[i + 1][j], id[i + 1][j], id[i][j + 1], id[i + 1][j + 1])
}
const curva = (P: number[][], t: number) => { let i = 0; while (i < P.length - 2 && t > P[i + 1][0]) i++; const [a, x] = P[i], [b, y] = P[i + 1]; let q = Math.min(1, Math.max(0, (t - a) / (b - a))); q = q * q * (3 - 2 * q) * .55 + q * .45; return x + (y - x) * q }
export function auto(tipo = 0, guida = false) {              // avanti = +z
  const f = new Forma(), L = [3.65, 4.25, 4.7][tipo], W = [1.66, 1.78, 1.86][tipo], R = .315, zz = [-L / 2 + .68, L / 2 - .80]
  // profili lungo l'auto (t da -1 dietro a 1 davanti): spalla, tetto, mezza larghezza, fondo
  const SP = [[[-1, .78], [-.9, .95], [-.3, .93], [.42, .93], [.6, .90], [.9, .74], [1, .56]], [[-1, .80], [-.93, .97], [-.3, .92], [.38, .93], [.55, .90], [.9, .74], [1, .56]], [[-1, .85], [-.95, 1.04], [0, 1.0], [.45, 1.0], [.62, .96], [.93, .80], [1, .60]]][tipo]
  const TE = [[[-.96, .93], [-.80, 1.33], [-.45, 1.47], [0, 1.49], [.16, 1.44], [.52, .93]], [[-.97, .95], [-.74, 1.30], [-.42, 1.44], [0, 1.46], [.12, 1.42], [.47, .93]], [[-.985, 1.02], [-.90, 1.62], [-.5, 1.76], [.05, 1.76], [.20, 1.68], [.56, 1.0]]][tipo]
  const LA = [[-1, .70], [-.93, .88], [-.75, .97], [-.3, 1], [.4, 1], [.78, .95], [.94, .84], [1, .62]], FO = [[-1, .42], [-.93, .26], [-.8, .20], [.8, .20], [.94, .24], [1, .38]]
  const n = 26, T_ = Array.from({ length: n + 1 }, (_, i) => -1 + 2 * i / n)
  for (const s of [-1, 1]) {
    const o = (g: number[][]) => { const q = g.map(p => [p[0] * s, p[1], p[2]]); return s > 0 ? q : q.reverse() }
    telo(f, T_.map(t => { const w = W / 2 * curva(LA, t), y0 = curva(FO, t), y1 = curva(SP, t), z = t * L / 2, h = y1 - y0; return o([[w * .86, y0, z], [w * .975, y0 + h * .10, z], [w, y0 + h * .40, z], [w * .985, y0 + h * .66, z], [w * .995, y0 + h * .74, z], [w * .955, y1 - .02, z], [w * .88, y1 + .012, z]]) }), 0xffffff, 1)
    const t0 = TE[0][0], t1 = TE[TE.length - 1][0], S = Array.from({ length: 15 }, (_, i) => t0 + (t1 - t0) * i / 14)
    telo(f, S.map(t => { const w = W / 2 * curva(LA, t), y1 = curva(SP, t), y = Math.max(curva(TE, t), y1 + .012), k = Math.min(1, (y - y1) / .5), z = t * L / 2; return o([[w * .88, y1 + .010, z], [w * (.88 - .07 * k), y1 + (y - y1) * .5, z], [w * (.88 - .17 * k), y1 + (y - y1) * .90, z]]) }), 0x0d1216, 4)
    telo(f, S.map(t => { const w = W / 2 * curva(LA, t), y1 = curva(SP, t), y = Math.max(curva(TE, t), y1 + .012), k = Math.min(1, (y - y1) / .5), z = t * L / 2, q = w * (.88 - .17 * k); return o([[q, y1 + (y - y1) * .90, z], [q * .93, y - .015 * k, z], [q * .5, y + .012 * k, z], [0, y + .02 * k, z]]) }), 0xffffff, 1, i => { const t = (S[i] + S[i + 1]) / 2; return t > TE[1][0] + .03 && t < TE[4][0] })
    telo(f, S.map(t => { const w = W / 2 * curva(LA, t), y1 = curva(SP, t), y = Math.max(curva(TE, t), y1 + .012), k = Math.min(1, (y - y1) / .5), z = t * L / 2, q = w * (.88 - .17 * k); return o([[q, y1 + (y - y1) * .90, z], [q * .93, y - .015 * k, z], [q * .5, y + .012 * k, z], [0, y + .02 * k, z]]) }), 0x0d1216, 4, i => { const t = (S[i] + S[i + 1]) / 2; return !(t > TE[1][0] + .03 && t < TE[4][0]) })
    // cofano e coda, dalla spalla alla mezzeria
    telo(f, T_.map(t => { const w = W / 2 * curva(LA, t), y1 = curva(SP, t), z = t * L / 2; return o([[w * .88, y1 + .012, z], [w * .6, y1 + .035, z], [0, y1 + .045, z]]) }), 0xffffff, 1, i => { const t = (T_[i] + T_[i + 1]) / 2; return t < t0 + .06 || t > t1 - .06 })
    for (const e of [-1, 1]) { const w = W / 2 * curva(LA, e), y0 = curva(FO, e), y1 = curva(SP, e), h = y1 - y0, pr = [[.86, 0], [.975, .1], [1, .4], [.985, .66], [.995, .74], [.955, .97], [.88, 1.02]], fila = (q: number, dz: number) => o(pr.map(([a, b]) => [w * a * q, y0 + h * b, e * (L / 2 + dz)])); telo(f, e > 0 ? [fila(1, 0), fila(.62, .035), fila(0, .05)] : [fila(0, .05), fila(.62, .035), fila(1, 0)], 0xffffff, 1) }
    // montanti, specchio, maniglie, fascia sottoporta
    const at = (t: number, k: number): number[] => { const w = W / 2 * curva(LA, t), y1 = curva(SP, t), y = Math.max(curva(TE, t), y1), h = Math.min(1, (y - y1) / .5); return [s * w * (.885 - .17 * h * k), y1 + (y - y1) * k * .92, t * L / 2] }
    f.tubo(at(-.02, 0), at(-.02, 1), .03, .028, 4, 0x14181b, 3); f.tubo(at(t1 - .02, 0), at(.17, 1), .026, .03, 4, 0xffffff, 1); f.tubo(at(-.60, 0), at(-.60, 1), .05, .04, 4, 0xffffff, 1)
    f.arto([s * (W / 2 + .03), 1.0, t1 * L / 2 - .30], [s * (W / 2 + .13), 1.03, t1 * L / 2 - .32], .055, .075, 0xffffff, 1, 7); f.scatola(s * W * .497, .80, -.04 * L, .02, .03, .16, 0xc9ccce, 3); f.scatola(s * W * .46, .23, 0, .09, .11, L * .52, 0x17191b)
    for (const z of zz) { f.su(s * (W / 2 * .985 + .004), R + .02, z, 0, 0, s > 0 ? -Math.PI / 2 : Math.PI / 2); f.tornio(0, 0, 0, [[.001, 0], [R + .055, 0], [R + .062, -.10]], 16, 0x0b0c0d); f.giu() }
    f.su(s * W * .335, .66, L / 2 - .13, -.35, s * .42, 0).scatola(0, 0, 0, .36, .13, .10, 0xe9eef0, 7, .92).giu(); f.su(s * W * .375, .80, -L / 2 + .09, 0, -s * .38, 0).scatola(0, 0, 0, .24, .20, .09, 0x8e140f, 6, .9).giu()
  }
  let k = 0; for (const z of zz) for (const x of [-1, 1]) { f.parte = guida ? 10 + (k++ >> 1) : 0; f.ruota(x * (W / 2 - .085), R, z, R, .2, 0x17181a, 'x') } f.parte = 0
  f.scatola(0, .515, L / 2 + .040, W * .40, .055, .03, 0x101214).scatola(0, .40, L / 2 + .030, W * .52, .07, .05, 0x101214).scatola(0, .455, L / 2 + .052, .50, .10, .02, 0xeeeeea).scatola(0, .66, -L / 2 - .045, .50, .11, .03, 0xeeeeea).scatola(0, .46, -L / 2 - .03, W * .52, .09, .05, 0x15181a).scatola(0, .22, 0, W * .82, .06, L * .90, 0x101112); return f
}
export const fioriera = () => { const f = new Forma(); f.tornio(0, 0, 0, [[.001, 0], [.24, 0], [.34, .5], [.38, .5], [.38, .58], [.3, .58], [.001, .52]], 12, 0xb4693f); f.tornio(0, .5, 0, [[.3, 0], [.42, .25], [.36, .55], [.16, .75], [.001, .8]], 9, 0x3f5a2c); return f }
export const cestino = () => new Forma().tornio(0, 0, 0, [[.001, .08], [.2, .08], [.24, .8], [.26, .82], [.24, .86], [.001, .84]], 10, VERDE).tubo([0, 0, -.26], [0, 1.05, -.26], .025, .025, 5, VERDE)
export const fontanella = () => new Forma().tornio(0, 0, 0, [[.001, 0], [.26, 0], [.26, .08], [.16, .12], [.15, .9], [.2, .95], [.17, 1.05], [.07, 1.15], [.05, 1.25], [.001, 1.28]], 10, VERDE).tubo([0, .75, .14], [0, .73, .28], .02, .018, 6, 0xa8864a, 9).tornio(0, 0, .32, [[.001, .02], [.2, .02], [.24, .14], [.2, .14], [.17, .05]], 10, 0x7c7a74)
export function banco() { const f = new Forma(); f.scatola(0, .5, 0, 1.7, .1, 1.5, 0x8a6a48).scatola(0, .25, 0, 1.6, .45, 1.4, 0xffffff, 1); for (const x of [-.85, .85]) for (const z of [-.75, .75]) f.tubo([x, 0, z], [x, 2.2, z], .025, .025, 5, 0x9a9c9c, 3); f.scatola(0, 2.32, 0, 2.1, .06, 1.95, 0xffffff, 1, .8).scatola(0, 2.2, .98, 2.1, .18, .02, 0xffffff, 1); for (let i = 0; i < 9; i++) f.scatola(-.7 + (i % 5) * .35, .66, -.4 + (i % 3) * .4, .28, .2, .3, [0x7a3b22, 0x2c2a28, 0xb98a4a, 0x5c2030, 0x24405c][i % 5]); f.scatola(0, 1.5, -.72, 1.6, 1.2, .04, 0x3a2c22); f.scatola(0, 2.1, 0, .12, .08, .12, 0xffd9a0, 5); return f }
export function lampione(k: number) {
  const f = new Forma()
  const lant = (y: number, x = 0, s = 1) => { f.tornio(x, y, 0, [[.001, 0], [.1 * s, 0], [.11 * s, .03]], 6, VERDE, 3).tornio(x, y + .03, 0, [[.1 * s, 0], [.19 * s, .42 * s]], 6, 0xffe2b0, 5).tornio(x, y + .03 + .42 * s, 0, [[.22 * s, 0], [.12 * s, .14 * s], [.05 * s, .2 * s], [.03 * s, .28 * s], [.001, .32 * s]], 6, VERDE, 3); for (let i = 0; i < 6; i++) { const a = i / 6 * 2 * Math.PI; f.tubo([x + Math.cos(a) * .1 * s, y + .03, Math.sin(a) * .1 * s], [x + Math.cos(a) * .195 * s, y + .45 * s, Math.sin(a) * .195 * s], .008, .008, 3, VERDE, 3) } }
  if (k === 0) { f.tornio(0, 0, 0, [[.001, 0], [.2, 0], [.2, .1], [.14, .2], [.13, .75], [.16, .8], [.075, .95], [.06, 1.1], [.05, 3.4], [.08, 3.45], [.05, 3.55], [.045, 3.95], [.1, 4.0], [.04, 4.04]], 10, VERDE, 3); f.tubo([-.28, 3.5, 0], [.28, 3.5, 0], .018, .018, 5, VERDE, 3); lant(4.04, 0, 1.15) }
  else if (k === 1) { f.tubo([-.62, -.1, 0], [0, .02, 0], .022, .018, 5, VERDE, 3).tubo([-.62, -.55, 0], [-.18, -.08, 0], .014, .012, 4, VERDE, 3).scatola(-.64, -.3, 0, .05, .7, .16, VERDE, 3).tubo([0, .02, 0], [0, -.08, 0], .012, .012, 4, VERDE, 3); lant(-.62, 0, .95) }
  else if (k === 3) {          // candelabro in ghisa a cinque globi, come in Piazza della Repubblica
    f.tornio(0, 0, 0, [[.001, 0], [.42, 0], [.42, .12], [.32, .2], [.3, .5], [.2, .62], [.17, .95], [.22, 1.02], [.12, 1.15], [.085, 1.9], [.11, 1.96], [.075, 2.05], [.06, 3.45], [.13, 3.52], [.07, 3.62], [.05, 4.45], [.1, 4.5], [.001, 4.52]], 12, VERDE, 3)
    const globo = (x: number, y: number, z: number, r: number) => f.tornio(x, y, z, [[.001, 0], [r * .5, .01], [r * .87, r * .5], [r, r], [r * .87, r * 1.5], [r * .5, r * 1.87], [.001, r * 2]], 12, 0xfff0d8, 5)
    for (let i = 0; i < 4; i++) { const a = i / 4 * 2 * Math.PI + .785, c = Math.cos(a), s = Math.sin(a); f.tubo([0, 3.5, 0], [c * .38, 3.4, s * .38], .032, .026, 6, VERDE, 3).tubo([c * .38, 3.4, s * .38], [c * .68, 3.68, s * .68], .026, .022, 6, VERDE, 3).tornio(c * .68, 3.68, s * .68, [[.001, 0], [.09, 0], [.11, .06], [.001, .07]], 8, VERDE, 3); globo(c * .68, 3.74, s * .68, .19) }
    globo(0, 4.51, 0, .23)
  }
  else { f.tornio(0, 0, 0, [[.001, 0], [.16, 0], [.15, .5], [.09, .6], [.055, 8.3], [.001, 8.35]], 8, 0x4a4f4c, 3); f.tubo([0, 8.1, 0], [1.3, 8.5, 0], .035, .03, 6, 0x4a4f4c, 3).scatola(1.45, 8.5, 0, .62, .1, .26, 0x4a4f4c, 3).scatola(1.45, 8.44, 0, .5, .03, .2, 0xffe6c0, 5) }
  return f
}
export function campana() { const f = new Forma(); f.tornio(0, 0, 0, [[.46, 0], [.5, .02], [.47, .08], [.36, .26], [.29, .5], [.25, .72], [.15, .84], [.001, .87]], 24, 0xe0a93a, 9).tornio(0, 0, 0, [[.001, .75], [.23, .7], [.27, .5], [.34, .26], [.44, .05], [.46, 0]], 24, 0x9a6a1c, 9).tornio(0, .1, 0, [[.36, 0], [.415, .03], [.40, .06], [.33, .09]], 24, 0xf3c660, 9).tornio(0, -.1, 0, [[.001, 0], [.08, .04], [.08, .1], [.02, .16], [.02, .7]], 8, 0x6e5020, 9); f.su(0, .93, 0, Math.PI / 2, 0, 0); f.tornio(0, 0, 0, [[.06, 0], [.09, -.03], [.12, 0], [.09, .03], [.06, 0]], 14, 0xe0a93a, 9); f.giu(); return f }

// ------------------------------------------------ persone. Parti: 1-2 cosce, 3-4 gambe, 5-6 braccia, 7-8 avambracci
export function persona(tipo = 0, posa: 'piedi' | 'bici' | 'auto' = 'piedi') {
  const f = new Forma(), PELLE = 0xffffff as number, d = tipo % 2 === 1, B = 0xffffff
  f.parte = 0; f.arto([0, .97, 0], [0, 1.12, 0], .138, .135, B, 2, 14)
  f.tornio(0, 1.04, 0, d ? [[.128, -.01], [.136, .03], [.118, .13], [.132, .24], [.152, .30], [.150, .36], [.10, .41], [.052, .435]] : [[.142, -.01], [.147, .03], [.142, .13], [.160, .25], [.176, .33], [.160, .38], [.095, .42], [.052, .44]], 16, B, 1, 1.14, .74)
  f.tornio(0, 1.45, .004, [[.058, 0], [.050, .03], [.049, .10]], 10, PELLE, 9 as Mat)                                                                    // collo e testa
  f.tornio(0, 1.525, .012, [[.001, 0], [.036, .006], [.062, .030], [.079, .070], [.088, .115], [.089, .150], [.080, .195], [.056, .230], [.001, .245]], 16, PELLE, 9 as Mat, .90, 1.06)
  f.tubo([0, 1.655, .098], [0, 1.625, .118], .009, .012, 6, PELLE, 9 as Mat); for (const x of [-.031, .031]) f.scatola(x, 1.668, .094, .020, .009, .012, 0x1c1512).scatola(x, 1.688, .095, .028, .005, .010, 0x3a2a1e); f.scatola(0, 1.592, .089, .038, .006, .012, 0x8a4438)
  const CAP = [0x2a1d14, 0x5a3a20, 0x1a1512, 0xa8875a, 0x8a8580][tipo % 5]
  f.su(0, 1.62, -.012, -.24, 0, 0); f.tornio(0, 0, 0, [[.092, .005], [.101, .045], [.101, .085], [.086, .125], [.052, .152], [.001, .162]], 16, CAP, 0, .92, 1.08); f.giu()
  if (d) f.tornio(0, 1.40, -.050, [[.040, 0], [.076, .05], [.090, .14], [.086, .24]], 12, CAP, 0, 1, .62)
  if (tipo % 4 === 2) f.scatola(0, 1.24, -.19, .27, .38, .13, [0x2c3e50, 0x7a2f24][tipo >> 2 & 1], 0, .82, .7)
  if (tipo % 4 === 3) f.scatola(.2, .92, .02, .08, .20, .25, 0x6b3f22, 0, .85).tubo([.2, 1.02, .02], [-.05, 1.45, .02], .008, .008, 5, 0x4a2c18)
  if (tipo === 1 || tipo === 5) f.tornio(0, .56, 0, [[.225, 0], [.195, .22], [.148, .46], [.136, .52]], 16, B, 2, 1, .82)
  for (const s of [1, 2]) { const x = s === 1 ? .082 : -.082
    f.parte = s; f.arto([x, .92, 0], [x, .5, 0], .086, .058, B, 2, 10); f.parte = s + 2; f.arto([x, .5, 0], [x, .1, 0], .055, .038, B, (tipo === 1 || tipo === 5 ? 9 : 2) as Mat, 10)
    const SC = [0x2b2420, 0xe8e6e0, 0x3c2a1e][tipo % 3]; f.scatola(x, .030, .045, .082, .058, .25, SC, 0, .86, .9); f.scatola(x, .072, .0, .070, .05, .12, SC, 0, .82)
    const a = s === 1 ? .198 : -.198; f.parte = s + 4; f.arto([a, 1.39, 0], [a * 1.12, 1.13, 0], .052, .041, B, 1, 10); f.parte = s + 6; f.arto([a * 1.12, 1.13, 0], [a * 1.12, .87, .02], .037, .027, PELLE, (tipo % 3 === 0 ? 1 : 9) as Mat, 9); f.arto([a * 1.12, .855, .02], [a * 1.12, .78, .035], .030, .022, PELLE, 9 as Mat, 7) }
  f.parte = 0; void posa; return f
}
/** l'omino stilizzato del giocatore: testa tonda e linee, con le stesse articolazioni dei passanti */
export function stickman() {
  const f = new Forma(), C = 0x17181b, r = .034
  f.parte = 0; f.arto([0, .92, 0], [0, 1.47, 0], r, r, C, 0, 12); f.tornio(0, 1.52, 0, [[.001, 0], [.058, .013], [.104, .046], [.134, .094], [.143, .143], [.134, .192], [.104, .240], [.058, .273], [.001, .286]], 22, C)
  for (const s of [1, 2]) { const x = s === 1 ? 1 : -1
    f.parte = s; f.arto([x * .012, .93, 0], [x * .075, .5, 0], r, r, C, 0, 10); f.parte = s + 2; f.arto([x * .075, .5, 0], [x * .092, .04, 0], r, r * .95, C, 0, 10); f.arto([x * .092, .035, 0], [x * .10, .035, .13], r * .95, r * .8, C, 0, 9)
    f.parte = s + 4; f.arto([x * .012, 1.395, 0], [x * .175, 1.13, 0], r * .95, r * .9, C, 0, 10); f.parte = s + 6; f.arto([x * .175, 1.13, 0], [x * .205, .86, .02], r * .9, r * .85, C, 0, 10) }
  f.parte = 0; return f
}
export function tram() {              // quattro moduli della lunghezza di 8 m: qui un modulo, avanti = +z
  const f = new Forma(); f.scatola(0, 1.0, 0, 2.4, 1.1, 7.9, 0xe9e9e4).scatola(0, 2.05, 0, 2.36, 1.05, 7.86, 0x1a2026, 4).scatola(0, 2.95, 0, 2.4, .8, 7.9, 0xe9e9e4, 0, .86, 1).scatola(0, .52, 0, 2.42, .16, 7.92, 0xb3282d); for (const z of [-2.6, 0, 2.6]) for (const x of [-1.2, 1.2]) f.scatola(x, 1.75, z, .03, 2.1, 1.3, 0x20262c, 4).scatola(x, 1.75, z, .035, 2.15, .05, 0x9a9c9e, 3); f.scatola(0, .3, 0, 2.1, .35, 7, 0x222426).scatola(0, 3.42, 0, 1.6, .18, 5, 0xc9c9c4); return f
}
export function testaTram() { const f = new Forma(); f.scatola(0, 1.0, 0, 2.4, 1.1, 2.2, 0xe9e9e4, 0, .98, .8).scatola(0, 2.15, -.1, 2.3, 1.3, 1.8, 0x14191e, 4, .9, .7).scatola(0, 2.98, -.35, 2.25, .5, 1.4, 0xe9e9e4, 0, .86, .8).scatola(0, .5, 0, 2.42, .16, 2.24, 0xb3282d); for (const x of [-.8, .8]) f.scatola(x, .95, 1.1, .4, .16, .06, 0xffffff, 7); return f }

// ------------------------------------------------ alberi: tronco + chioma di carte con foglie, normali che partono dal centro della chioma. Altezza 1, scalati per istanza.
export function albero(k: number, seme = 1) {
  const f = new Forma(); let s = seme * 7919 + k * 104729; const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647 }
  const TR = [0x7d7060, 0x5a4634, 0x7a4a30, 0x76695a, 0x54463a, 0x6b5a48, 0x6a5d4e, 0x7a6a54][k], c0 = [0x667f42, 0x34492f, 0x4e6a3a, 0x8b9777, 0x3a523e, 0x6f8f42, 0x4c6636, 0x5f7a45][k]
  const V = (x: number, y: number, z: number) => new T.Vector3(x, y, z)
  const chioma = (cx: number, cy: number, cz: number, rx: number, ry: number, n: number, sz: number, fg: number, pieno = .55) => {
    for (let i = 0; i < n; i++) { const u = r() * 2 - 1, a = r() * 6.283, q = Math.sqrt(1 - u * u), d = V(q * Math.cos(a), u, q * Math.sin(a)), m = pieno + (1 - pieno) * Math.cbrt(r()), p = V(cx + d.x * rx * m, cy + d.y * ry * m, cz + d.z * rx * m)
      const nn = V(d.x / rx, d.y / ry + .4 / ry * .5, d.z / rx).normalize(), t = V(r() - .5, r() - .5, r() - .5).cross(nn).normalize(), b = nn.clone().addScaledVector(V(r() - .5, r() - .5, r() - .5), 1.5).normalize(), R = b.clone().cross(t).normalize(), U_ = R.clone().cross(b).normalize(), e = sz * (.75 + r() * .5), fi = fg === 1; if (fi) { const g = a + (r() - .5) * 1.5; R.set(-Math.sin(g), 0, Math.cos(g)); U_.set(Math.cos(g) * .30 + (r() - .5) * .3, 1, Math.sin(g) * .30 + (r() - .5) * .3).normalize() }
      const v = Math.min(1, Math.max(.05, Math.pow(m, 1.6) * (.62 + .38 * (d.y * .5 + .5)) + (r() - .5) * .18)), c = [v, v, v].map(q => Math.round(q * 255)); f.carta(p, R.multiplyScalar(fi ? e * .72 : e), U_.multiplyScalar(fi ? e * 1.3 : e), nn, c[0] << 16 | c[1] << 8 | c[2], fg) } }
  if (k === 1) { f.tubo([0, 0, 0], [0, .16, 0], .013, .010, 7, TR); for (let i = 0; i < 17; i++) { const t = i / 16, w = .080 * Math.pow(Math.sin(Math.PI * Math.min(1, .14 + t * .87)), .7) + .006; chioma(0, .06 + t * .89, 0, w, .05, Math.round(20 - t * 7), .043 - t * .012, 1, .72) } }
  else if (k === 2) { f.tubo([0, 0, 0], [.02, .45, .01], .03, .022, 7, TR); for (const a of [0, 1.3, 2.5, 3.8, 5]) f.tubo([.02, .42 + a * .012, .01], [Math.cos(a) * .22, .76, Math.sin(a) * .22], .016, .006, 5, TR); chioma(.01, .82, 0, .38, .11, 130, .085, 2, .5); chioma(.02, .87, .02, .24, .1, 50, .08, 2, .5) }
  else if (k === 3) { f.tubo([0, 0, 0], [.03, .3, .02], .055, .035, 6, TR); for (const a of [.4, 2.5, 4.6]) f.tubo([.03, .26, .02], [Math.cos(a) * .2, .6, Math.sin(a) * .2], .03, .01, 5, TR); for (const a of [.4, 2.5, 4.6, 1.5]) chioma(Math.cos(a) * .17, .66 + r() * .1, Math.sin(a) * .17, .25, .23, 42, .085, 3, .45) }
  else if (k === 4) { f.tubo([0, 0, 0], [0, .95, 0], .028, .004, 6, TR); for (let i = 0; i < 9; i++) { const t = i / 8, w = .27 * (1 - t * .82); chioma(0, .2 + t * .72, 0, w, .055, Math.round(50 - t * 30), .060, 2, .35) } }
  else if (k === 7) { f.tubo([0, 0, 0], [0, .8, 0], .035, .028, 7, TR); for (let i = 0; i < 16; i++) { const a = i * 2.4, e = .5 - (i % 5) * .22; for (let j = 1; j < 5; j++) { const q = j / 4 * .3, p = V(Math.cos(a) * q, .8 + e * q - q * q * 1.6, Math.sin(a) * q), t = V(Math.cos(a), e - q * 3.2, Math.sin(a)).normalize(), w = V(-Math.sin(a), 0, Math.cos(a)); f.carta(p, w.multiplyScalar(.045), t.multiplyScalar(.05), V(0, 1, 0), 0xd0d0d0, 2) } } }
  else { const g = k === 5 ? .3 : .26; f.tubo([0, 0, 0], [.01, .34, 0], k === 5 ? .024 : .019, .013, 8, TR); for (let i = 0; i < 6; i++) { const a = i * 1.05 + r(); f.tubo([.01, .3 + i * .02, 0], [Math.cos(a) * .2, .55 + r() * .22, Math.sin(a) * .2], .010, .003, 5, TR) }
    chioma(0, .66, 0, g * .9, .31, 120, .074, 0, .55); for (let i = 0; i < 7; i++) { const a = i * .9 + r(); chioma(Math.cos(a) * g * .55, .52 + r() * .3, Math.sin(a) * g * .55, g * .55, .16, 30, .067, 0, .55) } }
  return f
}
