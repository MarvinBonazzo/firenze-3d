import * as T from 'three'
import { pacco } from './dati'
import { U, TESTA, materiale } from './shader/comune'
import * as S from './shader/oggetti'
import * as F from './forme'
import type { Mondo } from './mondo'

const esa = (c: number): [number, number, number] => [(c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255]
export const VERNICI = [0xd8d8d4, 0x2b2d30, 0x8e9296, 0x4a4f55, 0xb8bbbd, 0x6b3434, 0x34485e, 0xe6e2d6, 0x3d4a3c, 0x5a5f66].map(esa)
export const PIAGGIO = [0xd9d2be, 0x713333, 0x3c564e, 0x3b3f45, 0xc9ccd0, 0x9ab0b0, 0xc8a24a, 0x20303f].map(esa)
export const STOFFE = [0xe8e2d4, 0x3b5672, 0x7a403a, 0x2c3134, 0xc7a46a, 0x5e7a5a, 0xd2d6d8, 0x8d5a70, 0x496a86, 0xb8573a, 0x22364a, 0xd8c39a].map(esa)
export const CALZONI = [0x2b3444, 0x3f4a5c, 0x23262a, 0x6a5d4c, 0xb7a98c, 0x4a4038, 0x56708a].map(esa)

/** gruppo di istanze con buffer riscrivibili: iP posizione+angolo, iA tinta A+seme, iB tinta B+pendenza, iS scale+animazione */
export class Gruppo {
  m: T.Mesh; g: T.InstancedBufferGeometry; n = 0; P: Float32Array; A: Float32Array; B: Float32Array; S: Float32Array; private at: T.InstancedBufferAttribute[]
  constructor(f: F.Forma, public max: number, def: Record<string, string> = {}, scena?: T.Scene, ombra = true, u: any = {}) {
    this.g = f.geo(); this.at = ['iP', 'iA', 'iB', 'iS'].map(k => { const a = new T.InstancedBufferAttribute(new Float32Array(max * 4), 4); a.setUsage(T.DynamicDrawUsage); this.g.setAttribute(k, a); return a })
    ;[this.P, this.A, this.B, this.S] = this.at.map(a => a.array as Float32Array) as any
    const mat = materiale(S.VS, S.FS, { side: def.FOGLIE ? T.DoubleSide : T.FrontSide, defines: def, u: { uFade: { value: new T.Vector2(0, 0) }, ...u } }); mat.defines = def
    this.m = new T.Mesh(this.g, mat); this.m.frustumCulled = false; this.m.renderOrder = 3; this.g.instanceCount = 0; this.m.matrixAutoUpdate = false
    if (ombra) { const o = new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: S.VS_OMB, fragmentShader: S.FS_OMB, side: T.DoubleSide, uniforms: { uTempo: U.uTempo, ...u } }); o.defines = def; this.m.userData.ombra = o }
    scena?.add(this.m)
  }
  zero() { this.n = 0 }
  metti(x: number, y: number, z: number, fi: number, a: ArrayLike<number> = [1, 1, 1], seme = 0, b: ArrayLike<number> = [1, 1, 1], pend = 0, sx = 1, sy = 1, moto = 0, fase = 0) {
    if (this.n >= this.max) return; const i = this.n++ * 4
    this.P[i] = x; this.P[i + 1] = y; this.P[i + 2] = z; this.P[i + 3] = fi; this.A[i] = a[0]; this.A[i + 1] = a[1]; this.A[i + 2] = a[2]; this.A[i + 3] = seme; this.B[i] = b[0]; this.B[i + 1] = b[1]; this.B[i + 2] = b[2]; this.B[i + 3] = pend; this.S[i] = sx; this.S[i + 1] = sy; this.S[i + 2] = moto; this.S[i + 3] = fase
  }
  fine() { this.g.instanceCount = this.n; this.m.visible = this.n > 0; for (const a of this.at) { a.clearUpdateRanges(); a.addUpdateRange(0, this.n * 4); a.needsUpdate = true } }
}
class Griglia {
  c = new Map<number, number[]>()
  constructor(public X: ArrayLike<number>, public Z: ArrayLike<number>, public l = 32) { for (let i = 0; i < X.length; i++) { const k = this.k(X[i], Z[i]); const q = this.c.get(k); q ? q.push(i) : this.c.set(k, [i]) } }
  private k(x: number, z: number) { return Math.floor((x + 4096) / this.l) * 1024 + Math.floor((z + 4096) / this.l) }
  vicini(x: number, z: number, r: number, f: (i: number, d2: number) => void) { const l = this.l; for (let a = Math.floor((x - r) / l); a <= Math.floor((x + r) / l); a++) for (let b = Math.floor((z - r) / l); b <= Math.floor((z + r) / l); b++) { const q = this.c.get(this.k(a * l + .1, b * l + .1)); if (q) for (const i of q) { const d = (this.X[i] - x) ** 2 + (this.Z[i] - z) ** 2; if (d < r * r) f(i, d) } } }
}
const caso = (i: number, k = 0) => { let h = Math.imul(i + 1, 374761393) ^ Math.imul(k + 7, 668265263); h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296 }

