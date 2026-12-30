// Coda di caricamento: pochi Web Worker, priorita' decisa da chi chiama, conteggio dei byte per la barra.
import Lavoratore from './pacco.worker?worker'
export type Pacco = { m: any; a: Record<string, any> }
export const BASE = new URL('./d/', document.baseURI).href
const attesa = new Map<number, [(p: Pacco) => void, (e: Error) => void]>()
let W: Worker[] | null = null, id = 0, giro = 0
function squadra() {
  if (W) return W
  const n = Math.min(4, Math.max(2, (navigator.hardwareConcurrency || 4) - 2))
  W = Array.from({ length: n }, () => {
    const w = new Lavoratore()
    w.onmessage = (e: MessageEvent) => { const [i, p, err] = e.data, q = attesa.get(i)!; attesa.delete(i); p ? q[0](p) : q[1](new Error(err)) }
    return w
  })
  return W
}
export function pacco(nome: string): Promise<Pacco> {
  const w = squadra(); return new Promise((ok, no) => { attesa.set(++id, [ok, no]); w[giro++ % w.length].postMessage([id, BASE + nome]) })
}
/** immagine a strisce verticali -> un blocco di pixel per livello, decodificata nel Worker (alfa intatto) */
export function livelli(nome: string, h: number): Promise<Uint8Array[]> {
  const w = squadra(); return new Promise((ok, no) => { attesa.set(++id, [p => ok(p.a.l), no]); w[giro++ % w.length].postMessage([id, BASE + nome, h]) })
}
export async function immagine(nome: string): Promise<ImageBitmap> {
  const r = await fetch(BASE + nome); if (!r.ok) throw new Error(r.status + ' ' + nome)
  return createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
}
