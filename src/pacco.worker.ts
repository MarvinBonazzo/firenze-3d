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
async function strisce(id: number, url: string, h: number) {
  try {
    const r = await fetch(url); if (!r.ok) throw new Error(r.status + ' ' + url)
    const b = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), w = b.width, n = b.height / h, l: Uint8Array[] = []
    // si passa da WebGL e non dal canvas 2D, che rovinerebbe i colori sotto le zone trasparenti; un livello alla volta, cosi' non ci sono limiti di misura
    const gl = new OffscreenCanvas(1, 1).getContext('webgl2'); if (!gl) throw new Error('niente webgl nel worker')
    const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.bindFramebuffer(gl.FRAMEBUFFER, f)
    for (let i = 0; i < n; i++) {
      const k = await createImageBitmap(b, 0, i * h, w, h, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), o = new Uint8Array(w * h * 4); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, k)
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, o); k.close(); l.push(o)
    }
    gl.getExtension('WEBGL_lose_context')?.loseContext()
    b.close(); (self as any).postMessage([id, { m: null, a: { l } }], l.map(x => x.buffer))
  } catch (x) { (self as any).postMessage([id, null, String(x)]) }
}
self.onmessage = async (e: MessageEvent) => {
  const [id, url, h] = e.data
  if (h) return strisce(id, url, h)
  try { const r = await leggi(url); (self as any).postMessage([id, r], Object.values(r.a).map((x: any) => x.buffer)) }
  catch (x) { (self as any).postMessage([id, null, String(x)]) }
}
