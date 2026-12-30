import * as T from 'three'
import type { Mondo } from './mondo'
import type { Vita } from './vita'
import { VERNICI } from './oggetti'
import { LUOGHI } from './testi'
export type Modo = 'piedi' | 'bici' | 'auto'
type Posa = { p: T.Vector3; yaw: number; pitch: number; fov: number }
const G = Math.PI / 180, morbido = (t: number) => { t = Math.max(0, Math.min(1, t)); return t * t * t * (t * (6 * t - 15) + 10) }, giro = (a: number) => Math.atan2(Math.sin(a), Math.cos(a))
/** Angolo ovest della balaustra: scelto misurando sul rilievo LiDAR da dove nessuna chioma copre la citta' */
export const PANORAMA = { x: 692, z: 1082, yaw: -39.5, pitch: -3.6, fov: 42 }
const ATTORNO = [[0, 0], [.33, 0], [-.33, 0], [0, .33], [0, -.33], [.23, .23], [-.23, .23], [.23, -.23], [-.23, -.23]], TELAIO = [[.95, 0], [.45, .3], [.45, -.3], [0, .25], [0, -.25], [0, 0], [-.7, 0]]   // ingombro di chi cammina e della bici: avanti, di lato
const CORPO = { piedi: { v: 2.3, vv: 5.6, occhio: 1.68, d: 3.9, h: 1.72 }, bici: { v: 10.5, vv: 10.5, occhio: 1.66, d: 5.0, h: 1.9 }, auto: { v: 12.5, vv: 19, occhio: 1.32, d: 7.6, h: 1.9 } }
/** Partenza: la stessa inquadratura del menu dei luoghi, con la bici qualche passo piu' avanti */
const INIZIO = (() => { const l = LUOGHI.find(l => l.k === 'duomo')!, r = l.yaw * G; return { x: l.x + Math.sin(r) * 4.6, z: l.z - Math.cos(r) * 4.6, yaw: r, pitch: (l.p || 0) * G } })()
/** Quello che il ciclista guarda lungo la corsa: posizione sul percorso (da, a), bersaglio e quota */
const SGUARDI: [number, number, number, number, number, number, number][] = [ // x,z inizio - x,z fine - bersaglio x,z,quota
  [-108, 31.8, -64, 15, -20, -6, 74], [-66, 30, -100, 31, -80, 0, 62], [-126, 165, -124, 236, -198, 189, 60], [-112, 255, -64, 255, -76, 272, 72], [-52, 352, -14, 440, 24, 426, 100], [-60, 588, -150, 570, -222, 600, 52], [-211, 562, -223, 587, -450, 470, 52],
  [-90, 735, 130, 800, 20, 440, 88], [330, 830, 560, 880, 545, 510, 92], [640, 900, 760, 945, 735, 943, 80], [1318, 1290, 1290, 1420, 72, 0, 110], [900, 1200, 806, 1170, 72, 0, 120]]
export type Tappa = { x: number; z: number; k: string }
const TAPPE: Tappa[] = [{ x: -108, z: 31.8, k: 'duomo' }, { x: -127, z: 55, k: 'viaroma' }, { x: -125, z: 180, k: 'repubblica' }, { x: -112, z: 255, k: 'orsanmichele' }, { x: -54, z: 268, k: 'calzaiuoli' }, { x: -51, z: 362, k: 'signoria' }, { x: -14, z: 462, k: 'uffizi' }, { x: -101, z: 573, k: 'archibusieri' }, { x: -208, z: 575, k: 'pontevecchio' }, { x: -100, z: 735, k: 'torrigiani' }, { x: 420, z: 860, k: 'serristori' }, { x: 690, z: 915, k: 'poggi' }, { x: 1190, z: 960, k: 'ferrucci' }, { x: 1318, z: 1250, k: 'viale' }, { x: 850, z: 1185, k: 'arrivo' }]

