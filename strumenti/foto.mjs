// Screenshot e fps misurati in un browser vero. uso: node strumenti/foto.mjs [cartella] [nome,nome..] [giorno|notte|due] [WxH] [query]
import { chromium } from 'playwright'
import { mkdirSync } from 'fs'
const [cart = 'foto', nomi = '', atm = 'due', dim = '1600x900', q = ''] = process.argv.slice(2); mkdirSync(cart, { recursive: true })
export const PUNTI = {      // x, z, altezza occhi, direzione (0 nord, 90 est), inclinazione, campo
  duomo: [-112, 22, 1.7, 100, 15, 78], abside: [122, 40, 1.7, -58, 24, 80], signoria: [-52, 392, 1.7, 118, 13, 76], lanzi: [-10, 402, 1.7, 205, 8, 70], uffizi: [-12, 470, 1.7, 197, 6, 66],
  pontevecchio: [-222, 574, 1.7, 22, 4, 74], arno: [-62, 612, 3, 268, 2, 58], poggi: [706, 900, 1.7, 145, 12, 72], piazzale: [692, 1082, 1.75, -44, -4, 58], tele: [692, 1082, 1.75, -40, -2.6, 24], david: [722, 1108, 1.7, 118, 10, 60],
  volo: [100, 900, 260, -10, -25, 60], calzaiuoli: [-54, 183, 1.7, 180, 4, 72], corso: [78, 183, 1.7, -88, 4, 72], scroce: [462, 455, 1.7, 118, 13, 70], smn: [-541, -40, 1.7, 0, 9, 70], pitti: [-497, 842, 1.7, 147, 6, 82], miniato: [737, 1481, 1.7, 118, 9, 80],
}
const [w, h] = dim.split('x').map(Number)
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const p = await b.newPage({ viewport: { width: w, height: h } }); const err = []
p.on('console', m => { if (['error', 'warning'].includes(m.type())) err.push(m.text().slice(0, 900)) }); p.on('pageerror', e => err.push('PAGEERROR ' + e.message + '\n' + (e.stack || '').slice(0, 500)))
await p.goto((process.env.SITO || 'http://localhost:5178/') + (q ? '?' + q : '')); const t0 = Date.now()
try { await p.waitForFunction(() => window.__fz?.pronto, null, { timeout: 45000 }) } catch { console.log('non pronto dopo 45 s') }
console.log('caricato in', Date.now() - t0, 'ms')
for (const n of (nomi ? nomi.split(',') : Object.keys(PUNTI))) for (const a of atm === 'due' ? ['giorno', 'notte'] : [atm]) {
  await p.evaluate(([v, notte]) => { const f = window.__fz; f.atm.vai(notte, true); f.guarda(...v); f.fps.length = 0 }, [PUNTI[n] || n.split('_').map(Number), a === 'notte'])
  await p.waitForTimeout(700); await p.screenshot({ path: `${cart}/${n}_${a}.jpg`, quality: 86, type: 'jpeg' })
  console.log(n, a, await p.evaluate(() => { const f = window.__fz, s = [...f.fps].slice(5).sort((x, y) => x - y); return `fps mediano ${(1 / s[s.length >> 1]).toFixed(0)} | triangoli ${(f.resa.R.info.render.triangles / 1e6).toFixed(2)}M chiamate ${f.resa.R.info.render.calls}` }))
}
if (err.length) console.log('ERRORI ' + [...new Set(err.map(e => (e.match(/ERROR: .*/g) || [e.slice(0, 300)]).slice(0, 2).join(' | ')))].slice(0, 5).join('\n')); await b.close()
