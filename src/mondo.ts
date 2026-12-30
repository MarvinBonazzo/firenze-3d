import * as T from 'three'
import { pacco, immagine, livelli, type Pacco } from './dati'
import { U, materiale, materialeCitta } from './shader/comune'
import * as ST from './shader/terreno'
import * as SC from './shader/citta'
import * as SK from './shader/cielo'
import * as SA from './shader/acqua'

export const X0 = -1536, N1 = 1152, LW = 3328, LH = 3072
export type Qualita = 'bassa' | 'media' | 'alta'
export const PRESET = {
  // ombre: raggio (m) dell'ombra finissima rifatta a ogni fotogramma; ombre2: raggio di quella larga, rifatta solo quando ci si sposta
  bassa: { dprMax: 1, aniso: 2, msaa: 2, ombre: 0, ombre2: 60, latoOmbre: 1024, rifl: .2, gronde: 160, alberi: 55, gente: 40, lod: .8, bloom: 0, occl: 0, dett: 0, fini: false },
  media: { dprMax: 1.5, aniso: 4, msaa: 4, ombre: 26, ombre2: 88, latoOmbre: 2048, rifl: .33, gronde: 300, alberi: 85, gente: 110, lod: 1, bloom: 1, occl: 6, dett: 1, fini: true },
  alta: { dprMax: 2, aniso: 8, msaa: 4, ombre: 34, ombre2: 120, latoOmbre: 2048, rifl: .5, gronde: 480, alberi: 115, gente: 180, lod: 1.25, bloom: 1, occl: 12, dett: 2, fini: true },
}
const LUT = (() => { const t = new Uint16Array(65536); for (let i = 0; i < 65536; i++) t[i] = T.DataUtils.toHalfFloat(Math.min(i * .05 - 49, 3000)); return t })()