export class Gioco {
  modo: Modo = 'bici'; vista: 'terza' | 'prima' = 'prima'; x = INIZIO.x; z = INIZIO.z; y = 50; yaw = INIZIO.yaw; pitch = INIZIO.pitch; rotta = INIZIO.yaw; vel = 0; volo = 0; hv = 0; passi = 0; sterzo = 0; fov = 62; zoom = 1; fermo = false
  tasti = new Set<string>(); leva = { x: 0, y: 0 }; tour: { s: number; L: number; v: number; dy: number; dp: number; fermo: number } | null = null; scena: { t: number; f: (t: number) => Posa; T: number; poi: () => void } | null = null
  private P: number[][] = []; private S: number[] = []; private vmax: number[] = []; private sg: [number, number, T.Vector3][] = []; tappe: { s: number; k: string }[] = []; private mira = 0; private torna = false; private ultima = 0; private dc = 5; private mix: { da: Posa; t: number; T: number } | null = null; private posa: Posa = { p: new T.Vector3(), yaw: 0, pitch: 0, fov: 60 }
  evento: (n: string, d?: any) => void = () => {}
  constructor(public M: Mondo, public V: Vita, public cam: T.PerspectiveCamera) { V.extra = (vesti, faro) => this.avatar(vesti, faro) }
  // ------------------------------------------------ dove si puo' stare
  libero(x: number, z: number, modo: Modo = this.modo, r = this.rotta) {
    const S = this.V.suolo, s = Math.sin(r), c = -Math.cos(r)
    if (modo === 'piedi') { for (const [a, b] of ATTORNO) if (S.v(x + a, z + b) === 1) return false; return true }
    if (modo === 'bici') { for (const [f, l] of TELAIO) { const v = S.v(x + s * f - c * l, z + c * f + s * l); if (v !== 0 && v !== 3) return false } return true }
    for (const f of [1.7, 0, -1.7]) for (const l of [-.55, .55]) if (S.v(x + s * f - c * l, z + c * f + s * l) !== 3) return false
    return true
  }
  /** tratto di strada carrabile piu' vicino: punto sull'asse e verso di marcia */
  strada(x: number, z: number) {
    const N = this.V.N; let m = 1e12, o: { x: number; z: number; r: number; d: number; id: number } | null = null
    for (const v of this.V.vie) { if (!v.auto || v.cl < 2) continue; for (let i = 0; i < v.n.length - 1; i++) { const ax = N[v.n[i] * 2], az = -N[v.n[i] * 2 + 1], bx = N[v.n[i + 1] * 2], bz = -N[v.n[i + 1] * 2 + 1], ux = bx - ax, uz = bz - az, l2 = ux * ux + uz * uz || 1, t = Math.max(0, Math.min(1, ((x - ax) * ux + (z - az) * uz) / l2)), px = ax + ux * t, pz = az + uz * t, d = (px - x) ** 2 + (pz - z) ** 2; if (d >= m) continue; let r = Math.atan2(ux, -uz); if (v.ow < 0) r += Math.PI; if (!this.libero(px, pz, 'auto', r)) continue; if (!v.ow && Math.cos(r - this.yaw) < 0) r += Math.PI; m = d; o = { x: px, z: pz, r, d: Math.sqrt(d), id: v.id } } }
    return o
  }
  via(x = this.x, z = this.z) {
    const N = this.V.N, C = this.V.O.citta; let m = 30 * 30, id = -1
    for (const v of this.V.vie) { const nm = C.vie[v.id][0]; if (!C.nomi[nm]) continue; for (let i = 0; i < v.n.length - 1; i++) { const ax = N[v.n[i] * 2], az = -N[v.n[i] * 2 + 1]; if (Math.abs(ax - x) > 260 || Math.abs(az - z) > 260) continue; const ux = N[v.n[i + 1] * 2] - ax, uz = -N[v.n[i + 1] * 2 + 1] - az, t = Math.max(0, Math.min(1, ((x - ax) * ux + (z - az) * uz) / (ux * ux + uz * uz || 1))), d = (ax + ux * t - x) ** 2 + (az + uz * t - z) ** 2; if (d < m) { m = d; id = nm } } }
    return id < 0 ? '' : C.nomi[id] as string
  }
  // ------------------------------------------------ cambi di stato
  private stacca(T_ = .9) { this.mix = { da: { p: this.cam.position.clone(), yaw: -this.cam.rotation.y, pitch: this.cam.rotation.x, fov: this.cam.fov }, t: 0, T: T_ } }
  ferma() { this.affaccio = null; if (this.tour) { this.tour = null; this.scendi(); this.evento('tour', false) } this.scena = null }
  /** la corsa guidata si guarda da fuori; appena si prendono i comandi si torna agli occhi di chi guida */
  private daFuori = false; private scendi() { if (this.daFuori) { this.daFuori = false; this.vista = 'prima' } }
  cambiaVista() { this.stacca(.7); this.vista = this.vista === 'prima' ? 'terza' : 'prima'; this.dc = CORPO[this.modo].d; if (this.tour) this.daFuori = this.vista === 'terza' }
  guida() { if (!this.tour) return; this.stacca(1.3); this.ferma(); this.vel = 4 }
  cambia(modo: Modo, dolce = true) {
    if (this.volo) { this.atterra(); return true } if (dolce) this.stacca(.7); this.ferma(); const prima = this.modo; if (this.torna) { this.torna = false; this.vista = 'terza' }
    if (modo === 'auto') { const s = this.strada(this.x, this.z); if (!s) return false; this.x = s.x; this.z = s.z; this.rotta = s.r; this.yaw = s.r; if (s.d > 14) { this.mix = null; this.evento('lontano', this.via(s.x, s.z)) } }
    else if (!this.libero(this.x, this.z, modo)) { const q = this.V.suolo.vicina(this.x, this.z, (_, x, z) => this.libero(x, z, modo)); if (!q) return false; this.x = q[0]; this.z = q[1] }
    this.modo = modo; this.vel = 0; this.y = this.M.quota(this.x, this.z); if (prima !== modo) this.rotta = modo === 'auto' ? this.rotta : this.yaw; if (modo !== 'piedi' && !this.libero(this.x, this.z)) for (let i = 1; i < 16; i++) { const r = this.rotta + (i & 1 ? 1 : -1) * (i + 1 >> 1) * Math.PI / 8; if (this.libero(this.x, this.z, modo, r)) { this.rotta = this.yaw = r; break } }
    this.evento('modo', modo); return true
  }
  /** teletrasporto: luoghi, mappa, collegamenti condivisi */
  vai(x: number, z: number, yaw = this.yaw, pitch = -.08, inVolo = false) {
    this.ferma(); this.mix = null; this.vel = 0; if (inVolo && this.volo) { this.x = x; this.z = z; this.y = this.M.suolo(x, z) + this.hv; return } this.volo = this.hv = 0; if (this.modo === 'piedi') { this.modo = 'bici'; this.evento('modo', 'bici') } if (this.torna) { this.torna = false; this.vista = 'terza' } this.yaw = this.rotta = yaw; this.pitch = pitch
    if ((this.modo as Modo) === 'auto') { const s = this.strada(x, z); if (s) { x = s.x; z = s.z; this.rotta = this.yaw = s.r } }
    else if (!this.libero(x, z)) { const p = this.V.suolo.vicina(x, z, v => v === 0 || v === 3); if (p) [x, z] = p; this.x = x; this.z = z; this.sbroglia(); x = this.x; z = this.z }
    this.x = x; this.z = z; this.y = this.M.quota(x, z); this.dc = CORPO[this.modo].d; this.fov = this.cam.aspect < 1 ? 74 : 62
  }
  /** si stacca da terra e si vola sopra i tetti; dal Piazzale ci si lancia dalla balaustra verso la citta' */
  decolla() { if (this.volo) return; const giu = this.modo === 'piedi'; this.ferma(); if (this.torna) { this.torna = false; this.vista = 'terza' } this.stacca(1.5); this.modo = 'bici'; this.hv = giu ? 30 : 45; this.volo = 1; this.pitch = giu ? -.16 : -.36; this.vel = 0; this.evento('volo', true) }
  vola(su: number) {             // rotella: un passo in su stacca da terra, scendendo si torna in strada
    if (this.scena) return
    if (su > 0) { if (!this.hv) this.decolla(); else this.hv = Math.min(700, this.hv * (1 + .22 * su)) }
    else if (this.hv) { this.hv *= 1 + .22 * su; if (this.hv < 20) this.atterra() }
  }
  atterra() { this.stacca(1.3); this.hv = this.volo = 0; this.modo = 'bici'; this.vel = 0; const m = this.modo as Modo; if (m === 'auto') { const s = this.strada(this.x, this.z); if (s) { this.x = s.x; this.z = s.z; this.rotta = this.yaw = s.r } } else { this.rotta = this.yaw; if (!this.libero(this.x, this.z)) { const p = this.V.suolo.vicina(this.x, this.z, v => v === 0 || v === 3); if (p) [this.x, this.z] = p; this.sbroglia() } } this.pitch = -.1; this.y = this.M.quota(this.x, this.z); this.fov = 62; this.evento('volo', false) }
  // ------------------------------------------------ corsa guidata
  prepara(giro_: number[][]) {
    let P = giro_.map(p => [p[0], -p[1]]); const R: number[][] = [P[0]]
    for (let i = 1; i < P.length; i++) { const [a, b] = P[i - 1], [c, d] = P[i], l = Math.hypot(c - a, d - b), n = Math.max(1, Math.round(l / 1.5)); if (l < .05) continue; for (let j = 1; j <= n; j++) R.push([a + (c - a) * j / n, b + (d - b) * j / n]) }
    const S = this.V.suolo, W = 5; P = R.map((p, i) => { if (!i || i === R.length - 1) return p; let x = 0, z = 0, w = 0; for (let k = -W; k <= W; k++) { const q = R[Math.max(0, Math.min(R.length - 1, i + k))], g = Math.exp(-k * k / 9); x += q[0] * g; z += q[1] * g; w += g } const q = [x / w, z / w]; return S.v(q[0], q[1]) === 1 && S.v(p[0], p[1]) !== 1 ? p : q })
    this.P = P; this.S = [0]; for (let i = 1; i < P.length; i++) this.S.push(this.S[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]))
    this.vmax = P.map((p, i) => { const a = P[Math.max(0, i - 4)], b = P[Math.min(P.length - 1, i + 4)], k = Math.abs(giro(Math.atan2(b[0] - p[0], b[1] - p[1]) - Math.atan2(p[0] - a[0], p[1] - a[1]))) / 6; return Math.max(2.6, Math.min(p[0] > 1175 || p[1] > 1100 ? 10.5 : p[0] > -80 && p[1] > 700 ? 8 : 6.2, Math.sqrt(1.9 / (k + 1e-4)))) })
    for (let i = this.vmax.length - 2; i >= 0; i--) this.vmax[i] = Math.min(this.vmax[i], Math.sqrt(this.vmax[i + 1] ** 2 + 2 * 1.1 * (this.S[i + 1] - this.S[i])))
    const pos = (x: number, z: number, da = 0) => { let m = 1e9, k = 0; for (let i = da; i < P.length; i++) { const d = Math.hypot(P[i][0] - x, P[i][1] - z); if (d < m) { m = d; k = i } } return this.S[k] }
    // il percorso passa due volte dal lungarno: ogni punto si cerca dopo il precedente
    let k0 = 0; const indice = (s: number) => { let i = 0; while (i < this.S.length - 1 && this.S[i] < s) i++; return i }, dopo = (x: number, z: number) => { let m = 1e9, k = k0, fuori = 0; for (let i = k0; i < P.length; i++) { const d = Math.hypot(P[i][0] - x, P[i][1] - z); if (d < m) { m = d; k = i; fuori = 0 } else if (m < 25 && d > m + 30 && ++fuori > 12) break } k0 = k; return this.S[k] }; void pos; void indice
    this.sg = SGUARDI.map(q => { const a = dopo(q[0], q[1]), b = dopo(q[2], q[3]); return [a, b, new T.Vector3(q[4], q[6], q[5])] as [number, number, T.Vector3] }); k0 = 0; this.tappe = TAPPE.map(t => ({ s: dopo(t.x, t.z), k: t.k }))
  }
  parti(s = 0) { this.ultima = -1; this.modo = 'bici'; if (this.vista === 'prima') { this.vista = 'terza'; this.daFuori = true } this.scena = null; this.mix = null; this.volo = this.hv = 0; this.tour = { s, L: this.S[this.S.length - 1], v: 0, dy: 0, dp: 0, fermo: s ? 0 : 3 }; const [x, z, r] = this.sul(s); this.x = x; this.z = z; this.rotta = this.yaw = s ? r : INIZIO.yaw; this.y = this.M.quota(x, z); this.pitch = s ? -.06 : INIZIO.pitch; this.dc = CORPO.bici.d * (this.cam.aspect < 1 ? 1.15 : 1); this.evento('modo', 'bici'); this.evento('tour', true) }
  private sul(s: number): [number, number, number, number] { const S = this.S, P = this.P; let a = 0, b = S.length - 1; s = Math.max(0, Math.min(S[b], s)); while (b - a > 1) { const m = a + b >> 1; S[m] <= s ? a = m : b = m } const t = (s - S[a]) / (S[b] - S[a] || 1), i = Math.max(0, a - 1), j = Math.min(P.length - 1, b + 2); return [P[a][0] + (P[b][0] - P[a][0]) * t, P[a][1] + (P[b][1] - P[a][1]) * t, Math.atan2(P[j][0] - P[i][0], -(P[j][1] - P[i][1])), this.vmax[a]] }
  private corri(dt: number) {
    const t = this.tour!; let [x, z, r, vm] = this.sul(t.s); if (!this.M.pronto(x + Math.sin(r) * 150, z - Math.cos(r) * 150, 260)) vm = Math.min(vm, 1.2); const via = (t.fermo -= dt) < 0, v = via ? Math.min(14, vm * 2) : 0; t.v += Math.max(-5 * dt, Math.min(2.2 * dt, v - t.v)); t.s += t.v * dt; this.x = x; this.z = z; const e = giro(r - this.rotta); this.rotta += e * Math.min(1, dt * 6); this.sterzo += (e * 1.2 - this.sterzo) * Math.min(1, dt * 5); this.vel = t.v; this.passi += t.v * dt; this.y += (this.M.quota(x, z) - this.y) * Math.min(1, dt * 12)
    // sguardo: lungo la strada, oppure verso il monumento
    let q = 0, m: T.Vector3 | null = null; for (const [a, b, p] of this.sg) if (t.s > a - 6 && t.s < b + 6) { q = Math.min(morbido((t.s - a + 6) / 22), morbido((b + 6 - t.s) / 22)); m = p }
    let ty = r, tp = -.07; if (!via) { ty = INIZIO.yaw; tp = INIZIO.pitch } else if (m) { const dy = giro(Math.atan2(m.x - x, -(m.z - z)) - r); ty = r + Math.max(-1.75, Math.min(1.75, dy)) * q; tp += (Math.max(-.12, Math.min(.42, Math.atan2(m.y - this.y - 1.8, Math.hypot(m.x - x, m.z - z)) - .10)) - tp) * q }
    t.dy *= Math.exp(-dt * .5); t.dp *= Math.exp(-dt * .5); this.yaw += giro(ty + t.dy - this.yaw) * Math.min(1, dt * 2.2); this.pitch += (tp + t.dp - this.pitch) * Math.min(1, dt * 2.2)
    let q_ = 0; this.tappe.forEach((k, i) => { if (t.s >= k.s) q_ = i }); if (q_ !== this.ultima) { this.ultima = q_; this.evento('tappa', this.tappe[q_].k) }
    if (t.s >= t.L - .3) { this.tour = null; this.scendi(); this.arrivo(); this.evento('tour', false) }
  }
  // ------------------------------------------------ il panorama
  private largo() { return Math.max(PANORAMA.fov, Math.min(82, 2 * Math.atan(Math.tan(24 * G) / Math.max(.3, this.cam.aspect)) / G)) }
  private balaustra() { const q = this.V.suolo.vicina(PANORAMA.x, PANORAMA.z, (_, a, b) => this.libero(a, b, 'piedi'), 20) || [PANORAMA.x, PANORAMA.z], qui = (x: number, z: number) => new T.Vector3(x, this.M.quota(x, z) + CORPO.piedi.occhio, z), p = qui(q[0], q[1]); if (this.posto(p)) return p
    // schermo stretto (telefono in verticale): si arretra di qualche passo finche' lo stickman entra nell'inquadratura
    const s = Math.sin(PANORAMA.yaw * G), c = -Math.cos(PANORAMA.yaw * G); for (let d = .5; d < 6 && this.libero(p.x - s * d, p.z - c * d, 'piedi'); d += .5) { const w = qui(p.x - s * d, p.z - c * d); if (this.posto(w, 3.4)) return w }
    return p }
  private posaIn(p: T.Vector3, t: number): Posa { const e = morbido(t), cy = Math.atan2(72 - p.x, p.z) - .5 * G; return { p, yaw: cy + giro(PANORAMA.yaw * G - cy) * e, pitch: -1.0 * G + (PANORAMA.pitch + 1.0) * G * e, fov: 21 + (this.largo() - 21) * e } }
  /** dove si affaccia lo stickman: sul bordo sinistro dell'inquadratura, contro la balaustra, senza coprire i monumenti */
  private posto(p: T.Vector3, min = this.cam.aspect < 1 ? 3.4 : 4.2) {
    const m = Math.atan(Math.tan(this.largo() * G / 2) * this.cam.aspect)
    for (const f of [.80, .86, .92, .74]) { const a = PANORAMA.yaw * G - m * f, s = Math.sin(a), c = -Math.cos(a); let d = 0; while (d < 15 && this.libero(p.x + s * (d + .25), p.z + c * (d + .25), 'piedi')) d += .25; if (d > min && d < 15) { d = Math.min(d, 9); return [p.x + s * d, p.z + c * d] } }
    return null
  }
  affaccio: T.Vector3 | null = null
  private sistema(p: T.Vector3) { this.modo = 'piedi'; if (this.vista === 'prima') { this.affaccio = null; this.x = p.x; this.z = p.z; this.y = p.y - CORPO.piedi.occhio; this.yaw = this.rotta = PANORAMA.yaw * G; this.pitch = PANORAMA.pitch * G; this.vel = 0; this.fov = this.largo(); this.evento('modo', 'piedi'); return } if (this.vista === 'terza') { this.vista = 'prima'; this.torna = true } const q = this.posto(p); this.affaccio = q ? p.clone() : null; this.x = q ? q[0] : p.x; this.z = q ? q[1] : p.z; this.y = this.M.quota(this.x, this.z); this.yaw = this.rotta = PANORAMA.yaw * G; this.pitch = PANORAMA.pitch * G; this.vel = 0; this.fov = this.largo(); this.evento('modo', 'piedi') }
  arrivo() {                     // dalla bici la camera scivola fino alla balaustra e si apre sulla citta'
    const p = this.balaustra(), c = this.cam, da = c.position.clone(), y0 = -c.rotation.y, p0 = c.rotation.x, f0 = c.fov, fine = this.posaIn(p, 0), m = da.clone().lerp(p, .5), io = this.vista === 'prima'; m.y = Math.max(da.y, p.y) + 2.2; this.evento('panorama')
    this.scena = { t: 0, T: 17, f: s => { if (s < 7) { const e = morbido(s / 7), a = da.clone().lerp(m, e), b = m.clone().lerp(p, e); this.affaccio = null; const w = a.lerp(b, e); if (io) { w.copy(da).lerp(p, e); w.y = da.y + (p.y - da.y) * e; w.y = Math.max(w.y, this.M.quota(w.x, w.z) + 1.5) + Math.sin(s * 7.4) * .016 * Math.sin(Math.PI * e) } return { p: w, yaw: y0 + giro(fine.yaw - y0) * e, pitch: p0 + (fine.pitch - p0) * e, fov: f0 + (fine.fov - f0) * morbido((s - 2) / 5) } } if (this.modo !== 'piedi' || !io && !this.affaccio) this.sistema(p); return this.posaIn(p, (s - 7) / 10) }, poi: () => this.sistema(p) }
  }
  panorama() { this.ferma(); this.mix = null; this.volo = this.hv = 0; const p = this.balaustra(); this.sistema(p); this.evento('panorama'); this.scena = { t: 0, T: 9.5, f: s => this.posaIn(p, s / 9.5), poi: () => this.sistema(p) } }
  // ------------------------------------------------ sguardo
  guarda(dx: number, dy: number, k = 1) {
    if (this.scena) { if (Math.abs(dx) + Math.abs(dy) > 14 && this.scena.t > 1.2) { const p = this.posa; this.scena.poi(); this.scena = null; if (!this.affaccio && this.vista === 'terza') this.stacca(.8); this.yaw = p.yaw; this.pitch = p.pitch; this.fov = Math.max(40, p.fov) } return }
    const q = .0023 * k * Math.min(1, this.cam.fov / 60); if (this.tour) { this.tour.dy = Math.max(-2.6, Math.min(2.6, this.tour.dy + dx * q)); this.tour.dp = Math.max(-.6, Math.min(.7, this.tour.dp - dy * q)); return }
    this.yaw += dx * q; this.pitch = Math.max(-1.45, Math.min(1.2, this.pitch - dy * q)); this.mira = 2.2
  }
  // ------------------------------------------------ passo di simulazione
  aggiorna(dt: number) {
    if (this.fermo) { this.pubblica(); return } const K = this.tasti
    let fx = this.leva.x + (K.has('d') || K.has('arrowright') ? 1 : 0) - (K.has('a') || K.has('arrowleft') ? 1 : 0), fy = this.leva.y + (K.has('w') || K.has('arrowup') ? 1 : 0) - (K.has('s') || K.has('arrowdown') ? 1 : 0); const l = Math.hypot(fx, fy); if (l > 1) { fx /= l; fy /= l } const corsa = K.has('shift') || l > .97 && Math.hypot(this.leva.x, this.leva.y) > .97
    if (l > .3 && this.tour) this.guida(); if (l > .3 && this.scena && this.scena.t > 1) this.guarda(100, 0)
    if (l > .3 && !this.scena && !this.tour && this.modo === 'piedi') this.decolla()          // dalla balaustra non si cammina: si prende il volo
    if (this.scena) { const s = this.scena; s.t += dt; this.posa = s.f(Math.min(s.t, s.T)); if (s.t >= s.T) { s.poi(); this.scena = null; this.evento('arrivato') } }
    else if (this.tour) { this.corri(dt); if (this.tour) this.inquadra(dt) }
    else if (this.volo) {
      const v = (12 + this.hv * .6) * (corsa ? 2.4 : 1), s = Math.sin(this.yaw), c = -Math.cos(this.yaw); this.x = Math.max(-1700, Math.min(1950, this.x + (s * fy - c * fx) * v * dt)); this.z = Math.max(-1300, Math.min(2080, this.z + (c * fy + s * fx) * v * dt))
      const ax = (s * fy - c * fx) * 24, az = (c * fy + s * fx) * 24, y = Math.max(this.M.suolo(this.x, this.z) + this.hv, this.M.tetto(this.x, this.z) + 7, this.M.tetto(this.x + ax, this.z + az) + 5); this.y += (y - this.y) * Math.min(1, dt * 2.6); this.posa = { p: new T.Vector3(this.x, this.y, this.z), yaw: this.yaw, pitch: this.pitch, fov: 60 }
    } else if (this.affaccio && l < .1 && this.vista === 'prima') this.posa = { p: this.affaccio, yaw: this.yaw, pitch: this.pitch, fov: this.fov }
    else { if (this.affaccio) { this.affaccio = null; this.stacca(1.1); this.torna = false; this.vista = 'terza'; this.dc = 2.2 } if (this.modo !== 'piedi') this.pedala(dt, fx, fy, corsa); this.inquadra(dt) }
    // applica la posa, con sfumatura dopo i cambi bruschi
    let { p, yaw, pitch, fov } = this.posa; if (this.mix) { const m = this.mix; m.t += dt; const e = morbido(m.t / m.T); p = m.da.p.clone().lerp(p, e); yaw = m.da.yaw + giro(yaw - m.da.yaw) * e; pitch = m.da.pitch + (pitch - m.da.pitch) * e; fov = m.da.fov + (fov - m.da.fov) * e; if (m.t >= m.T) this.mix = null }
    this.cam.position.copy(p); this.cam.rotation.set(pitch, -yaw, 0, 'YXZ'); this.cam.fov = fov / this.zoom; this.pubblica()
  }
  private pubblica() { const g = this.V.giocatore; g.x = this.x; g.z = this.z; g.fi = Math.PI - this.rotta; g.vel = this.vel; g.modo = this.volo ? 'volo' : this.modo; if (!(this.affaccio || this.scena)) g.vista = null; else if (!g.vista) { const b = this.balaustra(); g.vista = [b.x, b.z] } }
  /** la bici e' di traverso contro qualcosa: prima si gira sul posto, poi si sposta del poco che basta, mai lontano */
  private sbroglia() {
    const G = [0, .25, -.25, .5, -.5, .8, -.8, 1.15, -1.15, 1.57, -1.57], va = (x: number, z: number) => G.find(a => this.libero(x, z, this.modo, this.rotta + a)); let a = va(this.x, this.z)
    if (a === undefined) { const q = this.V.suolo.vicina(this.x, this.z, (_, x, z) => (a = va(x, z)) !== undefined, 60); if (q) [this.x, this.z] = q } if (a) this.rotta += a
  }
  private avanza(dx: number, dz: number) {
    const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / .22)), su = this.modo === 'piedi' ? .45 : .26, ok = (x: number, z: number) => this.libero(x, z) && Math.abs(this.M.quota(x, z) - this.M.quota(this.x, this.z)) < su; dx /= n; dz /= n; let fatto = 0
    if (!this.libero(this.x, this.z)) this.sbroglia()
    for (let i = 0; i < n; i++) { if (ok(this.x + dx, this.z + dz)) { this.x += dx; this.z += dz; fatto++ } else if (this.modo === 'piedi') { if (ok(this.x + dx, this.z)) this.x += dx; else if (ok(this.x, this.z + dz)) this.z += dz; else break; fatto += .7 } else break; const q = this.M.quota(this.x, this.z); this.y += (q - this.y) * .35 }
    return fatto / n
  }
  /** pendenza della strada sotto le ruote: i punti finiti oltre un muro o un parapetto non contano */
  private pende(l: number, r = this.rotta) {
    const S = this.V.suolo, s = Math.sin(r), c = -Math.cos(r), q0 = this.M.quota(this.x, this.z), da = (g: number) => { let q = q0, d = 0; for (let e = .5; e <= l + .01; e += .5) { const x = this.x + s * e * g, z = this.z + c * e * g, k = this.M.quota(x, z); if (S.v(x, z) === 1 || Math.abs(k - q) > .3) break; q = k; d = e } return [q, d] }
    const [a, x] = da(1), [b, y] = da(-1); return x + y < .4 ? 0 : Math.max(-.22, Math.min(.22, Math.atan2(a - b, x + y)))
  }
  private pedala(dt: number, fx: number, fy: number, corsa: boolean) {
    const C = CORPO[this.modo], au = this.modo === 'auto', vm = corsa ? C.vv : C.v; let v = this.vel; const h = Math.tan(this.pende(3))
    if (fy > .05) v += (v < vm * fy ? (au ? 4.6 : 4.2) : -1.5) * dt; else if (fy < -.05) v += (v > .2 ? (au ? -10 : -6.5) : -2) * dt; else v -= Math.sign(v) * Math.min(Math.abs(v), (au ? 1.6 : .7) * dt); if (!au && Math.abs(v) > .5) v -= h * 2.2 * dt; v = Math.max(au ? -4 : -1.6, Math.min(vm * 1.15, v))
    this.sterzo += (fx - this.sterzo) * Math.min(1, dt * (au ? 5 : 7)); const w = this.sterzo * (au ? Math.min(1.15, Math.abs(v) * .22) : Math.min(1.9, .5 + Math.abs(v) * .5)) * (Math.abs(v) < .1 && au ? 0 : 1) * (v < -.1 ? -1 : 1) / (1 + Math.abs(v) * (au ? .035 : .05)), r0 = this.rotta; this.rotta += w * dt; if (!this.libero(this.x, this.z)) { this.rotta = r0 }
    if (Math.abs(v) > .02) {
      let k = this.avanza(Math.sin(this.rotta) * v * dt, -Math.cos(this.rotta) * v * dt)
      if (k < .5) for (const a of [.12, -.12, .3, -.3, .55, -.55, .85, -.85]) { const r = this.rotta + a * Math.sign(v); if (this.libero(this.x + Math.sin(r) * .5 * Math.sign(v), this.z - Math.cos(r) * .5 * Math.sign(v), this.modo, r)) { this.rotta += a * Math.sign(v) * Math.min(1, dt * 9); k = Math.max(k, this.avanza(Math.sin(r) * v * dt * .7, -Math.cos(r) * v * dt * .7)); v *= 1 - Math.min(1, dt * 1.6); break } }
      if (k < .05) { if (Math.abs(v) > 3) this.evento('urto'); v *= -.12 } this.passi += v * dt
    }
    this.yaw += giro(this.rotta - r0); this.mira -= dt; if (this.mira < 0 && Math.abs(v) > 1) { this.yaw += giro(this.rotta - this.yaw) * Math.min(1, dt * 1.7); this.pitch += (-.10 - h * .35 * -1 - this.pitch) * Math.min(1, dt * 1.1) }
    this.vel = v; this.y += (this.M.quota(this.x, this.z) - this.y) * Math.min(1, dt * 12)
  }
  private inquadra(dt: number) {
    const C = CORPO[this.modo], s = Math.sin(this.yaw), c = -Math.cos(this.yaw), rs = Math.sin(this.rotta), rc = -Math.cos(this.rotta)
    if (this.vista === 'prima') { const f = this.modo === 'auto' ? .55 : this.modo === 'bici' ? .0 : 0, b = this.modo === 'piedi' ? Math.sin(this.passi * 4.4) * .022 * Math.min(1, this.vel / 2) : 0; this.posa = { p: new T.Vector3(this.x + rs * f, this.y + C.occhio + b, this.z + rc * f), yaw: this.yaw, pitch: this.pitch, fov: this.fov += ((this.cam.aspect < 1 ? 74 : 62) + (this.modo === 'bici' ? Math.min(9, Math.abs(this.vel) * .75) : 0) - this.fov) * (Math.abs(this.vel) > .2 ? Math.min(1, dt * 1.6) : 0) }; return }
    const cp = Math.cos(this.pitch), sp = Math.sin(this.pitch), S = this.V.suolo, pv = (Math.hypot(this.x + 222, this.z - 600) < 62), D = C.d * (this.cam.aspect < 1 ? 1.15 : 1); let d = .5; const py = this.y + C.h
    for (; d < D; d += .25) { const x = this.x - s * cp * d, z = this.z - c * cp * d, y = py - sp * d + .12 * d, q = this.M.quota(x, z); if (S.v(x, z) === 1 && (pv || q > this.y - 2.2) && y < q + 30 || q > y - .3) break } d = Math.max(.6, d - .35)
    this.dc += (d - this.dc) * (d < this.dc ? Math.min(1, dt * 18) : Math.min(1, dt * 2.6)); const e = Math.min(this.dc, d + .3), lato = this.modo === 'piedi' ? .32 * Math.min(1, e / 3) : 0
    const p = new T.Vector3(this.x - s * cp * e - c * lato, py - sp * e + .12 * e, this.z - c * cp * e + s * lato); p.y = Math.max(p.y, this.M.quota(p.x, p.z) + .35); this.posa = { p, yaw: this.yaw, pitch: this.pitch, fov: this.cam.aspect < 1 ? 72 : 60 }; this.fov = 62
  }
  // ------------------------------------------------ chi sta in sella
  private guardone: number[] | null = null; private incl = 0
  private avatar(vesti: any, faro: any) {
    // uno stickman resta affacciato alla balaustra del Piazzale a guardare la citta'
    if (!this.affaccio && Math.hypot(this.cam.position.x - PANORAMA.x, this.cam.position.z - PANORAMA.z) < 130) { if (!this.guardone) { const q = this.posto(this.balaustra()); this.guardone = q ? [q[0], q[1]] : [] } const g = this.guardone; if (g.length) { const h = this.M.quota(g[0], g[1]), a = Math.PI - PANORAMA.yaw * G; this.V.ombra(g[0], h, g[1], a, .40, .40); this.V.stick.metti(g[0], h, g[1], a, [1, 1, 1], 0, undefined, 0, 1, 1, 0, performance.now() * .0008) } }
    if (this.fermo || this.volo || this.scena && this.modo === 'piedi' && !this.affaccio) return; const fi = Math.PI - this.rotta, pr = this.vista === 'prima' && !this.affaccio, V = this.V, y = this.y, vicino = !pr && !this.affaccio && this.dc < 1.1
    this.incl += (this.pende(1) - this.incl) * .2; void vesti; const omino = (fase: number, moto: number) => { V.ombra(this.x, y, this.z, fi, moto === -1 ? .30 : .40, moto === -1 ? .95 : .40); V.stick.metti(this.x, y, this.z, fi, [1, 1, 1], 0, undefined, 0, 1, 1, moto, fase) }                    // il giocatore e' uno stickman
    if (this.modo === 'piedi') { if (!pr && !vicino) omino(this.passi * 4.1 / Math.max(1, this.vel / 2.4) + performance.now() * .0008, Math.min(1.35, this.vel / 1.6)) }
    else if (this.modo === 'bici' && pr && !this.scena) {               // chi pedala vede il manubrio, che gira con lo sterzo
      const p = this.cam.position, s = Math.sin(this.rotta), c = -Math.cos(this.rotta), v = Math.min(1, Math.abs(this.vel) / 5), tr = Math.sin(this.passi * 5.1) * .0035 * v, su = this.cam.aspect < 1 ? .56 : .43, av = this.cam.aspect < 1 ? .80 : .66
      V.ombra(this.x, y, this.z, fi, .30, .95); V.manubrio.metti(p.x + s * av, p.y - su + tr, p.z + c * av, fi - this.sterzo * .30, VERNICI[5], 0, undefined, this.incl); faro(this.x, y, this.z, fi) }
    else if (this.modo === 'bici') { V.bici.metti(this.x, y, this.z, fi, VERNICI[5], 0, undefined, this.incl, 1, 1, 1, this.passi / .34); if ((!pr || this.scena) && !vicino) omino(this.passi / .34 * .55, -1); faro(this.x, y, this.z, fi) }
    else { V.ombra(this.x, y, this.z, fi, 1.15, 2.5); if (!pr) V.O.auto[0].metti(this.x, y, this.z, fi, VERNICI[7], 0, undefined, V.pend(this.x, this.z, fi), 1, 1, 1, this.passi / .31); faro(this.x, y, this.z, fi) }
  }
}
