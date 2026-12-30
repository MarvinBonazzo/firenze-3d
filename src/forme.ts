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
const LEG = 0x6b4a2e, VERDE = 0x23382c, FER = 0x3a3d3f
export const panchina = () => { const f = new Forma(); for (const x of [-.75, .75]) f.scatola(x, .22, 0, .12, .44, .42, 0x8d8a82).scatola(x, .62, -.2, .07, .5, .06, FER, 3); for (const z of [-.14, 0, .14]) f.scatola(0, .46, z, 1.9, .045, .11, LEG); for (const y of [.64, .8]) f.scatola(0, y, -.23, 1.9, .1, .035, LEG); return f }
export function bici(f = new Forma(), ruote = 0) {                       // avanti = +z
  const R = .34, t = f.parte; f.parte = ruote ? 10 : t; f.ruota(0, R, -.52, R - .02, .022, 0x1c1c1c, 'x', false); f.parte = ruote ? 11 : t; f.ruota(0, R, .54, R - .02, .022, 0x1c1c1c, 'x', false); f.parte = t
  const S = [0, .92, -.2], B = [0, .3, -.06], H = [0, .84, .36], A = [0, R, -.52], D = [0, R, .54]
  f.tubo(S, B, .018, .018, 6, 0xffffff, 1).tubo(B, H, .021, .021, 6, 0xffffff, 1).tubo([0, .82, -.17], H, .018, .018, 6, 0xffffff, 1).tubo(B, A, .012, .012, 5, 0xffffff, 1).tubo([0, .8, -.17], A, .01, .01, 5, 0xffffff, 1).tubo([0, .96, .33], [0, .7, .41], .02, .02, 6, FER, 3)
  for (const x of [-.04, .04]) f.tubo([x, .72, .41], [x, R, .54], .011, .011, 5, FER, 3)
  f.tubo([-.27, 1.0, .24], [0, .97, .33], .012, .012, 5, FER, 3).tubo([.27, 1.0, .24], [0, .97, .33], .012, .012, 5, FER, 3).scatola(0, .95, -.22, .15, .05, .26, 0x3b2a20).scatola(0, .82, .52, .3, .2, .24, 0x8a6a45).tubo([0, .3, -.06], [.09, .16, -.02], .01, .01, 4, FER, 3)
  f.parte = 0; f.scatola(0, .68, .46, .07, .07, .06, 0xfff0d0, 7).scatola(0, .62, -.72, .06, .05, .03, 0xc03020, 6); return f
}
export function motorino() {
  const f = new Forma(); f.ruota(0, .24, -.58, .24, .11, 0x1a1a1a, 'x').ruota(0, .24, .62, .24, .11, 0x1a1a1a, 'x')
  f.scatola(0, .5, -.44, .34, .42, .8, 0xffffff, 1, .8, .9).scatola(0, .3, .1, .36, .1, .6, 0xffffff, 1).scatola(0, .62, .42, .42, .66, .12, 0xffffff, 1, .72).scatola(0, .78, -.38, .3, .1, .78, 0x2a211d).tubo([0, .24, .62], [0, 1.0, .4], .035, .035, 6, 0x777a7d, 3)
  f.tubo([-.32, 1.02, .3], [.32, 1.02, .3], .018, .018, 5, 0x222222).scatola(0, 1.0, .42, .26, .16, .14, 0xffffff, 1).scatola(0, 1.0, .5, .14, .1, .03, 0xfff4dc, 4).scatola(0, .62, -.86, .16, .06, .03, 0xb02018, 6).scatola(0, .96, -.8, .34, .28, .3, 0x202122).tubo([.32, 1.02, .3], [.38, 1.24, .32], .008, .008, 4, FER, 3).scatola(.39, 1.27, .32, .12, .08, .02, 0x99a0a6, 3); return f
}
export function tavolo() { const f = new Forma(); f.tornio(0, 0, 0, [[.001, 0], [.22, 0], [.22, .03], [.03, .05], [.03, .7], [.36, .71], [.36, .74], [.001, .74]], 12, 0x4a4238); f.scatola(0, .755, 0, .5, .02, .5, 0xf4efe4).tornio(0, .77, 0, [[.03, 0], [.035, .08], [.001, .08]], 6, 0xffb060, 5)
  for (const a of [0, Math.PI]) { f.su(0, 0, 0, 0, a, 0); f.scatola(0, .45, .62, .4, .04, .4, 0xffffff, 1).scatola(0, .72, .81, .4, .42, .03, 0xffffff, 1); for (const x of [-.17, .17]) for (const z of [.45, .79]) f.scatola(x, .22, z, .03, .44, .03, FER, 3); f.giu() } return f }
