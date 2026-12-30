// fotografa un elenco di punti [x, z, yaw, ...]: node strumenti/viste.mjs elenco.json cartella [da] [quanti] [notte]
import { chromium } from 'playwright'; import fs from 'node:fs'
const [f, dir, da = 0, n = 24, notte] = process.argv.slice(2), L = JSON.parse(fs.readFileSync(f)).slice(+da, +da + +n); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true })
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: 640, height: 400 } })).newPage(); p.on('pageerror', e => console.log('ERR', e.message))
await p.goto(process.env.SITO || 'http://localhost:5178/'); await p.waitForFunction(() => window.__fz?.ui && document.getElementById('attesa').classList.contains('via'), null, { timeout: 90000 })
await p.evaluate(n => { __fz.gioco.guida(); document.getElementById('ui').style.opacity = 0; __fz.atm.vai(n, true) }, !!notte)
for (const [i, [x, z, y, pi = 6, fo = 66]] of L.entries()) { await p.evaluate(([x, z, y]) => __fz.guarda(x, z, 1.7, y, 6, 66), [x, z, y]); await p.waitForTimeout(650); await p.screenshot({ path: `${dir}/${String(i).padStart(3, '0')}.jpg`, type: 'jpeg', quality: 80 }) }
await b.close()
