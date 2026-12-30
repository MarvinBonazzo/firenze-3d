// cosa pesa in un'inquadratura: spegne un pezzo alla volta e misura il fotogramma. node strumenti/costi.mjs qualita   SITO=...
import { chromium } from 'playwright'
const b = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-frame-rate-limit', '--disable-gpu-vsync'] }), p = await b.newPage({ viewport: { width: 1920, height: 1080 } })
await p.goto((process.env.SITO || 'http://localhost:5179/') + '?q=' + (process.argv[2] || 'media')); await p.waitForFunction(() => window.__fz?.pronto, null, { timeout: 90000 })
await p.evaluate(() => { const F = __fz; F.gioco.ferma(); window.mis = async (ms = 650) => { const t = []; let a = performance.now(); await new Promise(r => { let s = 0; const f = () => { const b = performance.now(); t.push(b - a); s += b - a; a = b; s < ms ? requestAnimationFrame(f) : r() }; requestAnimationFrame(f) }); t.sort((a, b) => a - b); return t[t.length >> 1] } })
for (const [n, x, z, y] of [['Ponte Vecchio', -222, 574, 22], ['Duomo', -112, 22, 100]]) {
  console.log(n, await p.evaluate(async ([x, z, y]) => { const F = __fz, G = F.gioco, S = F.mondo.scena; G.modo = 'bici'; G.vista = 'terza'; G.vai(x, z, y * Math.PI / 180); await new Promise(r => setTimeout(r, 1200)); const o = []
    const info = F.resa.r?.info || F.resa.renderer?.info; if (info) o.push('chiamate ' + info.render.calls + ' tri ' + info.render.triangles)
    const base = await mis(1000); o.push('base ' + base.toFixed(1)); const g = {}; S.children.forEach(c => { if (c.visible) (g[c.userData.t || c.name || c.type + (c.material?.name || '')] ||= []).push(c) })
    for (const k in g) { const T = g[k].reduce((s, c) => { let q = 0; c.traverse(m => { if (m.geometry) q += (m.geometry.index?.count || m.geometry.attributes.position?.count || 0) / 3 * (m.count ?? 1) }); return s + q }, 0); const v = g[k].map(c => c.layers.mask); g[k].forEach(c => c.layers.disableAll()); await mis(120); const d = base - await mis(); g[k].forEach((c, i) => c.layers.mask = v[i]); if (Math.abs(d) > .25 || T > 2e5) o.push(`${k}(${g[k].length}, ${(T / 1e3) | 0}k): ${d.toFixed(1)}`) }
    o.push('base ' + (await mis(1000)).toFixed(1)); return o.join(' | ') }, [x, z, y])) }
await b.close()
