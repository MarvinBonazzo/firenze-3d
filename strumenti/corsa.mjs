// foto in prima persona lungo la corsa guidata: node strumenti/corsa.mjs cartella da a passo [gradi verso destra] [notte]
import { chromium } from 'playwright'; import fs from 'node:fs'
const [dir, da, a, passo, lato = '0', notte] = process.argv.slice(2); fs.mkdirSync(dir, { recursive: true })
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: 1280, height: 720 }, locale: 'it-IT' })).newPage()
await p.goto((process.env.SITO || 'http://localhost:5178/') + (process.env.CODA || '?q=alta')); await p.waitForFunction(() => window.__fz?.pronto && (__fz.mondo.fini == 2 || !__fz.mondo.q.fini), null, { timeout: 45000 })
if (notte) await p.evaluate(() => __fz.atm.vai(true, true))
for (let s = +da; s <= +a; s += +passo) for (const l of lato.split(',')) {
  await p.evaluate(([s, l]) => { const q = __fz.gioco.sul(s); if (!__fz.f0) { __fz.f0 = 1; __fz.gioco.cambia('piedi', false) } __fz.guarda(q[0], q[1], 1.68, q[2] * 180 / Math.PI + l, 3, 68); const e = document.getElementById('segno') || Object.assign(document.body.appendChild(document.createElement('div')), { id: 'segno', style: 'position:fixed;left:8px;top:8px;font:700 22px sans-serif;color:#fff;background:#000a;padding:4px 8px;z-index:99' }); e.textContent = `${s} ${l} (${q[0].toFixed(0)}, ${q[1].toFixed(0)})` }, [s, +l]); await p.waitForTimeout(650)
  await p.screenshot({ path: `${dir}/${String(s).padStart(5, '0')}_${l}.jpg`, type: 'jpeg', quality: 80 }) }
await b.close()
