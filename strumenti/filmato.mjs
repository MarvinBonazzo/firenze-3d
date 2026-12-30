// filma l'avvio come lo vede un visitatore: node strumenti/filmato.mjs cartella Mbit secondi ogni_ms [WxH] [qualita]   (SITO=indirizzo)
// memoria del browser vuota e connessione limitata; scrive un fotogramma ogni tot e lo stato del caricamento
import { chromium } from 'playwright'
const [dir, mb, sec, ogni, dim = '1280x720', q = ''] = process.argv.slice(2), [w, h] = dim.split('x').map(Number)
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: w, height: h }, locale: 'it-IT' })).newPage()
const c = await p.context().newCDPSession(p); await c.send('Network.enable'); await c.send('Network.setCacheDisabled', { cacheDisabled: true }); await c.send('Network.emulateNetworkConditions', { offline: false, latency: 30, downloadThroughput: mb * 125000, uploadThroughput: 1e6 })
const t0 = Date.now(), s = () => ((Date.now() - t0) / 1000).toFixed(1); p.on('pageerror', e => console.log('ERRORE', e.message))
await p.goto((process.env.SITO || 'http://localhost:5178/') + (q ? '?q=' + q : '')); await p.waitForFunction(() => document.getElementById('attesa').classList.contains('via'), null, { timeout: 100000 }); console.log('aperto dopo', s(), 's')
const t1 = Date.now(); for (let i = 0; Date.now() - t1 < sec * 1000; i++) { const f = `${dir}/${String(i).padStart(2, '0')}.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 80 }); const m = await p.evaluate(() => { const F = window.__fz, M = F.mondo; return `${M.pronti}/${M.totale} nati ${M.nati.size} grado ${F.grado()} scala ${F.scala} x ${F.cam.position.x.toFixed(0)} z ${F.cam.position.z.toFixed(0)}` }); console.log(i, ((Date.now() - t1) / 1000).toFixed(1), m); await p.waitForTimeout(Math.max(0, (i + 1) * ogni - (Date.now() - t1))) }
await b.close()