export function ombrellone() { const f = new Forma(); f.scatola(0, .05, 0, .6, .1, .6, 0x77736a).tubo([0, 0, 0], [0, 2.55, 0], .03, .03, 6, LEG); f.tornio(0, 2.15, 0, [[1.75, -.02], [1.72, 0], [.9, .28], [.001, .55]], 4, 0xf2e8d2, 1).tornio(0, 2.15, 0, [[.001, .5], [.88, .24], [1.7, -.03]], 4, 0xcfc4ac, 1).tornio(0, 1.95, 0, [[1.74, 0], [1.76, .2]], 4, 0xffffff, 1).tornio(0, 2.05, 0, [[.05, 0], [.07, .08], [.001, .12]], 6, 0xffc27a, 5); return f }
export function auto(tipo = 0, guida = false) {              // avanti = +z
  const f = new Forma(), L = [3.7, 4.2, 4.6][tipo], W = 1.68, y0 = .3, R = .31; const zz = [-L / 2 + .72, L / 2 - .78]
  f.scatola(0, y0 + .22, 0, W, .46, L, 0xffffff, 1, .97, .985).scatola(0, y0 + .5, .02 - L * .02, W * .97, .14, L * .97, 0xffffff, 1, .94, .93); const H = [.56, .54, .74][tipo], cz = [-.18, -.18, -.35][tipo], cl = [2.2, 2.35, 3.4][tipo]
  f.scatola(0, y0 + .56 + H / 2, cz, W * .88, H, cl, 0x11161b, 4, .82, tipo === 2 ? .86 : .66).scatola(0, y0 + .56 + H + .015, cz, W * .73, .05, cl * (tipo === 2 ? .87 : .67), 0xffffff, 1, .95)
  for (const x of [-1, 1]) { for (const [a, b] of [[-.48, -.33], [.48, .33], [0, 0]]) f.tubo([x * W * .435, y0 + .56, cz + cl * a], [x * W * .362, y0 + .56 + H, cz + cl * b * (tipo === 2 ? 1.28 : 1)], .032, .03, 4, 0xffffff, 1); f.scatola(x * W * .5, y0 + .66, cz + cl * .38, .16, .11, .1, 0xffffff, 1); f.scatola(x * W * .485, y0 + .06, 0, .06, .1, L * .55, 0x24272a) }
  let k = 0; for (const z of zz) for (const x of [-1, 1]) { f.parte = guida ? 10 + (k++ >> 1) : 0; f.ruota(x * (W / 2 - .1), R, z, R, .2, 0x17181a, 'x') } f.parte = 0
  for (const x of [-1, 1]) f.scatola(x * W * .37, y0 + .36, L / 2 - .02, .34, .13, .06, 0xf4f6f2, 7).scatola(x * W * .39, y0 + .4, -L / 2 + .01, .28, .14, .06, 0xa01c14, 6)
  f.scatola(0, y0 + .1, L / 2, W * .8, .16, .04, 0x202326).scatola(0, y0 + .22, -L / 2 - .005, .5, .11, .03, 0xe8e8e2).scatola(0, y0 + .04, 0, W * .9, .1, L * .96, 0x1a1c1e); return f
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
  else { f.tornio(0, 0, 0, [[.001, 0], [.16, 0], [.15, .5], [.09, .6], [.055, 8.3], [.001, 8.35]], 8, 0x4a4f4c, 3); f.tubo([0, 8.1, 0], [1.3, 8.5, 0], .035, .03, 6, 0x4a4f4c, 3).scatola(1.45, 8.5, 0, .62, .1, .26, 0x4a4f4c, 3).scatola(1.45, 8.44, 0, .5, .03, .2, 0xffe6c0, 5) }
  return f
}
export function campana() { const f = new Forma(); f.tornio(0, 0, 0, [[.46, 0], [.5, .02], [.47, .08], [.36, .26], [.29, .5], [.25, .72], [.15, .84], [.001, .87]], 24, 0xe0a93a, 9).tornio(0, 0, 0, [[.001, .75], [.23, .7], [.27, .5], [.34, .26], [.44, .05], [.46, 0]], 24, 0x9a6a1c, 9).tornio(0, .1, 0, [[.36, 0], [.415, .03], [.40, .06], [.33, .09]], 24, 0xf3c660, 9).tornio(0, -.1, 0, [[.001, 0], [.08, .04], [.08, .1], [.02, .16], [.02, .7]], 8, 0x6e5020, 9); f.su(0, .93, 0, Math.PI / 2, 0, 0); f.tornio(0, 0, 0, [[.06, 0], [.09, -.03], [.12, 0], [.09, .03], [.06, 0]], 14, 0xe0a93a, 9); f.giu(); return f }

