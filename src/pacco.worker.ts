// Decodifica dei file .fz fuori dal thread principale.
const TIPI: Record<string, any> = { u1: Uint8Array, i1: Int8Array, u2: Uint16Array, i2: Int16Array, u4: Uint32Array, i4: Int32Array, f4: Float32Array }
function decodifica(b: Uint8Array, tipo: string, forma: number[], f: string) {
  const C = TIPI[tipo], k = C.BYTES_PER_ELEMENT, n = b.byteLength / k
  let a: any
  if (f.includes('s') && k > 1) {
    const o = new Uint8Array(b.byteLength)
    for (let j = 0; j < k; j++) for (let i = 0, p = j * n; i < n; i++) o[i * k + j] = b[p + i]
    a = new C(o.buffer)
  } else a = new C(b.slice().buffer)
  if (f.includes('dd')) {
    const [h, w] = forma
    for (let r = 0, i = 0; r < h; r++) for (let c = 0; c < w; c++, i++) {
      const z = a[i], d = (z >>> 1) ^ -(z & 1)
      a[i] = d + (c ? a[i - 1] : 0) + (r ? a[i - w] : 0) - (c && r ? a[i - w - 1] : 0)
    }
  } else if (f.includes('d')) {
    const N = forma[0], q = forma[1] || 1, U = k === 1 ? Uint8Array : k === 2 ? Uint16Array : Uint32Array
    const s = new U(a.buffer), o = new C(n)
    for (let c = 0; c < q; c++) { let v = 0; for (let i = 0, p = c * N; i < N; i++) { const z = s[p + i]; v += (z >>> 1) ^ -(z & 1); o[i * q + c] = v } }
    a = o
  }
  return a
}
export async function leggi(url: string) {
  const r = await fetch(url)
  if (!r.ok) throw new Error(r.status + ' ' + url)
  const buf = await new Response(r.body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  const n = new DataView(buf).getUint32(0, true), t = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)))
  const a: Record<string, any> = {}
  for (const k in t.a) { const [tipo, forma, f, off, len] = t.a[k]; a[k] = decodifica(new Uint8Array(buf, 4 + n + off, len), tipo, forma, f) }
  // allinea a 4 byte gli attributi dei vertici
  const largo = (x: any, C: any) => { const n = x.length / 3, o = new C(n * 4); for (let i = 0, j = 0; i < n; i++) { o[j++] = x[i * 3]; o[j++] = x[i * 3 + 1]; o[j++] = x[i * 3 + 2]; j++ } return o }
  if (a.p && a.n && a.u) { a.p = largo(a.p, Int16Array); a.n = largo(a.n, Int8Array) }
  return { m: t.m, a }
}
/** foglio di riquadri w x h -> un blocco di pixel per riquadro. I colori non hanno trasparenza: l'eventuale maschera e' un'immagine a parte, che diventa il quarto canale.
 *  Cosi' basta il canvas 2D: niente contesti WebGL in piu' e nessun limite sulle dimensioni (molti telefoni si fermano a 4096 punti e annerivano i muri) */
async function strisce(id: number, url: string, h: number, lw = 0, maschera = '') {
  try {
    const apri = async (u: string) => { const r = await fetch(u); if (!r.ok) throw new Error(r.status + ' ' + u); return createImageBitmap(await r.blob(), { colorSpaceConversion: 'none' }) }
    const [b, k] = await Promise.all([apri(url), maschera ? apri(maschera) : null]), w = lw || b.width, R = b.height / h, n = R * b.width / w, l: Uint8Array[] = [], s = k ? k.width / b.width : 1
    const C = new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true }); if (!C) throw new Error('niente canvas nel worker')
    const leggi = (q: ImageBitmap, x: number, y: number, f: number) => { C.drawImage(q, x * f, y * f, w * f, h * f, 0, 0, w, h); return new Uint8Array(C.getImageData(0, 0, w, h).data.buffer) }
    for (let i = 0; i < n; i++) { const x = Math.floor(i / R) * w, y = (i % R) * h, o = leggi(b, x, y, 1); if (k) { const m = leggi(k, x, y, s); for (let j = 0; j < o.length; j += 4) o[j + 3] = m[j] } l.push(o) }
    const vuoto = (o: Uint8Array) => { let s = 0, n = 0; for (let j = 0; j < o.length; j += 4 * 7) { s += o[j] + o[j + 1] + o[j + 2]; n++ } return s / n < 9 }
    if (lw) while (l.length > 1 && vuoto(l[l.length - 1])) l.pop()          // le caselle vuote in fondo al foglio non contano
    b.close(); k?.close(); (self as any).postMessage([id, { m: null, a: { l } }], l.map(x => x.buffer))
  } catch (x) { (self as any).postMessage([id, null, String(x)]) }
}
self.onmessage = async (e: MessageEvent) => {
  const [id, url, h, w, m] = e.data
  if (h) return strisce(id, url, h, w, m)
  try { const r = await leggi(url); (self as any).postMessage([id, r], Object.values(r.a).map((x: any) => x.buffer)) }
  catch (x) { (self as any).postMessage([id, null, String(x)]) }
}
