// fotografa tutti i luoghi del menu, come li vede chi ci si teletrasporta: node strumenti/luoghi.mjs cartella [notte] [WxH]
import { chromium } from 'playwright'
import fs from 'fs'
const [dir, notte = '', wh = '1000x640'] = process.argv.slice(2), [w, h] = wh.split('x').map(Number); fs.mkdirSync(dir, { recursive: true })
const b = await chromium.launch({ headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: w, height: h } }), err = []
p.on('pageerror', e => err.push(String(e))); p.on('console', m => m.type() === 'error' && err.push(m.text()))
await p.goto(process.env.SITO || 'http://localhost:5178/', { timeout: 150000 }); await p.waitForFunction(() => window.__fz?.pronto, null, { timeout: 150000 })
const L = await p.evaluate(() => [...document.querySelectorAll('.posti [data-k^="v:"]')].map(e => e.dataset.k)); await p.evaluate(n => { window.__fz.gioco.guida(); window.__fz.atm.vai(n, true) }, notte === 'notte')
await p.addStyleTag({ content: '#ui{opacity:0!important}' })
for (const k of L) { await p.evaluate(k => document.querySelector(`.posti [data-k="${k}"]`).click(), k); await p.waitForTimeout(1900); await p.screenshot({ path: `${dir}/${k.slice(2)}.jpg`, type: 'jpeg', quality: 82 }) }
console.log(L.map(k => k.slice(2)).join(' '), '| errori', err.length, err.slice(0, 3)); await b.close()