// ------------------------------------------------ persone. Parti: 1-2 cosce, 3-4 gambe, 5-6 braccia, 7-8 avambracci
export function persona(tipo = 0, posa: 'piedi' | 'bici' | 'auto' = 'piedi') {
  const f = new Forma(), PELLE = 0xffffff as number, d = tipo % 2 === 1
  f.parte = 0; f.arto([0, .98, 0], [0, 1.16, 0], .135, .13, 0xffffff, 2, 9); f.tornio(0, 1.06, 0, [[.13, 0], [.15, .12], [.175, .28], [.165, .36], [.08, .42], [.055, .45]], 10, 0xffffff, 1, 1.12, .72)
  f.parte = 0; f.tornio(0, 1.47, 0, [[.055, 0], [.052, .08]], 8, PELLE, 9 as Mat); f.tornio(0, 1.53, .01, [[.001, 0], [.06, .015], [.088, .07], [.098, .14], [.09, .2], [.055, .245], [.001, .26]], 10, PELLE, 9 as Mat, .9, 1.02)
  const CAP = [0x2a1d14, 0x5a3a20, 0x1a1512, 0xb58c50, 0x8a8580][tipo % 5]; f.tornio(0, 1.6, -.016, [[.1, .03], [.108, .09], [.098, .15], [.06, .195], [.001, .208]], 10, CAP); if (d) f.tornio(0, 1.42, -.055, [[.05, 0], [.085, .06], [.095, .16], [.09, .24]], 8, CAP, 0, 1, .6)
  if (tipo % 4 === 2) f.scatola(0, 1.24, -.19, .28, .38, .15, [0x2c3e50, 0x7a2f24][tipo >> 2 & 1], 0, .85)
  if (tipo % 4 === 3) f.scatola(.2, .92, .02, .08, .22, .26, 0x6b3f22).tubo([.2, 1.02, .02], [-.05, 1.44, .02], .009, .009, 4, 0x4a2c18)
  if (tipo === 1 || tipo === 5) f.tornio(0, .56, 0, [[.235, 0], [.2, .25], [.145, .5]], 10, 0xffffff, 2, 1, .85)
  for (const s of [1, 2]) { const x = s === 1 ? .085 : -.085
    f.parte = s; f.arto([x, .92, 0], [x, .5, 0], .085, .06, 0xffffff, 2); f.parte = s + 2; f.arto([x, .5, 0], [x, .1, 0], .056, .04, d && tipo === 1 ? 0xffffff : 0xffffff, (tipo === 1 || tipo === 5 ? 9 : 2) as Mat); f.scatola(x, .045, .045, .085, .09, .25, [0x2b2420, 0xe8e6e0, 0x3c2a1e][tipo % 3], 0, .8)
    const a = s === 1 ? .205 : -.205; f.parte = s + 4; f.arto([a, 1.4, 0], [a * 1.13, 1.13, 0], .052, .042, 0xffffff, 1); f.parte = s + 6; f.arto([a * 1.13, 1.13, 0], [a * 1.13, .87, .02], .036, .028, PELLE, (tipo % 3 === 0 ? 1 : 9) as Mat); f.arto([a * 1.13, .85, .02], [a * 1.13, .79, .03], .034, .026, PELLE, 9 as Mat, 6) }
  f.parte = 0; void posa; return f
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
      const nn = V(d.x / rx, d.y / ry + .4 / ry * .5, d.z / rx).normalize(), t = V(r() - .5, r() - .5, r() - .5).cross(nn).normalize(), b = nn.clone().addScaledVector(V(r() - .5, r() - .5, r() - .5), 1.5).normalize(), R = b.clone().cross(t).normalize(), U_ = R.clone().cross(b).normalize(), e = sz * (.75 + r() * .5)
      const v = .74 + .34 * m * (.6 + .4 * (d.y * .5 + .5)) + (r() - .5) * .16, c = [c0 >> 16 & 255, c0 >> 8 & 255, c0 & 255].map(q => Math.min(255, Math.max(0, Math.round(q * v)))); f.carta(p, R.multiplyScalar(e), U_.multiplyScalar(e), nn, c[0] << 16 | c[1] << 8 | c[2], fg) } }
  if (k === 1) { f.tubo([0, 0, 0], [0, .3, 0], .016, .012, 5, TR); for (let i = 0; i < 11; i++) { const t = i / 10, w = .085 * Math.pow(Math.sin(Math.PI * Math.min(1, .12 + t * .9)), .75) + .012; chioma(0, .07 + t * .88, 0, w, .075, 15, .062, 1, .7) } }
  else if (k === 2) { f.tubo([0, 0, 0], [.02, .45, .01], .03, .022, 7, TR); for (const a of [0, 1.3, 2.5, 3.8, 5]) f.tubo([.02, .42 + a * .012, .01], [Math.cos(a) * .22, .76, Math.sin(a) * .22], .016, .006, 5, TR); chioma(.01, .82, 0, .38, .11, 130, .085, 2, .5); chioma(.02, .87, .02, .24, .1, 50, .08, 2, .5) }
  else if (k === 3) { f.tubo([0, 0, 0], [.03, .3, .02], .055, .035, 6, TR); for (const a of [.4, 2.5, 4.6]) f.tubo([.03, .26, .02], [Math.cos(a) * .2, .6, Math.sin(a) * .2], .03, .01, 5, TR); for (const a of [.4, 2.5, 4.6, 1.5]) chioma(Math.cos(a) * .17, .66 + r() * .1, Math.sin(a) * .17, .25, .23, 42, .085, 3, .45) }
  else if (k === 4) { f.tubo([0, 0, 0], [0, .95, 0], .028, .004, 6, TR); for (let i = 0; i < 9; i++) { const t = i / 8, w = .27 * (1 - t * .82); chioma(0, .2 + t * .72, 0, w, .055, Math.round(34 - t * 20), .085, 2, .35) } }
  else if (k === 7) { f.tubo([0, 0, 0], [0, .8, 0], .035, .028, 7, TR); for (let i = 0; i < 16; i++) { const a = i * 2.4, e = .5 - (i % 5) * .22; for (let j = 1; j < 5; j++) { const q = j / 4 * .3, p = V(Math.cos(a) * q, .8 + e * q - q * q * 1.6, Math.sin(a) * q), t = V(Math.cos(a), e - q * 3.2, Math.sin(a)).normalize(), w = V(-Math.sin(a), 0, Math.cos(a)); f.carta(p, w.multiplyScalar(.045), t.multiplyScalar(.05), V(0, 1, 0), c0, 2) } } }
  else { const g = k === 5 ? .3 : .26; f.tubo([0, 0, 0], [.01, .34, 0], k === 5 ? .035 : .028, .02, 7, TR); for (let i = 0; i < 6; i++) { const a = i * 1.05 + r(); f.tubo([.01, .3 + i * .02, 0], [Math.cos(a) * .2, .55 + r() * .22, Math.sin(a) * .2], .014, .004, 5, TR) }
    chioma(0, .66, 0, g * .9, .31, 90, .088, 0, .55); for (let i = 0; i < 7; i++) { const a = i * .9 + r(); chioma(Math.cos(a) * g * .55, .52 + r() * .3, Math.sin(a) * g * .55, g * .55, .16, 22, .08, 0, .55) } }
  return f
}
