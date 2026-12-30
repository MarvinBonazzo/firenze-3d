// quanto costa ogni effetto: node strumenti/costi.mjs WxH [qualita] [n]   (ms per fotogramma, scheda grafica compresa; n = notte)
import { chromium } from 'playwright'
const [dim = '1920x1080', q = 'media', no] = process.argv.slice(2), [w, h] = dim.split('x').map(Number)
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const p = await (await b.newContext({ viewport: { width: w, height: h }, locale: 'it-IT' })).newPage(); const t0 = Date.now()
await p.goto((process.env.SITO || 'http://localhost:5179/') + '?q=' + q); await p.waitForFunction(() => window.__fz?.pronto && (__fz.mondo.fini === 2 || !__fz.mondo.q.fini), null, { timeout: 25000 }); console.log('tutto caricato in', ((Date.now() - t0) / 1000).toFixed(1), 's')
const R = await p.evaluate(async no => {
  const F = __fz, gl = F.resa.R.getContext(), px = new Uint8Array(4), P = { ...F.mondo.q }; F.mondo.q = P; if (no) F.atm.vai(true, true)
  const blocco = n => { const a = performance.now(); for (let i = 0; i < n; i++) F.quadro(0, a); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now() - a }, ms = () => { blocco(4); const v = []; for (let i = 0; i < 4; i++) v.push((blocco(10) - blocco(2)) / 8); v.sort((a, b) => a - b); return +((v[1] + v[0]) / 2).toFixed(1) }
  const V = { vicolo: [-53, 140, 1.7, 185, 6, 66], signoria: [-52, 392, 1.7, 118, 5, 60], 'ponte v.': [-62, 612, 3, 268, 1, 58], alberi: [-684, 762, 1.7, 60, 8, 60], piazzale: [692, 1082, 1.75, -39.5, -3.6, 42] }, o = {}
  const prove = { tutto: {}, 'senza SSAO': { occl: 0 }, 'senza rilievo': { dett: 0 }, 'senza ombra fine': { ombre: 0 }, 'senza riflesso': { rifl: 0 }, 'senza bagliore': { bloom: 0 }, 'msaa 2': { msaa: 2 }, 'meno alberi': { alberi: 45 }, 'senza cpu': 1, 'solo base': { occl: 0, dett: 0, ombre: 0, rifl: 0, bloom: 0, msaa: 2, alberi: 45 } }
  for (const [k, v] of Object.entries(V)) { F.guarda(...v); for (let i = 0; i < 25; i++) { await new Promise(r => setTimeout(r, 30)) } o[k] = {}; for (const [n, c] of Object.entries(prove)) { const s = { ...P }; if (c === 1) { let a = performance.now(); for (let i = 0; i < 20; i++) { F.vita.aggiorna(0, 1, F.cam.position); F.ogg.aggiorna(F.cam.position, a) } o[k]['(sola cpu)'] = +((performance.now() - a) / 20).toFixed(2); continue } Object.assign(P, c); o[k][n] = ms(); Object.assign(P, s) } }
  return o }, no === 'n')
const K = Object.keys(R), N = Object.keys(R[K[0]]); console.log(''.padEnd(18) + K.map(k => k.padStart(10)).join('')); for (const n of N) console.log(n.padEnd(18) + K.map(k => String(R[k][n]).padStart(10)).join('')); await b.close()