// foto ad alta definizione: fogli, larghezza e altezza di un riquadro, dove vanno, se si ripetono
const FINI: [string[], number, number, string, boolean][] = [[['materiali_a', 'materiali_b'], 1024, 1024, 'tMat', true], [['normali_a', 'normali_b'], 1024, 1024, 'tNor', true], [['facciate_a', 'facciate_b', 'facciate_c'], 1024, 1536, 'tFac', false], [['facciate_n_g'], 512, 768, 'tFacN', false], [['monumenti_a', 'monumenti_b'], 1536, 1536, 'tMon', false]]
export class Mondo {
  scena = new T.Scene(); tele = new Map<string, T.Mesh>(); citta: Record<'vicino' | 'leggero' | 'lontano', T.RawShaderMaterial>[]; ombraM: T.RawShaderMaterial
  alt!: Uint16Array; med!: Uint16Array; lon!: Uint16Array; impalcati: { x0: number; n1: number; w: number; h: number; z: Float32Array }[] = []
  terreno!: T.Mesh; terrMat: T.RawShaderMaterial; acqua!: T.Mesh; cielo: T.Mesh; pronti = 0; totale = 0; q = PRESET.media
  private get aniso() { return Math.min(this.q.aniso, this.anisoMax) } private anisoMax = 8
  constructor(public R: T.WebGLRenderer) {
    this.scena.matrixWorldAutoUpdate = true
    this.citta = [0, 1].map(TIPO => { const f = (d: any) => { const m = materiale(SC.VS, SC.FS, { side: T.DoubleSide, defines: { TIPO, ...d } }); m.userData.rif = r; return m }, r = materiale(SC.VS, SC.FS, { side: T.DoubleSide, defines: { TIPO, RIFL: 1 } }); return { vicino: f({}), leggero: f({ LEGGERO: 1 }), lontano: f({ LONTANO: 1 }) } }); this.terrMat = materialeCitta(ST.VS, ST.FS, { u: { uRif: { value: new T.Vector4() } } })
    this.ombraM = new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: 'precision highp float;uniform mat4 projectionMatrix,viewMatrix,modelMatrix;' + SC.VS_OMBRA, fragmentShader: 'precision lowp float;out vec4 o;void main(){o=vec4(1.);}', side: T.DoubleSide })
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3))
    this.cielo = new T.Mesh(g, materiale(SK.VS, SK.FS, { u: { uInv: { value: new T.Matrix4() }, uZeta: { value: 1 } }, depthWrite: false }))
    this.cielo.frustumCulled = false; this.cielo.renderOrder = 50; this.scena.add(this.cielo)
    this.anisoMax = R.capabilities.getMaxAnisotropy()
  }
  private tex(b: ImageBitmap, o: Partial<{ near: boolean; rep: boolean; mip: boolean; aniso: number }> = {}) {
    const t = new T.Texture(b as any); t.flipY = false; t.generateMipmaps = o.mip !== false; t.minFilter = o.near ? T.NearestFilter : t.generateMipmaps ? T.LinearMipmapLinearFilter : T.LinearFilter
    t.magFilter = o.near ? T.NearestFilter : T.LinearFilter; if (o.near) t.generateMipmaps = false; t.wrapS = t.wrapT = o.rep ? T.RepeatWrapping : T.ClampToEdgeWrapping; t.anisotropy = o.aniso || 1; t.premultiplyAlpha = false; t.needsUpdate = true; return t
  }
  // striscia verticale di livelli -> texture array
  private strato(b: ImageBitmap, h: number, rep: boolean) {
    const n = b.height / h, c = new OffscreenCanvas(b.width, b.height).getContext('2d', { willReadFrequently: true })!; c.drawImage(b, 0, 0)
    const t = new T.DataArrayTexture(new Uint8Array(c.getImageData(0, 0, b.width, b.height).data.buffer), b.width, h, n)
    t.format = T.RGBAFormat; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = this.aniso; t.wrapS = t.wrapT = rep ? T.RepeatWrapping : T.ClampToEdgeWrapping; t.needsUpdate = true; return t
  }
  // foglio di livelli in colonne -> texture array, decodificata nei Worker
  private async pila(f: string, w: number, h: number) {
    const L = await livelli(f + '.webp', h, w), d = new Uint8Array(w * h * 4 * L.length), t = new T.DataArrayTexture(d, w, h, L.length); L.forEach((x, i) => d.set(x, i * w * h * 4))
    t.format = T.RGBAFormat; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = this.aniso; t.needsUpdate = true; return t
  }
  // copia con alfa intatto: il canvas 2D premoltiplica, qui si passa da un contesto WebGL usa e getta
  stratoAlfa(b: ImageBitmap, h: number) {
    const gl = new OffscreenCanvas(1, 1).getContext('webgl2') as WebGL2RenderingContext, n = b.height / h, w = b.width, t = gl.createTexture(), f = gl.createFramebuffer(), o = new Uint8Array(w * b.height * 4)
    gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, b)
    gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.readPixels(0, 0, w, b.height, gl.RGBA, gl.UNSIGNED_BYTE, o)
    gl.getExtension('WEBGL_lose_context')?.loseContext()
    const a = new T.DataArrayTexture(o, w, h, n); a.format = T.RGBAFormat; a.generateMipmaps = true; a.minFilter = T.LinearMipmapLinearFilter; a.magFilter = T.LinearFilter; a.anisotropy = this.aniso; a.needsUpdate = true; return a
  }
  async base() {
    const mezza = (a: Uint16Array, w: number, h: number, k: number) => { const o = new Uint16Array(a.length); if (k === 0) for (let i = 0; i < a.length; i++) o[i] = LUT[a[i]]; else for (let i = 0; i < a.length; i++) o[i] = T.DataUtils.toHalfFloat(a[i] * .1 / 32); const t = new T.DataTexture(o, w, h, T.RedFormat, T.HalfFloatType); t.minFilter = t.magFilter = T.LinearFilter; t.needsUpdate = true; return t }
    // sui dispositivi capaci le foto grandi si caricano subito, prima di aprire: cosi' niente diventa nitido sotto gli occhi
    const g = this.q.fini, im1 = (n: string) => immagine(n + '.webp', n === 'orto' && this.q === PRESET.bassa); if (g) this.fini = 2
    const [te, or, ac, sa, sb, lu, ve, lc, ll, ru, fi, fm, fn, nu, ot, ma, no, fa, fh, mo] = await Promise.all([pacco('terreno.fz'), pacco('orizzonte.fz'), pacco('acqua.fz'), ...['suolo_a', 'suolo_b', 'luce', 'vetrine', 'lontano', 'lontano_luci', 'rumore', 'finestre', 'finestre_m', 'finestre_n', 'nuvole', 'orto'].map(im1),
      ...g ? FINI.map(f => this.grande(f)) : [im1('materiali').then(b => this.strato(b, 512, true)), im1('normali').then(b => this.strato(b, 512, true)), this.pila('facciate', 512, 768), this.pila('facciate_n', 256, 384), this.pila('monumenti', 512, 512)]] as any) as any
    this.alt = te.a.h; this.med = or.a.med; this.lon = or.a.lon
    U.tAlt.value = mezza(this.alt, LW, LH, 0); U.tMed.value = mezza(this.med, 1024, 1024, 1); U.tLon.value = mezza(this.lon, 512, 512, 1)
    U.tSuoA.value = this.tex(sa, { aniso: 4 }); U.tSuoB.value = this.tex(sb, { near: true }); U.tOrto.value = this.tex(ot, { aniso: 4 }); U.tLuce.value = this.tex(lu, { mip: false }); U.tVetr.value = this.tex(ve, { mip: false })
    U.tLonC.value = this.tex(lc, { aniso: 8 }); U.tLonL.value = this.tex(ll); U.tRum.value = this.tex(ru, { rep: true, aniso: 8 })
    U.tMat.value = ma; U.tNor.value = no; U.tFin.value = this.stratoAlfa(fi, 384); U.tFinM.value = this.strato(fm, 384, false); U.tFinN.value = this.strato(fn, 384, false); U.tFac.value = fa; U.tMon.value = mo; U.tFacN.value = fh
    const nv = this.tex(nu, { mip: false }); nv.wrapS = T.RepeatWrapping; U.tNuv.value = nv
    const im = await pacco('impalcati.fz'); im.m.r.forEach((r: number[], i: number) => this.impalcati.push({ x0: r[0], n1: r[1], w: r[2], h: r[3], z: Float32Array.from(im.a['z' + i], (v: any) => v / 50) }))
    this.faiTerreno(); this.faiAcqua(ac)
  }
  private async grande([file, w, h, , rep]: typeof FINI[number]) {
    const L = (await Promise.all(file.map(f => livelli(f + '.webp', h, w)))).flat(), n = L.length, d = new Uint8Array(w * h * 4 * n), t = new T.DataArrayTexture(d, w, h, n); L.forEach((x, i) => d.set(x, i * w * h * 4)); t.format = T.RGBAFormat; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter
    t.anisotropy = this.aniso; t.wrapS = t.wrapT = rep ? T.RepeatWrapping : T.ClampToEdgeWrapping; t.needsUpdate = true; return t
  }
  /** foto grandi per chi alza la qualita' dal menu dopo essere partito con quelle piccole */
  private fini = 0; private coda: (() => void)[] = []
  async materialiFini() {
    if (this.fini) return; this.fini = 1
    while (this.pronti < this.totale) await new Promise(r => setTimeout(r, 250))                                                 // prima la citta' intera, poi le foto piu' nitide
    try {
      for (const f of FINI) { const t = await this.grande(f); await new Promise<void>(ok => { this.coda.push(() => { this.R.initTexture(t); const v = U[f[3]].value; U[f[3]].value = t; v?.dispose(); ok() }) }) }
      this.fini = 2
    } catch (e) { console.warn(e); this.fini = 0 }
  }
  /** prepara in anticipo le versioni dei materiali che serviranno piu' avanti (riflesso, monumenti, lontano): cosi' non ci sono scatti quando compaiono */
  scalda(cam: T.Camera) {
    const s = new T.Scene(), g = this.cielo.geometry; for (const c of this.citta) for (const m of Object.values(c)) for (const x of [m, m.userData.rif]) s.add(new T.Mesh(g, x)); s.add(new T.Mesh(g, this.terrMat.userData.rif))
    return this.R.compileAsync(s, cam).catch(() => {})
  }
  unPasso() { this.coda.shift()?.() }
  // ------------------------------------------------ quote per il gioco
  private bil(a: Uint16Array, w: number, h: number, c: number, r: number, k: number) {
    c = Math.min(Math.max(c, 0), w - 1.001); r = Math.min(Math.max(r, 0), h - 1.001); const i = r | 0, j = c | 0, fr = r - i, fc = c - j, p = i * w + j
    return ((a[p] * (1 - fc) + a[p + 1] * fc) * (1 - fr) + (a[p + w] * (1 - fc) + a[p + w + 1] * fc) * fr) * k
  }
  suolo(x: number, z: number) {
    const n = -z, d = Math.min(x - X0, X0 + LW - x, n - (N1 - LH), N1 - n); let m = 0
    if (d < 48) { const r = Math.max(Math.abs(x), Math.abs(n)); m = this.bil(this.med, 1024, 1024, (x + 8192) / 16 - .5, (8192 - n) / 16 - .5, .1); if (r > 7400) { const t = Math.min((r - 7400) / 700, 1); m = m * (1 - t) + this.bil(this.lon, 512, 512, (x + 24576) / 96 - .5, (24576 - n) / 96 - .5, .1) * t } if (d <= 0) return m }
    const v = this.bil(this.alt, LW, LH, x - X0 - .5, N1 - n - .5, .05); return d < 48 ? m + (v - m) * d / 48 : v
  }
  /** quota calpestabile: ponti e passaggi prima del terreno */
  quota(x: number, z: number) {
    for (const p of this.impalcati) { const c = x - p.x0, r = p.n1 + z; if (c >= 0 && r >= 0 && c < p.w - 1 && r < p.h - 1) { const v = this.ponte(p, c, r); if (v > 0) return v } }
    return this.suolo(x, z)
  }
  private ponte(p: any, c: number, r: number) {
    const i = r | 0, j = c | 0, q = i * p.w + j, a = p.z[q], b = p.z[q + 1], d = p.z[q + p.w], e = p.z[q + p.w + 1], m = Math.max(a, b, d, e); if (m <= 0) return 0
    const f = (v: number) => v > 0 ? v : m, fr = r - i, fc = c - j; if ((fr < .5 ? (fc < .5 ? a : b) : (fc < .5 ? d : e)) <= 0) return 0
    return (f(a) * (1 - fc) + f(b) * fc) * (1 - fr) + (f(d) * (1 - fc) + f(e) * fc) * fr
  }
  // ------------------------------------------------ terreno a riquadri con dettaglio progressivo
  private aN!: T.InstancedBufferAttribute
  private faiTerreno() {
    const g = new T.InstancedBufferGeometry(), K = 16, p: number[] = [], ix: number[] = []
    for (let r = 0; r <= K; r++) for (let c = 0; c <= K; c++) p.push(c / K, r / K, 0)
    for (let r = 0; r < K; r++) for (let c = 0; c < K; c++) { const a = r * (K + 1) + c; ix.push(a, a + K + 1, a + 1, a + 1, a + K + 1, a + K + 2) }
    g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setIndex(ix); this.aN = new T.InstancedBufferAttribute(new Float32Array(4 * 1400), 4); this.aN.setUsage(T.DynamicDrawUsage); g.setAttribute('aN', this.aN)
    this.terreno = new T.Mesh(g, this.terrMat); this.terreno.frustumCulled = false; this.terreno.renderOrder = 10; this.scena.add(this.terreno)
  }
  private fr = new T.Frustum(); private bb = new T.Box3(); private pm = new T.Matrix4()
  aggiornaTerreno(cam: T.PerspectiveCamera, k = 1) {
    this.pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); this.fr.setFromProjectionMatrix(this.pm, cam.coordinateSystem, (cam as any).reversedDepth)
    const cx = cam.position.x, cz = cam.position.z, ch = Math.max(0, cam.position.y - this.suolo(cx, cz)) * .8, a = this.aN.array as Float32Array; let n = 0; const base = 54 * k
    this.terrMat.uniforms.uRif.value.set(cx, cz, ch, 0)
    const vai = (x: number, z: number, s: number, l: number) => {
      const dx = Math.max(x - cx, cx - x - s, 0), dz = Math.max(z - cz, cz - z - s, 0), d = Math.sqrt(dx * dx + dz * dz + ch * ch), r = base * 2 ** l
      this.bb.min.set(x, 10, z); this.bb.max.set(x + s, s > 3000 ? 1300 : 420, z + s); if (Math.abs(x) > 7000 || Math.abs(z) > 7000) this.bb.max.y = 1300
      if (!this.fr.intersectsBox(this.bb)) return
      if (l > 0 && d < base * 2 ** (l - 1)) { const h = s / 2; vai(x, z, h, l - 1); vai(x + h, z, h, l - 1); vai(x, z + h, h, l - 1); vai(x + h, z + h, h, l - 1) }
      else if (n < 1400) { a[n * 4] = x; a[n * 4 + 1] = z; a[n * 4 + 2] = s; a[n * 4 + 3] = r; n++ }
    }
    for (let i = -3; i < 3; i++) for (let j = -3; j < 3; j++) vai(i * 8192, j * 8192, 8192, 9)
    ;(this.terreno.geometry as T.InstancedBufferGeometry).instanceCount = n; this.aN.clearUpdateRanges(); this.aN.addUpdateRange(0, n * 4); this.aN.needsUpdate = true; return n
  }
  private faiAcqua(p: Pacco) {
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p.a.p, 3)); g.setIndex(new T.BufferAttribute(p.a.i, 1)); g.computeBoundingSphere()
    this.acqua = new T.Mesh(g, materiale(SA.VS, SA.FS, { side: T.DoubleSide, u: { tRif: { value: null }, uRifOn: { value: 0 }, uRiM: { value: new T.Matrix4() } } })); this.acqua.frustumCulled = false; this.acqua.renderOrder = 20; this.scena.add(this.acqua)
  }
  // ------------------------------------------------ tasselli di citta'
  mesh(p: Pacco) {
    const g = new T.BufferGeometry(), a = p.a, k = p.m.k; const ib = (x: any, n: number) => new T.InterleavedBuffer(x, n)
    g.setAttribute('position', new T.InterleavedBufferAttribute(ib(a.p, 4), 3, 0)); g.setAttribute('normal', new T.InterleavedBufferAttribute(ib(a.n, 4), 3, 0, true)); g.setAttribute('uv', new T.BufferAttribute(a.u, 2))
    for (const [n, x] of [['aA', a.a], ['aB', a.b], ['aC', a.c]] as const) { const b = new T.BufferAttribute(x, 4); b.gpuType = T.IntType; g.setAttribute(n, b) }
    g.setIndex(new T.BufferAttribute(a.i, 1)); let y0 = 1e9, y1 = -1e9, r = 0; const v = a.p as Int16Array
    for (let i = 0; i < v.length; i += 4) { const y = v[i + 1]; if (y < y0) y0 = y; if (y > y1) y1 = y; const q = v[i] * v[i] + v[i + 2] * v[i + 2]; if (q > r) r = q }
    g.boundingSphere = new T.Sphere(new T.Vector3(0, (y0 + y1) / 2, 0), Math.sqrt(r + ((y1 - y0) / 2) ** 2))
    const m = new T.Mesh(g, this.citta[0].lontano); m.scale.setScalar(k); m.position.set(p.m.c[0], 0, -p.m.c[1]); m.updateMatrixWorld(); m.matrixAutoUpdate = false; m.userData = { base: p.m.b, tot: a.i.length }; m.renderOrder = 1; return m
  }
  /** carica tutti i tasselli, dal piu' vicino al piu' lontano; niente viene mai tolto, cosi' nulla sparisce dal panorama */
  async tasselli(indice: { v: any[]; l: any[]; m?: string[] }, x: number, z: number, primi: (f: number) => void, visti: Record<string, number> | null = null, strada = 330) {
    const L = [...indice.v.map(t => ['v', ...t]), ...indice.l.map(t => ['l', ...t])].map((t: any) => ({ n: `${t[0]}_${t[1]}_${t[2]}.fz`, t: t[0], cx: t[3], cz: -t[4], b: t[7] }))
    for (const w of (indice as any).w || []) L.push({ n: `w_${w[0]}_${w[1]}.fz`, t: 'w', cx: w[2], cz: -w[3], b: w[4] })
    for (const m of indice.m || []) L.push({ n: `m_${m[0]}.fz`, t: 'm', cx: (m as any)[1], cz: -(m as any)[2], b: 0 })
    const d = (t: any) => Math.hypot(t.cx - x, t.cz - z) * (t.t === 'l' ? 1.15 : 1) - (t.t === 'l' ? 400 : 128), v = (t: any) => visti![t.n] ?? 1e5 + d(t); this.totale = L.length
    // visti: a quanti metri di strada ogni tassello entra nell'inquadratura. Si apre quando ci sono tutti quelli dei primi metri; senza l'elenco si aspetta la citta' intera
    L.sort(visti ? (a, b) => v(a) - v(b) : (a, b) => d(a) - d(b)); const primo = visti ? L.filter(t => v(t) <= strada || d(t) < 120).sort((a, b) => v(a) - v(b)) : [...L]; if (visti) { const P = new Set(primo); L.splice(0, L.length, ...primo, ...L.filter(t => !P.has(t))) }
    let mancano = primo.length; const primoS = new Set<any>(primo); this.coda_ = L; let sciolto: () => void; const pronto = new Promise<void>(ok => sciolto = ok)
    const lavora = async () => { while (L.length) { const t = L.shift()!; this.invio.add(t); try { const m = this.mesh(await pacco(t.n)); m.userData.t = t.t; m.userData.tipo = t.t === 'm' || t.t === 'w' ? 1 : 0; m.material = this.citta[m.userData.tipo].lontano; this.tele.set(t.n, m); if (this.aperta && this.inquadrato(m)) { this.affiorati.push(t.n); this.nasci(m) } this.scena.add(m) } catch (e) { console.warn(e) } this.invio.delete(t); this.pronti++; if (primoS.has(t)) { mancano--; primi(1 - mancano / primo.length); if (!mancano) sciolto() } } }
    for (let k = 0; k < 10; k++) lavora()
    return pronto
  }
  // tasselli ancora da ricevere: servono a non mostrare mai una zona incompleta
  aperta = false; private coda_: { cx: number; cz: number; t: string }[] = []; private invio = new Set<{ cx: number; cz: number; t: string }>(); private nati = new Map<T.Mesh, number>()
  pronto(x: number, z: number, r: number) { const v = (t: { cx: number; cz: number; t: string }) => Math.hypot(t.cx - x, t.cz - z) - (t.t === 'l' ? 512 : 128) < r; for (const t of this.invio) if (v(t)) return false; return !this.coda_.some(v) }
  // chi arriva a citta' gia' aperta e proprio davanti agli occhi (rete lentissima) affiora in un secondo e mezzo, invece di comparire di colpo
  affiorati: string[] = []; private inquadrato(m: T.Mesh) { m.updateMatrixWorld(); return this.fr.intersectsObject(m) }
  async tutto(dillo: (f: number) => void) { while (this.pronti < this.totale) { dillo(this.pronti / this.totale); await new Promise(ok => setTimeout(ok, 60)) } }
  private nasci(m: T.Mesh) { const M = materiale(SC.VS, SC.FS, { side: T.DoubleSide, defines: { TIPO: m.userData.tipo, LONTANO: 1, NASCE: 1 }, u: { uNasce: { value: 0 } } }); M.userData.rif = this.citta[m.userData.tipo].lontano.userData.rif; m.material = M; this.nati.set(m, 0) }
  cresci(dt: number) { for (const [m, t] of this.nati) { const v = t + dt / 1.5; if (v >= 1) { (m.material as T.Material).dispose(); m.material = this.citta[m.userData.tipo].lontano; this.nati.delete(m) } else { (m.material as T.RawShaderMaterial).uniforms.uNasce.value = v; this.nati.set(m, v) } } }
  /** pm: metri coperti da un punto dello schermo a un metro di distanza. Serve a scegliere chi si disegna con tutti i particolari */
  aggiornaTasselli(cam: T.Vector3, pm = .0011) {
    const vic = this.q.dett ? 'vicino' : 'leggero', soglia = .165 / pm
    for (const m of this.tele.values()) { if (this.nati.has(m)) continue; const s = m.geometry.boundingSphere!, k = m.scale.x, d = Math.hypot(m.position.x - cam.x, m.position.z - cam.z, Math.max(0, cam.y - (s.center.y * k + s.radius * k * .3))) - s.radius * k, M = this.citta[m.userData.tipo][d < soglia ? vic : 'lontano']; if (m.material !== M) m.material = M }
    const g = this.q.gronde
    for (const m of this.tele.values()) if (m.userData.t !== 'l') { const d = Math.hypot(m.position.x - cam.x, m.position.z - cam.z, cam.y - 60) - (m.userData.t === 'm' ? 200 : m.userData.t === 'w' ? 180 : 150); m.geometry.setDrawRange(0, d < g ? m.userData.tot : m.userData.base) }
  }
}
