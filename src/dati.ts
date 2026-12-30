// Coda di caricamento: pochi Web Worker, priorita' decisa da chi chiama, conteggio dei byte per la barra.
import Lavoratore from './pacco.worker?worker'
export type Pacco = { m: any; a: Record<string, any> }
export const BASE = new URL('./d/', document.baseURI).href
const attesa = new Map<number, [(p: Pacco) => void, (e: Error) => void]>()
// le foto pesanti hanno una copia AVIF, grande la meta': si usa quella dove il browser la sa leggere
const LEGGERE = new Set(['monumenti_a', 'monumenti_b', 'facciate_a', 'facciate_b', 'facciate_c', 'facciate_n_g', 'luce', 'orto', 'suolo_a', 'lontano'])
const avif = createImageBitmap(new Blob([Uint8Array.from(atob('AAAAIGZ0eXBhdmlmAAAAAGF2aWZtaWYxbWlhZk1BMUIAAADrbWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAcGljdAAAAAAAAAAAAAAAAAAAAAAOcGl0bQAAAAAAAQAAAB5pbG9jAAAAAEQAAAEAAQAAAAEAAAETAAAAJgAAAChpaW5mAAAAAAABAAAAGmluZmUCAAAAAAEAAGF2MDFDb2xvcgAAAABqaXBycAAAAEtpcGNvAAAAFGlzcGUAAAAAAAAAAgAAAAIAAAAQcGl4aQAAAAADCAgIAAAADGF2MUOBAAwAAAAAE2NvbHJuY2x4AAEADQAGgAAAABdpcG1hAAAAAAAAAAEAAQQBAoMEAAAALm1kYXQSAAoIGAA2iAhoNCAyGBlHh4Yhh5555oAAAJBAyRxKPg3s1J4ZcA=='), c => c.charCodeAt(0))], { type: 'image/avif' })).then(b => { b.close(); return true }, () => false)
const vero = async (n: string) => LEGGERE.has(n.slice(0, -5)) && await avif ? n.slice(0, -5) + '.avif' : n
/** chiamata a ogni file arrivato: muove la percentuale della schermata d'apertura */
export const arrivo = { conta: 0, dillo: () => {} }; const uno = <P>(p: P) => { arrivo.conta++; arrivo.dillo(); return p }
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
/** finito il caricamento i Worker si chiudono e restituiscono la loro memoria; se servono ancora si riaprono da soli */
export function congeda() { if (W && !attesa.size) { W.forEach(w => w.terminate()); W = null } }
export function pacco(nome: string): Promise<Pacco> {
  const w = squadra(); return new Promise((ok, no) => { attesa.set(++id, [ok, no]); w[giro++ % w.length].postMessage([id, BASE + nome]) }).then(uno as any) as Promise<Pacco>
}
/** foglio di riquadri -> un blocco di pixel per livello, decodificato nel Worker; maschera: nome dell'immagine che diventa il quarto canale */
export async function livelli(nome: string, h: number, l = 0, maschera = ''): Promise<Uint8Array[]> {
  const w = squadra(); nome = await vero(nome); return new Promise<Uint8Array[]>((ok, no) => { attesa.set(++id, [p => ok(p.a.l), no]); w[giro++ % w.length].postMessage([id, BASE + nome, h, l, maschera && BASE + maschera]) }).then(uno)
}
export async function immagine(nome: string, meta = false): Promise<ImageBitmap> {
  const r = await fetch(BASE + await vero(nome)); if (!r.ok) throw new Error(r.status + ' ' + nome)
  const b = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); uno(0); if (!meta) return b
  const p = await createImageBitmap(b, { resizeWidth: b.width >> 1, resizeHeight: b.height >> 1, resizeQuality: 'medium' }); b.close(); return p
}
