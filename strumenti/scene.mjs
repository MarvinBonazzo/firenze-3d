// sequenza di azioni e foto: node strumenti/scene.mjs WxH[t] "js ;; attesa ;; file" ... (t = telefono)   SITO=... per provare la versione pubblicata
import { chromium } from 'playwright'
const [dim, ...passi] = process.argv.slice(2), tel = dim.endsWith('t'), [w, h] = dim.replace('t', '').split('x').map(Number)
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] })
const c = await b.newContext({ viewport: { width: w, height: h }, locale: process.env.LINGUA || 'it-IT', deviceScaleFactor: tel ? 2 : 1, hasTouch: tel, isMobile: tel }), p = await c.newPage(), err = []
p.on('console', m => { if (['error', 'warning'].includes(m.type())) err.push(m.text().slice(0, 900)) }); p.on('pageerror', e => err.push('PAGEERROR ' + e.message + '\n' + (e.stack || '').slice(0, 400)))
await p.goto((process.env.SITO || 'http://localhost:5178/') + (process.env.CODA || '')); await p.waitForFunction(() => window.__fz?.ui && document.getElementById('attesa').classList.contains('via'), null, { timeout: 150000 })
for (const q of passi) { const [js, att, file] = q.split(';;').map(s => s.trim())
  if (js.startsWith('key:')) { const [k, ms] = js.slice(4).split('*'); if (ms) { await p.keyboard.down(k); await p.waitForTimeout(+ms); await p.keyboard.up(k) } else await p.keyboard.press(k) } else if (js.startsWith('tap:')) await p.locator(js.slice(4)).first()[tel ? 'tap' : 'click'](); else if (js) { const r = await p.evaluate(js).catch(e => 'ERR ' + e.message.slice(0, 300)); if (r !== undefined && r !== null && typeof r !== 'function') console.log(JSON.stringify(r)) }
  await p.waitForTimeout(+att || 0); if (file) await p.screenshot({ path: file, quality: 86, type: 'jpeg' }) }
if (err.length) console.log('ERRORI ' + [...new Set(err.map(e => (e.match(/ERROR: .*/g) || [e.slice(0, 400)]).slice(0, 2).join(' | ')))].slice(0, 6).join('\n')); await b.close()
