// esegue un'espressione nella pagina: node strumenti/prova.mjs "js" [foto.jpg] [WxH] [query]
import { chromium } from 'playwright'
const [js, foto, dim = '1280x720', q = ''] = process.argv.slice(2), [w, h] = dim.split('x').map(Number)
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const p = await b.newPage({ viewport: { width: w, height: h } }); const err = []
p.on('console', m => { if (['error', 'warning'].includes(m.type())) err.push(m.text().slice(0, 900)) }); p.on('pageerror', e => err.push('PAGEERROR ' + e.message + '\n' + (e.stack || '').slice(0, 600)))
await p.goto((process.env.SITO || 'http://localhost:5178/') + (q ? '?' + q : '')); try { await p.waitForFunction(() => window.__fz?.pronto, null, { timeout: 45000 }) } catch { console.log('non pronto') }
try { console.log(JSON.stringify(await p.evaluate(js), null, 1)) } catch (e) { console.log(String(e)) }
if (foto) { await p.waitForTimeout(500); await p.screenshot({ path: foto, quality: 86, type: 'jpeg' }) }
if (err.length) console.log('ERRORI ' + [...new Set(err.map(e => (e.match(/ERROR: .*/g) || [e.slice(0, 300)]).slice(0, 2).join(' | ')))].slice(0, 5).join('\n')); await b.close()
