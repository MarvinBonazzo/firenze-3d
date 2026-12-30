// misura gli fps veri: node strumenti/fps.mjs qualita WxH[t] [rallentaCPU]   (senza limite di 60, un punto alla volta; t = telefono)   SITO=...
import { chromium } from 'playwright'
const [q, dim, cpu] = process.argv.slice(2), tel = dim.endsWith('t'), [w, h] = dim.replace('t', '').split('x').map(Number)
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-frame-rate-limit', '--disable-gpu-vsync'] })
const c = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: tel ? 2 : 1, hasTouch: tel, isMobile: tel, locale: 'it-IT' }), p = await c.newPage()
if (cpu) await (await c.newCDPSession(p)).send('Emulation.setCPUThrottlingRate', { rate: +cpu })
let peso = 0, avvio = 0; p.on('response', async r => { const n = +(r.headers()['content-length'] || 0); peso += n }); const t0 = Date.now()
await p.goto((process.env.SITO || 'http://localhost:5179/') + '?q=' + q); await p.waitForFunction(() => document.getElementById('attesa').classList.contains('via') && window.__fz?.ui, null, { timeout: 90000 }); avvio = peso; const ta = Date.now() - t0
await p.waitForFunction(() => window.__fz.pronto, null, { timeout: 90000 }); const tt = Date.now() - t0
console.log(`${q} ${dim}${cpu ? ' CPU/' + cpu : ''} | avvio ${(ta / 1000).toFixed(1)} s con ${(avvio / 1e6).toFixed(1)} MB, tutto in ${(tt / 1000).toFixed(1)} s con ${(peso / 1e6).toFixed(1)} MB`)
const L = [['Duomo', -112, 22], ['Signoria', -52, 392], ['Ponte Vecchio', -222, 574], ['Piazza Poggi', 706, 900], ['Piazzale', 692, 1082]], Y = { Duomo: 100, Signoria: 118, 'Ponte Vecchio': 22, 'Piazza Poggi': 145, Piazzale: -39.5 }
for (const n of [false, true]) { await p.evaluate(n => { const F = __fz; F.gioco.ferma(); F.atm.vai(n, true) }, n)
  const r = []; for (const [k, x, z] of L) { r.push(await p.evaluate(async ([x, z, y, k]) => { const F = __fz, G = F.gioco; G.modo = k === 'Piazzale' ? 'piedi' : 'bici'; G.vista = k === 'Piazzale' ? 'prima' : 'terza'; G.vai(x, z, y * Math.PI / 180); await new Promise(r => setTimeout(r, 1100)); const t = []; let a = performance.now(); await new Promise(r => { const f = () => { const b = performance.now(); t.push(b - a); a = b; (t.length < 400 && t.reduce((x, y) => x + y, 0) < 1800) ? requestAnimationFrame(f) : r() }; requestAnimationFrame(f) }); t.sort((a, b) => a - b); const s = t.reduce((x, y) => x + y, 0); return `${k} ${(t.length * 1000 / s).toFixed(0)} (5% peggiore ${(1000 / t[Math.floor(t.length * .95)]).toFixed(0)})` }, [x, z, Y[k], k])) }
  console.log((n ? 'Notte      ' : 'Soleggiato ') + r.join(' | ') + '  scala ' + await p.evaluate(() => __fz.scala)) }
await b.close()
