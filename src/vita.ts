import * as T from 'three'
import { pacco } from './dati'
import { U, materiale } from './shader/comune'
import { Gruppo, Oggetti, VERNICI, STOFFE, CALZONI, caso } from './oggetti'
import * as F from './forme'
import type { Mondo } from './mondo'

/** Mappa di calpestabilita' a mezzo metro: 0 libero, 1 muro o acqua, 2 scale (solo a piedi), 3 carreggiata */
export class Suolo {
  c!: Uint8Array; w = 0; h = 0
  async carica() { const p = await pacco('collisioni.fz'); this.c = p.a.c; this.w = p.m.w; this.h = p.m.h }
  v(x: number, z: number) { const j = Math.floor((x + 1536) * 2), i = Math.floor((1152 + z) * 2); if (i < 0 || j < 0 || i >= this.h || j >= this.w) return 1; return this.c[i * (this.w >> 2) + (j >> 2)] >> ((j & 3) * 2) & 3 }
  /** cella adatta piu' vicina, a spirale */
  vicina(x: number, z: number, ok: (v: number, x: number, z: number) => boolean, max = 400): [number, number] | null {
    if (ok(this.v(x, z), x, z)) return [x, z]
    for (let r = .5; r < max; r += r < 12 ? .5 : 2) { const n = Math.ceil(r * 6.28 / (r < 12 ? .7 : 2)); for (let i = 0; i < n; i++) { const a = i / n * 6.2832, X = x + Math.cos(a) * r, Z = z + Math.sin(a) * r; if (ok(this.v(X, Z), X, Z)) return [X, Z] } }
    return null
  }
}
type Via = { id: number; cl: number; n: number[]; ow: number; sca: number; auto: number; bici: number }
// i modelli pari sono uomini, i dispari donne. Coppie: uomo e donna, uomo e uomo, donna e donna
const COPPIE = [[0, 1], [1, 0], [0, 1], [0, 0], [1, 1]], modello = (donna: number) => Math.floor(Math.random() * 4) * 2 + donna
type Ag = { k2?: number; sem2?: number; lato?: number; x2?: number; z2?: number; y2?: number;  v: Via; i: number; d: number; s: number; off: number; ot: number; vel: number; va: number; x: number; y: number; z: number; fi: number; t: number; f: number; sem: number; scansa: number; fermo: number; k: number }
// zone affollate: x, n, raggio, peso
const FOLLA = [[-60, -10, 110, 1.5], [-60, -190, 90, 1.3], [-20, -405, 85, 1.5], [-25, -520, 70, 1.1], [-218, -575, 75, 1.6], [-150, -480, 80, .9], [470, -470, 90, .8], [-540, 30, 100, .8], [-190, 260, 110, 1.0], [-230, -330, 90, 1.0], [-630, -740, 80, .7], [-470, -850, 90, .6], [750, -1115, 80, 1.3], [-740, 200, 150, .7], [60, 330, 120, .5], [330, -180, 110, .5], [740, -930, 70, .5]]
export class Vita {
  suolo = new Suolo(); persone: Ag[] = []; ciclisti: Ag[] = []; traffico: Ag[] = []; bici!: Gruppo; tramM!: Gruppo; tramT!: Gruppo; stick!: Gruppo; manubrio!: Gruppo; fari!: T.Mesh; vie: Via[] = []; private ad = new Map<number, [Via, number][]>(); private linee: { p: Float32Array; t: Float32Array; l: number; T: number; n: number }[] = []; tramPos: { x: number; y: number; z: number; v: number }[] = []
  N!: Float32Array; private nd: number[] = []; private na: number[] = []; giocatore = { x: 0, z: 0, fi: 0, vel: 0, modo: 'piedi', vista: null as number[] | null }; private fP!: Float32Array; terra!: T.Mesh; private oP = new Float32Array(400 * 4); private oQ = new Float32Array(400 * 2); private nO = 0; avanti = new T.Vector3(); densita = 1
  constructor(public M: Mondo, public O: Oggetti) {}
  async carica() {
    await this.suolo.carica(); const C = this.O.citta; this.N = C.nodi
    C.vie.forEach((v: any[], id: number) => { const w: Via = { id, cl: v[1], bici: v[2], auto: v[3], ow: v[4], sca: v[5], n: v[7] }; this.vie.push(w); for (const i of new Set(w.n)) { const q = this.ad.get(i); q ? q.push([w, w.n.indexOf(i)]) : this.ad.set(i, [[w, w.n.indexOf(i)]]) } })
    const pn = new Set<number>(), pa = new Set<number>(); for (const w of this.vie) { if (w.cl <= 5) w.n.forEach(i => pn.add(i)); if (w.auto && w.cl >= 2) w.n.forEach(i => pa.add(i)) } this.nd = [...pn]; this.na = [...pa]
    this.bici = new Gruppo(F.bici(new F.Forma(), 1), 24, {}, this.M.scena); this.tramM = new Gruppo(F.tram(), 60, { TRAM: '1' }, this.M.scena); this.tramT = new Gruppo(F.testaTram(), 30, { TRAM: '1' }, this.M.scena); this.manubrio = new Gruppo(F.manubrio(), 1, {}, this.M.scena, false); this.stick = new Gruppo(F.stickman(), 2, { PERSONE: '1', STICK: '1' }, this.M.scena); for (const g of [this.bici, this.tramM, this.tramT, this.stick, this.manubrio]) g.m.userData.vivo = true
    // ombra morbida sotto i piedi e sotto le ruote: di notte, e di giorno dove le ombre in movimento sono spente
    const go = new T.InstancedBufferGeometry(); go.setAttribute('position', new T.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); go.setIndex([0, 2, 1, 0, 3, 2]); go.setAttribute('iP', new T.InstancedBufferAttribute(this.oP, 4).setUsage(T.DynamicDrawUsage)); go.setAttribute('iQ', new T.InstancedBufferAttribute(this.oQ, 2).setUsage(T.DynamicDrawUsage)); go.instanceCount = 0
    this.terra = new T.Mesh(go, materiale(`in vec3 position;in vec4 iP;in vec2 iQ;out vec2 vU;out vec3 vP;void main(){vU=position.xz;float s=sin(iP.w),c=cos(iP.w);vec3 p=vec3(position.x*iQ.x,0.,position.z*iQ.y);vP=vec3(p.x*c+p.z*s,0.,-p.x*s+p.z*c)+iP.xyz;vP.y=max(altezza(vP.xz),iP.y)+.035;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
      `in vec2 vU;in vec3 vP;uniform float uFz;void main(){taglia(vP);float r=length(vU);float a=(1.-smoothstep(.15,1.,r))*uFz*smoothstep(90.,50.,distance(vP,uCam));if(a<.004)discard;o=vec4(0.,0.,0.,a);}`, { transparent: true, depthWrite: false, side: T.DoubleSide, u: { uFz: { value: 0 } } })); this.terra.frustumCulled = false; this.terra.renderOrder = 20; this.M.scena.add(this.terra)
    // chiazze dei fari sull'asfalto
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 0, 1, -1, 0, 1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.fP = new Float32Array(48 * 4); g.setAttribute('iP', new T.InstancedBufferAttribute(this.fP, 4).setUsage(T.DynamicDrawUsage)); g.instanceCount = 0
    this.fari = new T.Mesh(g, materiale(`in vec3 position;in vec4 iP;out vec2 vU;out vec3 vP;void main(){vU=position.xz;float s=sin(iP.w),c=cos(iP.w);vec3 p=vec3(position.x*(1.+position.z*1.7),.05,position.z*13.+1.9);vP=vec3(p.x*c+p.z*s,0.,-p.x*s+p.z*c)+iP.xyz;vP.y=max(altezza(vP.xz)+.07,vP.y);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);if(uLumi<.01)gl_Position=vec4(2.,2.,2.,1.);}`,
      `in vec2 vU;in vec3 vP;void main(){taglia(vP);float a=exp(-vU.x*vU.x*3.2)*smoothstep(0.,.12,vU.y)*pow(1.-vU.y,1.6);o=vec4(vec3(1.,.90,.68)*a*uLumi*.36,1.);}`, { transparent: true, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendEquation: T.AddEquation, depthWrite: false, side: T.DoubleSide })); this.fari.frustumCulled = false; this.fari.renderOrder = 55; this.M.scena.add(this.fari)
    const FM = C.fermate as any[]
    for (const [, , p] of C.linee) { const P: number[][] = [p[0]]; for (let i = 1; i < p.length; i++) { const [ax, an] = p[i - 1], [bx, bn] = p[i], l = Math.hypot(bx - ax, bn - an), m = Math.ceil(l / 2); for (let j = 1; j <= m; j++) P.push([ax + (bx - ax) * j / m, an + (bn - an) * j / m]) }
      const n = P.length, D = new Float32Array(n * 3), t = new Float32Array(n), st: number[] = []; let d = 0; P.forEach((q, i) => { if (i) d += Math.hypot(q[0] - P[i - 1][0], q[1] - P[i - 1][1]); D.set([q[0], -q[1], d], i * 3) })
      for (const f of FM) { let b = 1e9, k = 0; P.forEach((q, i) => { const e = Math.hypot(q[0] - f[0], q[1] - f[1]); if (e < b) { b = e; k = i } }); if (b < 9 && !st.some(s => Math.abs(s - k) < 60)) st.push(k) }
      let tt = 0; for (let i = 1; i < n; i++) { let m = 1e9; for (const s of st) m = Math.min(m, Math.abs(D[s * 3 + 2] - D[i * 3 + 2])); tt += (D[i * 3 + 2] - D[i * 3 - 1]) / Math.min(10.5, 1.2 + Math.sqrt(1.5 * m)); if (st.includes(i)) tt += 14; t[i] = tt }
      this.linee.push({ p: D, t, l: d, T: tt, n: Math.max(1, Math.round(tt / 190)) }) }
  }
  folla(x: number, z: number) { let d = .22; for (const [a, b, r, w] of FOLLA) { const q = ((x - a) ** 2 + (z + b) ** 2) / (r * r); if (q < 6) d += w * Math.exp(-q) } return Math.min(d, 1.7) }
  private locali = new Map<number[], { x: number; z: number; r: number; l: number[] }>()
  private vicini(L: number[], x: number, z: number, r: number) { let q = this.locali.get(L); if (!q || Math.hypot(q.x - x, q.z - z) > 12 || q.r !== r) { const N = this.N; q = { x, z, r, l: L.filter(i => (N[i * 2] - x) ** 2 + (N[i * 2 + 1] + z) ** 2 < r * r) }; this.locali.set(L, q) } return q.l }
  private vista_(x: number, z: number) { const dx = x - this.camP[0], dz = z - this.camP[1], d = Math.hypot(dx, dz) || 1; return (dx * this.avanti.x + dz * this.avanti.z) / d / (Math.hypot(this.avanti.x, this.avanti.z) || 1) > .28 }
  private camP = [0, 0]; private eta = 0
  private nasci(L0: number[], px: number, pz: number, r0: number, r1: number, f: (v: Via) => boolean): Ag | null {
    const L = this.vicini(L0, px, pz, r1); if (!L.length) return null; const strada = L0 === this.na
    for (let t = 0; t < 30; t++) { const i = L[Math.floor(Math.random() * L.length)], x = this.N[i * 2], z = -this.N[i * 2 + 1], d = Math.hypot(x - px, z - pz); if (d < r0 || d > r1) continue; if (this.eta > 1 && d < r1 * .8 && this.vista_(x, z)) continue                 // nessuno compare davanti agli occhi: si nasce di spalle o lontano
      const o = this.ad.get(i)!.filter(q => f(q[0])); if (!o.length) continue; const [v, k] = o[Math.floor(Math.random() * o.length)]; let dir = Math.random() < .5 ? 1 : -1; if (v.auto && v.ow && strada) dir = v.ow; if (dir > 0 ? k >= v.n.length - 1 : k <= 0) dir = -dir; if (v.ow && strada && dir !== v.ow) continue
      return { v, i: k, d: dir, s: 0, off: 0, ot: 0, vel: 0, va: 0, x, y: this.M.quota(x, z), z, fi: 0, t: 0, f: Math.random() * 6, sem: Math.floor(Math.random() * 1e6), scansa: 0, fermo: 0, k: 0 } }
    return null
  }
  private passo(a: Ag, dt: number, f: (v: Via) => boolean, auto: boolean): boolean {
    let resta = a.vel * dt; const N = this.N
    for (let g = 0; g < 8; g++) {
      const i0 = a.v.n[a.i], i1 = a.v.n[a.i + a.d]
      if (i1 === undefined) { const o = this.ad.get(i0)!.filter(q => f(q[0]) && (q[0] !== a.v)); let c: [Via, number, number][] = []; for (const [v, k] of o) { if (k < v.n.length - 1 && (!auto || v.ow !== -1)) c.push([v, k, 1]); if (k > 0 && (!auto || v.ow !== 1)) c.push([v, k, -1]) }
        if (!c.length) { if (auto && a.v.ow) return false; a.d *= -1; if (a.v.n[a.i + a.d] === undefined) return false; continue }
        const s = Math.sin(a.fi), k = Math.cos(a.fi); if (auto) { const e = c.filter(([v, j, d]) => { const p = v.n[j], q = v.n[j + d]; return (N[q * 2] - N[p * 2]) * s - (N[q * 2 + 1] - N[p * 2 + 1]) * k > -.3 * Math.hypot(N[q * 2] - N[p * 2], N[q * 2 + 1] - N[p * 2 + 1]) }); if (e.length) c = e }
        const q = c[Math.floor(Math.random() * c.length)]; a.v = q[0]; a.i = q[1]; a.d = q[2]; a.s = 0; continue }
      const ax = N[i0 * 2], an = N[i0 * 2 + 1], bx = N[i1 * 2], bn = N[i1 * 2 + 1], l = Math.hypot(bx - ax, bn - an)
      if (a.s + resta >= l) { resta -= l - a.s; a.s = 0; a.i += a.d; continue }
      a.s += resta; const t = a.s / (l || 1), ux = (bx - ax) / (l || 1), un = (bn - an) / (l || 1); a.off += (a.ot + a.scansa - a.off) * Math.min(1, dt * (a.scansa ? 5 : 1.6))
      let X = ax + (bx - ax) * t + un * a.off, Z = -(an + (bn - an) * t - ux * a.off)
      if (!auto && this.suolo.v(X, Z) === 1) { a.off *= .8; X = ax + (bx - ax) * t + un * a.off; Z = -(an + (bn - an) * t - ux * a.off) }
      const k = Math.min(1, dt * (auto ? 6 : 8)); a.x += (X - a.x) * k; a.z += (Z - a.z) * k; const g2 = Math.atan2(ux, -un); let e = g2 - a.fi; e = Math.atan2(Math.sin(e), Math.cos(e)); a.fi += e * Math.min(1, dt * (auto ? 4 : 5)); return true
    }
    return true
  }
  campanello() {               // chi e' davanti e vicino si sposta di lato
    const g = this.giocatore; let n = 0; for (const a of this.persone) { const dx = a.x - g.x, dz = a.z - g.z, d = Math.hypot(dx, dz); if (d > 16) continue; const s = Math.sin(g.fi), c = Math.cos(g.fi); if (dx * s + dz * c < -1) continue; const lato = dx * c - dz * s > 0 ? 1 : -1, w = Math.cos(a.fi - g.fi) > 0 ? 1 : -1; a.scansa = -lato * w * 2.2; a.t = 3; a.fermo = 0; n++ } return n
  }
  private vistaP = false; private sal = [1e6, 0]; private quiete = 0; private pg = [0, 0]
  aggiorna(dt: number, tempo: number, cam: T.Vector3) {
    const g = this.giocatore, q = this.M.q, no = U.uNotte.value, px = g.x, pz = g.z, alto = cam.y - this.M.suolo(cam.x, cam.z), pedo = (v: Via) => v.cl <= 5 && (v.cl <= 2 || Math.random() < .3), car = (v: Via) => !!v.auto && v.cl >= 2, cic = (v: Via) => v.bici > 1 && !v.sca && v.cl <= 4
    const sl = Math.hypot(px - this.sal[0], pz - this.sal[1]) > 25; this.sal = [px, pz]; if (sl) this.eta = 0; this.eta += dt; this.camP = [cam.x, cam.z]                    // appena arrivati (o teletrasportati) la gente c'e' gia'
    const R = 85, visti = alto < 110, fol = this.folla(px, pz); const nP = visti ? Math.round(q.gente * .56 * Math.min(1, fol * .72) * (1 - .52 * no) * this.densita) : 0          // ogni elemento e' una coppia
    let prove = 0; while (this.persone.length < nP && prove++ < (this.eta < 1 ? 60 : 10)) { const a = this.nasci(this.nd, px, pz, this.persone.length < nP * .6 ? 6 : 42, R, pedo); if (!a) break; a.va = .85 + Math.random() * .6; a.ot = (Math.random() - .5) * (a.v.cl === 1 ? 4.4 : 2.2); a.off = a.ot; { const c = COPPIE[Math.floor(Math.random() * COPPIE.length)]; a.k = modello(c[0]); a.k2 = modello(c[1]); if (a.k2 === a.k) a.k2 = (a.k + 2) % 8; a.sem2 = Math.floor(Math.random() * 1e6); a.lato = Math.random() < .5 ? 1 : -1 } if (Math.random() < .2) a.fermo = 4 + Math.random() * 25; this.passo(a, .01, pedo, false); if (this.suolo.v(a.x, a.z) !== 1) this.persone.push(a) }
    { const m = Math.hypot(px - this.pg[0], pz - this.pg[1]); this.quiete = m > .4 * dt ? 0 : this.quiete + dt; this.pg = [px, pz] }
    // davanti alla balaustra del Piazzale nessuno copre il panorama: chi c'e' gia' si toglie all'arrivo, chi si avvicina torna indietro
    const bv = g.vista, nuova = !!bv && !this.vistaP; this.vistaP = !!bv
    const via: Ag[] = []
    for (const a of this.persone) { const dx = a.x - px, dz = a.z - pz, d = Math.hypot(dx, dz); if (d > R + 12 || (this.persone.length - via.length > nP + 4 && d > 45 && !this.vista_(a.x, a.z))) { via.push(a); continue }
      if (bv) { const e = Math.hypot(a.x - bv[0], a.z - bv[1]); if (e < 9 && (nuova || e < 4)) { via.push(a); continue } if (e < 9 && (a.x - bv[0]) * Math.sin(a.fi) + (a.z - bv[1]) * Math.cos(a.fi) < 0 && a.v.n[a.i + a.d] !== undefined) { const N = this.N, p = a.v.n[a.i], q = a.v.n[a.i + a.d], l = Math.hypot(N[q * 2] - N[p * 2], N[q * 2 + 1] - N[p * 2 + 1]); a.i += a.d; a.d *= -1; a.s = Math.max(0, l - a.s); a.ot *= -1; a.off *= -1; a.fermo = 0 } }
      if (a.t > 0) { a.t -= dt; if (a.t <= 0) a.scansa = 0 } if (a.fermo > 0) a.fermo -= dt; else if (Math.random() < dt * .012) a.fermo = 3 + Math.random() * 14
      a.vel += ((a.fermo > 0 ? 0 : a.va * (a.t > 0 ? 1.7 : 1)) - a.vel) * Math.min(1, dt * 4)
      if (d < 1.5 && !a.t && g.modo !== 'auto') { const lato = Math.sin(a.fi) * dz - Math.cos(a.fi) * dx; a.scansa = lato > 0 ? -1.1 : 1.1; a.t = 1.2 } if (g.modo === 'auto' && d < 9 && !a.t) this.campanello()
      if (a.vel > .02 || a.scansa) { if (!this.passo(a, dt, pedo, false)) via.push(a) } a.f += a.vel * dt * 4.1; if (a.vel < .05) a.f += dt
      // nessuno si pianta davanti agli occhi: spazio personale stretto mentre ci si muove, largo per chi si e' fermato a guardare
      { const ex = a.x - px, ez = a.z - pz, e = Math.hypot(ex, ez) || .01, rg = this.quiete > 1.5 ? 5 : 1.7; if (e < rg && g.modo !== 'auto') { const s = Math.min(rg - e, dt * (e < 1.7 ? 7 : 1.8)), nx = a.x + ex / e * s, nz = a.z + ez / e * s; if (this.suolo.v(nx, nz) !== 1) { a.x = nx; a.z = nz } if (a.fermo > 0) a.fermo = 0 } }
      const y = this.M.quota(a.x, a.z); a.y += (y - a.y) * Math.min(1, dt * 12)
      // il compagno cammina di fianco; se di fianco c'e' un muro o chi guarda, passa dietro di un passo
      { const s = Math.sin(a.fi), c = Math.cos(a.fi), lt = a.lato! * .60; let bx = a.x + c * lt, bz = a.z - s * lt; if (this.suolo.v(bx, bz) === 1 || Math.hypot(bx - px, bz - pz) < 1.1) { bx = a.x - s * .8; bz = a.z - c * .8 } if (a.x2 === undefined || Math.hypot(a.x2 - bx, a.z2! - bz) > 4) { a.x2 = bx; a.z2 = bz; a.y2 = a.y } const k = Math.min(1, dt * 5); a.x2 += (bx - a.x2) * k; a.z2! += (bz - a.z2!) * k; a.y2! += (this.M.quota(a.x2, a.z2!) - a.y2!) * Math.min(1, dt * 12) } }
    if (via.length) this.persone = this.persone.filter(a => !via.includes(a))
    const G = this.O.gente; this.nO = 0; for (const x of G) x.zero(); this.bici.zero()
    const vesti = (a: { sem: number; k: number; f: number }, x: number, y: number, z: number, fi: number, moto: number) => { if ((x - cam.x) ** 2 + (z - cam.z) ** 2 < 1 && Math.abs(cam.y - y) < 3) return; if ((x - cam.x) * this.avanti.x + (z - cam.z) * this.avanti.z < -7) return; this.ombra(x, y, z, fi, moto === -1 ? .30 : .44, moto === -1 ? .95 : .44); G[a.k].metti(x, y, z, fi, STOFFE[a.sem % 12], a.sem % 97, a.k === 1 || a.k === 5 ? STOFFE[(a.sem >> 5) % 12] : CALZONI[(a.sem >> 4) % 7], 0, .94 + (a.sem % 13) * .009, (a.k % 2 ? .95 : 1.0) * (.96 + (a.sem % 11) * .008), moto, a.f) }
    if (visti) { for (const a of this.persone) { const f = a.vel < .15 ? a.lato! * .85 : 0, m = Math.min(1.2, a.vel / 1.25); vesti(a, a.x, a.y, a.z, a.fi + f, m); vesti({ sem: a.sem2!, k: a.k2!, f: a.f + .5 }, a.x2!, a.y2!, a.z2!, a.fi - f, m) } for (const [x, y, z, fi, s] of this.O.seduti) if ((x - px) ** 2 + (z - pz) ** 2 < 4900) vesti({ sem: Math.floor(caso(s, 3) * 1e6), k: Math.floor(caso(s, 4) * 8), f: tempo + s }, x, y, z, fi, -2) }
    // ciclisti e automobili
    const mandria = (L: Ag[], n: number, nodi: number[], f: (v: Via) => boolean, r1: number, auto: boolean) => {
      if (L.length < n) { const a = this.nasci(nodi, px, pz, L.length < n * .5 && L.length < 6 ? 30 : r1 * .55, r1, f); if (a) { a.k = Math.floor(Math.random() * (auto ? 3 : 8)); a.va = auto ? 0 : 3.6 + Math.random() * 1.6; L.push(a) } }
      for (let i = L.length - 1; i >= 0; i--) { const a = L[i], d = Math.hypot(a.x - px, a.z - pz); if (d > r1 * 1.25) { L.splice(i, 1); continue }
        const vm = auto ? [0, 3, 4.5, 6.5, 9.5, 11, 12.5][a.v.cl] || 6 : a.va; a.ot = auto ? (a.v.ow ? (a.v.cl >= 4 ? .9 : 0) : a.v.cl >= 3 ? 1.75 : .9) : .9; let lim = vm; const s = Math.sin(a.fi), c = Math.cos(a.fi), oc = (x: number, z: number, r: number) => { const dx = x - a.x, dz = z - a.z, av = dx * s + dz * c, la = Math.abs(dx * c - dz * s); if (av > .5 && av < r && la < (auto ? 1.7 : 1.1)) lim = Math.min(lim, Math.max(0, (av - (auto ? 6.2 : 2.4)) * .9)) }
        oc(px, pz, auto ? 17 : 6); if (auto) { for (const b of L) if (b !== a && Math.cos(b.fi - a.fi) > -.2) oc(b.x, b.z, 16); for (const b of this.persone) if (Math.abs(b.x - a.x) < 14 && Math.abs(b.z - a.z) < 14) oc(b.x, b.z, 11) } else for (const b of this.persone) if (Math.abs(b.x - a.x) < 5 && Math.abs(b.z - a.z) < 5) oc(b.x, b.z, 5)
        a.vel += Math.max(-7 * dt, Math.min(2.2 * dt, lim - a.vel)); if (a.vel < .15) a.t += dt; else a.t = 0; if (a.t > 14 && d > 30) { L.splice(i, 1); continue }
        if (!this.passo(a, dt, f, auto)) { L.splice(i, 1); continue } a.f += a.vel * dt / (auto ? .31 : .34); const y = this.M.quota(a.x, a.z); a.y += (y - a.y) * Math.min(1, dt * 10) } }
    mandria(this.ciclisti, visti ? Math.round(9 * (q.gente / 110) * (1 - .4 * no)) : 0, this.nd, cic, 120, false); void car
    let nf = 0; const faro = (x: number, y: number, z: number, fi: number) => { if (nf < 48) { this.fP.set([x, y, z, fi], nf * 4); nf++ } }
    for (const a of this.ciclisti) { this.bici.metti(a.x, a.y, a.z, a.fi, VERNICI[a.sem % 10], 0, undefined, 0, 1, 1, 1, a.f); vesti({ sem: a.sem, k: a.k, f: a.f * .55 }, a.x, a.y, a.z, a.fi, -1) }
    const A = this.O.auto; for (const x of A) x.zero(); for (const [x, y, z, fi, k, c] of this.O.sosta) { A[k].metti(x, y, z, fi, VERNICI[c], 0, undefined, this.pend(x, z, fi)); this.ombra(x, y, z, fi, 1.15, 2.5) } for (const a of this.traffico) { A[a.k].metti(a.x, a.y, a.z, a.fi, VERNICI[a.sem % 10], 0, undefined, this.pend(a.x, a.z, a.fi), 1, 1, 1, a.f); this.ombra(a.x, a.y, a.z, a.fi, 1.15, 2.5); faro(a.x, a.y, a.z, a.fi) }
    this.tramM.zero(); this.tramT.zero(); this.tramPos.length = 0
    for (const L of this.linee) for (let k = 0; k < L.n; k++) { const t = (tempo + 40 + k * L.T / L.n) % L.T; let a = 0, b = L.t.length - 1; while (b - a > 1) { const m = a + b >> 1; L.t[m] <= t ? a = m : b = m } const D = L.p, w = L.t[b] > L.t[a] ? Math.min(1, (t - L.t[a]) / (L.t[b] - L.t[a])) : 0, d = D[a * 3 + 2] + (D[b * 3 + 2] - D[a * 3 + 2]) * w
      const pt = (s: number): [number, number] => { let i = 0, j = D.length / 3 - 1; while (j - i > 1) { const m = i + j >> 1; D[m * 3 + 2] <= s ? i = m : j = m } const e = (s - D[i * 3 + 2]) / (D[j * 3 + 2] - D[i * 3 + 2] || 1); return [D[i * 3] + (D[j * 3] - D[i * 3]) * e, D[i * 3 + 1] + (D[j * 3 + 1] - D[i * 3 + 1]) * e] }
      if (d < 36) continue; const [hx, hz] = pt(d); if (Math.hypot(hx - cam.x, hz - cam.z) > 700) continue; this.tramPos.push({ x: hx, y: this.M.quota(hx, hz) + 1, z: hz, v: Math.min(1, (L.t[b] - L.t[a]) < .5 ? 1 : .1) })
      const pz_ = (s0: number, s1: number): [number, number, number, number] => { const [ax, az] = pt(s0), [bx, bz] = pt(s1); return [(ax + bx) / 2, (az + bz) / 2, Math.atan2(ax - bx, az - bz), 0] }
      for (let m = 0; m < 4; m++) { const [x, z, fi] = pz_(d - 1.6 - m * 8, d - 1.6 - m * 8 - 7.9); this.tramM.metti(x, this.M.quota(x, z), z, fi, undefined, 0, undefined, this.pend(x, z, fi)) }
      const [x, z, fi] = pz_(d + 1, d - 1); this.tramT.metti(x, this.M.quota(x, z), z, fi, undefined, 0, undefined, 0, 1, 1, 1); const [x2, z2, f2] = pz_(d - 33.8, d - 35); this.tramT.metti(x2, this.M.quota(x2, z2), z2, f2 + Math.PI); faro(x, this.M.quota(x, z), z, fi) }
    this.stick.zero(); this.manubrio.zero(); this.extra?.(vesti, faro); this.stick.fine(); this.manubrio.fine(); for (const x of G) x.fine(); for (const x of A) x.fine(); this.bici.fine(); this.tramM.fine(); this.tramT.fine()
    const go = this.terra.geometry as T.InstancedBufferGeometry, fz = Math.max(q.ombre ? 0 : .52 * (1 - no), .5 * no); (this.terra.material as any).uniforms.uFz.value = fz; go.instanceCount = this.nO; this.terra.visible = fz > .02 && alto < 160; go.attributes.iP.needsUpdate = go.attributes.iQ.needsUpdate = true
    const gf = this.fari.geometry as T.InstancedBufferGeometry; gf.instanceCount = no > .3 ? nf : 0; gf.attributes.iP.needsUpdate = true
  }
  extra: ((v: (a: { sem: number; k: number; f: number }, x: number, y: number, z: number, fi: number, moto: number) => void, f: (x: number, y: number, z: number, fi: number) => void) => void) | null = null
  ombra(x: number, y: number, z: number, fi: number, w: number, l: number) { if (this.nO < 400) { this.oP.set([x, y, z, fi], this.nO * 4); this.oQ.set([w, l], this.nO * 2); this.nO++ } }
  pend(x: number, z: number, fi: number, l = 1.3) { const s = Math.sin(fi) * l, c = Math.cos(fi) * l; return Math.atan2(this.M.quota(x + s, z + c) - this.M.quota(x - s, z - c), 2 * l) }
}