/** foglie disegnate da codice: 4 grappoli (latifoglia, cipresso, pino, olivo) */
function foglie() {
  const n = 256, d = new Uint8Array(n * n * 4 * 4); let s = 77; const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647 }
  for (let k = 0; k < 4; k++) { const c = new OffscreenCanvas(n, n).getContext('2d', { willReadFrequently: true })!; c.fillStyle = '#000'; c.fillRect(0, 0, n, n); c.fillStyle = c.strokeStyle = '#fff'
    const q = [190, 230, 420, 260][k]
    for (let i = 0; i < q; i++) { const a = r() * 6.283, R = Math.pow(r(), .6) * n * .43, x = n / 2 + Math.cos(a) * R, y = n / 2 + Math.sin(a) * R; c.save(); c.translate(x, y); c.rotate(k === 1 ? -1.57 + (r() - .5) * .9 : r() * 6.283); c.beginPath()
      if (k === 0) c.ellipse(0, 0, 10, 5.8, 0, 0, 7); else if (k === 1) c.ellipse(0, 0, 11, 3.2, 0, 0, 7); else if (k === 2) c.ellipse(0, 0, 11, 1.7, 0, 0, 7); else c.ellipse(0, 0, 8, 2.5, 0, 0, 7); c.fill(); c.restore() }
    const im = c.getImageData(0, 0, n, n).data; for (let i = 0; i < n * n; i++) { d[(k * n * n + i) * 4] = im[i * 4]; d[(k * n * n + i) * 4 + 3] = 255 } }
  const t = new T.DataArrayTexture(d, n, n, 4); t.format = T.RGBAFormat; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t
}
export type Citta = { nodi: Float32Array; vie: any[]; nomi: string[]; giro: number[][]; tram: any[]; linee: any[]; fermate: any[]; negozi: any[] }
export class Oggetti {
  citta!: Citta; alberi: Gruppo[] = []; lamp: Gruppo[] = []; arr: Gruppo[] = []; auto: Gruppo[] = []; gente: Gruppo[] = []; sag!: T.Mesh; aloni!: T.Points; ins!: T.Mesh; private insC!: OffscreenCanvasRenderingContext2D; private insT!: T.Texture; private slot = new Map<number, number>(); private libere: number[] = []; private insA!: Float32Array; private insP!: Float32Array
  private gA!: Griglia; private gL!: Griglia; private gO!: Griglia; private gN!: Griglia; private A: any; private L: any; private O: any; private ult = new T.Vector3(1e9, 0, 0); private tIns = 0; pub!: Griglia; Oy!: Float32Array
  constructor(public M: Mondo) {}
  async carica() {
    const [al, ci] = await Promise.all([pacco('alberi.fz'), pacco('citta.fz')]), M = this.M, sc = M.scena
    const f = (a: any, k: number, s = 1) => Float32Array.from(a, (v: any) => v * k * s)
    this.A = { x: f(al.a.x, .1), z: f(al.a.n, .1, -1), y: f(al.a.y, .02), h: f(al.a.h, .125), k: al.a.k }; const FA = { x: f(al.a.lx, 1), z: f(al.a.ln, 1, -1), y: f(al.a.ly, .1), h: f(al.a.lh, .125), k: al.a.lk }
    this.L = { x: f(ci.a.lx, 1 / 16), z: f(ci.a.ln, 1 / 16, -1), y: f(ci.a.ly, .02), k: ci.a.lk, a: f(ci.a.la, Math.PI * 2 / 255) }; this.O = { x: f(ci.a.ox, 1 / 16), z: f(ci.a.on, 1 / 16, -1), y: f(ci.a.oy, .02), k: ci.a.ok, a: f(ci.a.oa, Math.PI * 2 / 255) }
    this.citta = { nodi: f(ci.a.nodi, .1), ...ci.m } as any; this.gA = new Griglia(this.A.x, this.A.z); this.gL = new Griglia(this.L.x, this.L.z, 64); this.gO = new Griglia(this.O.x, this.O.z, 32)
    // alberi vicini e loro sagome
    const tFog = { value: foglie() }; for (let k = 0; k < 8; k++) { const g = new Gruppo(F.albero(k), 400, { FOGLIE: '1' }, sc, true, { tFog }); this.alberi.push(g) }
    this.sagome(FA, tFog)
    for (let k = 0; k < 3; k++) this.lamp.push(new Gruppo(F.lampione(k), 320, {}, sc))
    const FO = [F.panchina(), F.bici(), F.motorino(), F.tavolo(), F.ombrellone(), null, F.fioriera(), F.cestino(), F.fontanella(), F.banco()]; FO.forEach((q, k) => this.arr.push(q ? new Gruppo(q, k === 3 || k === 2 || k === 1 ? 260 : 120, k === 2 ? { VERNICE: '1' } : {}, sc) : null as any))
    for (let k = 0; k < 3; k++) { const L = [3.7, 4.2, 4.6][k]; this.auto.push(new Gruppo(F.auto(k, true), 90, { VERNICE: '1', AUTO: '1', AUTOZ0: (-L / 2 + .72).toFixed(3), AUTOZ1: (L / 2 - .78).toFixed(3) }, sc)) }
    for (let k = 0; k < 8; k++) this.gente.push(new Gruppo(F.persona(k), 60, { PERSONE: '1' }, sc))
    this.faiAloni(ci); this.faiInsegne(); this.faiBinari()
  }
  private sagome(FA: any, tFog: any) {
    const R = this.M.R, W = 8 * 256, H = 256, o = { generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, samples: 0 }, rc = new T.WebGLRenderTarget(W, H, o), rn = new T.WebGLRenderTarget(W, H, o); rc.texture.anisotropy = rn.texture.anisotropy = 4
    const c = new T.OrthographicCamera(-.55, .55, 1.08, -.02, .01, 10); c.position.set(0, 0, 4); c.updateMatrixWorld(); const mt = materiale(S.VS, S.FS_CATT, { side: T.DoubleSide, u: { tFog, uModo: { value: 0 } } }); mt.defines = { FOGLIE: '1' }
    const s = new T.Scene(), rev = !!(R.capabilities as any).reversedDepthBuffer; (c as any)._reversedDepth = rev; c.updateProjectionMatrix(); R.autoClear = false
    for (const [t, m] of [[rc, 0], [rn, 1]] as const) { R.setRenderTarget(t); R.setClearColor(m ? 0x8080ff : 0x46562e, 0); R.setViewport(0, 0, W, H); t.scissorTest = false; R.clear(); mt.uniforms.uModo.value = m
      for (let k = 0; k < 8; k++) { const g = this.alberi[k]; g.zero(); g.metti(0, 0, 0, 0); g.fine(); const q = new T.Mesh(g.g, mt); q.frustumCulled = false; s.add(q); t.viewport.set(k * 256, 0, 256, 256); t.scissor.set(k * 256, 0, 256, 256); t.scissorTest = true; R.setRenderTarget(t); R.render(s, c); s.remove(q) } t.viewport.set(0, 0, W, H); t.scissorTest = false; t.scissor.set(0, 0, W, H) }
    R.setClearColor(0, 1); R.autoClear = true; R.setRenderTarget(null); for (const g of this.alberi) { g.zero(); g.fine() }
    const n = this.A.x.length, nf = FA.x.length, P = new Float32Array((n + nf) * 4), A = new Float32Array((n + nf) * 4)
    for (let i = 0; i < n + nf; i++) { const v = i < n, q = v ? this.A : FA, j = v ? i : i - n, d = j / 1; P.set([q.x[j], q.y[j] - .1, q.z[j], q.h[j]], i * 4); A.set([caso(d), q.k[j], .9 + .25 * caso(j, 3), v ? 0 : 1e6], i * 4) }
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-.5, 0, 0, .5, 0, 0, .5, 1, 0, -.5, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iP', new T.InstancedBufferAttribute(P, 4)); g.setAttribute('iA', new T.InstancedBufferAttribute(A, 4)); g.instanceCount = n + nf
    this.sag = new T.Mesh(g, materiale(S.VS_SAG, S.FS_SAG, { side: T.DoubleSide, u: { tSagC: { value: rc.texture }, tSagN: { value: rn.texture }, uVic: { value: 80 } } })); this.sag.frustumCulled = false; this.sag.renderOrder = 6; this.M.scena.add(this.sag)
  }
  private faiAloni(ci: any) {
    const L = this.L, n = L.x.length, m = ci.a.fx.length, P: number[] = [], K: number[] = []
    for (let i = 0; i < n; i++) { const k = L.k[i], a = L.a[i], o = k === 0 ? 0 : k === 1 ? 0 : 1.45; P.push(L.x[i] + Math.cos(a) * o, L.y[i] + (k === 0 ? 4.35 : k === 1 ? -.35 : 8.4), L.z[i] - Math.sin(a) * o); const c = k === 2 ? [1, .80, .52] : [1, .62, .27]; K.push(...c, k === 2 ? 3.0 : 2.1) }
    for (let i = 0; i < m; i++) { P.push(ci.a.fx[i] / 3, ci.a.fy[i] / 20, -ci.a.fn[i] / 3); const w = caso(i), c = ci.a.fk[i] ? [1, .66 + .12 * w, .30 + .2 * w] : [.95, .92, .85]; K.push(...c, 2.6 + 1.6 * caso(i, 2)) }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('iK', new T.Float32BufferAttribute(K, 4))
    this.aloni = new T.Points(g, materiale(S.VS_ALO, S.FS_ALO, { transparent: true, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendEquation: T.AddEquation, depthWrite: false, u: { uPx: { value: 700 } } })); this.aloni.frustumCulled = false; this.aloni.renderOrder = 60; this.M.scena.add(this.aloni)
  }
  private faiInsegne() {
    const N = this.citta.negozi.filter(q => q[7]); (this as any).neg = N; this.gN = new Griglia(N.map(q => q[0]), N.map(q => -q[1]), 32); this.insC = new OffscreenCanvas(1024, 1024).getContext('2d')!; this.insT = new T.Texture(this.insC.canvas as any); this.insT.flipY = false; this.insT.anisotropy = 4; this.insT.generateMipmaps = true; this.insT.minFilter = T.LinearMipmapLinearFilter; this.libere = Array.from({ length: 128 }, (_, i) => 127 - i)
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.insP = new Float32Array(512); this.insA = new Float32Array(512); g.setAttribute('iP', new T.InstancedBufferAttribute(this.insP, 4).setUsage(T.DynamicDrawUsage)); g.setAttribute('iA', new T.InstancedBufferAttribute(this.insA, 4).setUsage(T.DynamicDrawUsage)); g.instanceCount = 0
    this.ins = new T.Mesh(g, materiale(S.VS_INS, S.FS_INS, { side: T.DoubleSide, u: { tIns: { value: this.insT } } })); this.ins.frustumCulled = false; this.ins.renderOrder = 4; this.ins.userData.noRif = true; this.M.scena.add(this.ins)
  }
  private aggInsegne(x: number, z: number) {
    const N = (this as any).neg as any[], v: [number, number][] = []; this.gN.vicini(x, z, 75, (i, d) => v.push([d, i])); v.sort((a, b) => a[0] - b[0]); const s = new Set(v.slice(0, 120).map(q => q[1])); let nuovo = false
    for (const [i, k] of this.slot) if (!s.has(i)) { this.slot.delete(i); this.libere.push(k) }
    const c = this.insC, FONDI = ['#2b1d14', '#17261d', '#241416', '#1b2230', '#efe6d2', '#33302b'], CAR = ['600 19px Georgia, serif', 'italic 600 20px Georgia, serif', '600 17px "Helvetica Neue", Arial, sans-serif']
    for (const i of s) if (!this.slot.has(i) && this.libere.length) { const k = this.libere.pop()!; this.slot.set(i, k); nuovo = true; const q = N[i], X = (k % 4) * 256, Y = (k >> 2) * 32, t = Math.floor(caso(i, 5) * 6), far = q[8] === 'pharmacy'; c.save(); c.beginPath(); c.rect(X, Y, 256, 32); c.clip(); c.fillStyle = far ? '#0f5c33' : FONDI[t]; c.fillRect(X, Y, 256, 32); c.fillStyle = far ? '#eafff0' : t === 4 ? '#5a2418' : ['#e9c987', '#f0e6cf', '#e3b863'][t % 3]; c.font = CAR[Math.floor(caso(i, 6) * 3)]; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(String(q[7]).slice(0, 34), X + 128, Y + 17, 240); c.restore() }
    let n = 0; for (const [i, k] of this.slot) { const q = N[i], w = Math.min(q[5] * .9, 2.7), y = q[2] + Math.min(3.5, q[6] - .2) + .24; this.insP.set([q[0] + q[3] * .09, y, -q[1] - q[4] * .09, Math.atan2(q[3], -q[4])], n * 4); this.insA.set([w, w / 8, k, caso(i)], n * 4); n++ }
    const g = this.ins.geometry as T.InstancedBufferGeometry; g.instanceCount = n; g.attributes.iP.needsUpdate = g.attributes.iA.needsUpdate = true; if (nuovo) this.insT.needsUpdate = true
  }
  private faiBinari() {
    const P: number[] = [], I: number[] = []; let n = 0
    for (const [, L] of this.citta.tram) for (const s of [-.7175, .7175]) { let k = 0; const q: number[][] = []; for (let i = 0; i < L.length - 1; i++) { const [ax, an] = L[i], [bx, bn] = L[i + 1], l = Math.hypot(bx - ax, bn - an), m = Math.max(1, Math.ceil(l / 6)); for (let j = 0; j < m; j++) q.push([ax + (bx - ax) * j / m, an + (bn - an) * j / m]) } q.push(L[L.length - 1])
      for (let i = 0; i < q.length; i++) { const a = q[Math.max(0, i - 1)], b = q[Math.min(q.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, tx = -(b[1] - a[1]) / l, tn = (b[0] - a[0]) / l; for (const w of [-.04, .04]) { const x = q[i][0] + tx * (s + w), z = -(q[i][1] + tn * (s + w)); P.push(x, this.M.quota(x, z) + .025, z) } if (i) I.push(n + k - 2, n + k - 1, n + k, n + k, n + k - 1, n + k + 1); k += 2 } n += k }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); const m = new T.Mesh(g, materiale(S.VS_BIN, S.FS_BIN, { side: T.DoubleSide })); m.renderOrder = 11; m.userData.noRif = true; m.frustumCulled = false; this.M.scena.add(m)
  }
  /** ricalcola cio' che sta vicino solo quando ci si e' spostati di qualche metro */
  aggiorna(c: T.Vector3, t: number, forza = false) {
    const q = this.M.q, rA = q.alberi; (this.sag.material as T.RawShaderMaterial).uniforms.uVic.value = rA; if (!forza && this.ult.distanceTo(c) < 4) return; const alto = c.y - this.M.suolo(c.x, c.z); this.ult.copy(c)
    const A = this.A, r2 = Math.max(0, rA - Math.max(0, alto - 12) * .8)
    for (const g of this.alberi) { g.zero(); (g.m.material as T.RawShaderMaterial).uniforms.uFade.value.set(rA - 9, rA) }
    if (r2 > 10) this.gA.vicini(c.x, c.z, r2 + 6, i => { const h = A.h[i], v = [.82 + .32 * caso(i), .86 + .24 * caso(i, 1), .8 + .3 * caso(i, 2)]; this.alberi[A.k[i]].metti(A.x[i], A.y[i] - .1, A.z[i], caso(i, 4) * 6.28, v, 0, undefined, 0, h * (.9 + .25 * caso(i, 3)), h) })
    for (const g of this.alberi) g.fine()
    const L = this.L, rl = q.gronde * .62; for (const g of this.lamp) g.zero(); if (alto < 150) this.gL.vicini(c.x, c.z, rl, i => this.lamp[L.k[i]].metti(L.x[i], L.y[i], L.z[i], L.a[i])); for (const g of this.lamp) g.fine()
    const O = this.O, ro = q.gronde * .42; for (const g of this.arr) g?.zero(); this.sosta = []; this.seduti = []
    if (alto < 90) this.gO.vicini(c.x, c.z, ro, (i, d) => { const k = O.k[i], a = O.a[i] + Math.PI / 2, s = caso(i)
      if (k === 5) { this.sosta.push([O.x[i], O.y[i], O.z[i], a, Math.floor(s * 3), Math.floor(caso(i, 1) * 10)]); return }
      if (d > 85 * 85 && (k === 3 || k === 1 || k === 7)) return
      const t = k === 1 ? STOFFE[i % 12] : k === 2 ? PIAGGIO[i % 8] : k === 3 ? [[.62, .55, .42], [.35, .22, .15], [.75, .73, .68]][(i >> 3) % 3] : k === 4 ? [[1, .97, .88], [.56, .28, .24], [.95, .9, .78], [.2, .3, .24]][(i >> 3) % 4] : k === 9 ? [[.85, .82, .74], [.56, .3, .26], [.2, .32, .28]][i % 3] : [1, 1, 1]
      this.arr[k].metti(O.x[i], O.y[i], O.z[i], a + (k === 4 ? .785 : 0), t, s)
      if (k === 3) for (const e of [0, 1]) if (caso(i, 7 + e) < .55) { const b = a + e * Math.PI; this.seduti.push([O.x[i] + Math.sin(b) * .64, O.y[i], O.z[i] + Math.cos(b) * .64, b + Math.PI, i * 2 + e]) } })
    for (const g of this.arr) g?.fine()
    if (performance.now() - this.tIns > 350 || forza) { this.tIns = performance.now(); if (alto < 60) this.aggInsegne(c.x, c.z) }
    this.ins.visible = alto < 60; void t
  }
  sosta: number[][] = []; seduti: number[][] = []
}
export { TESTA, caso }
