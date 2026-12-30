// come scene.mjs ma con Firefox vero (profilo temporaneo): node strumenti/firefox.mjs WxH "js ;; attesa ;; file" ...
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'
const [dim, ...passi] = process.argv.slice(2), [w, h] = dim.split('x').map(Number), porta = 9300 + Math.floor(Math.random() * 600)
const prof = fs.mkdtempSync(path.join(process.env.TMPDIR || os.tmpdir(), 'ffx-')); fs.writeFileSync(prof + '/user.js', 'user_pref("browser.shell.checkDefaultBrowser",false);user_pref("datareporting.policy.dataSubmissionEnabled",false);user_pref("app.update.enabled",false);user_pref("browser.startup.page",0);user_pref("intl.accept_languages","it-IT");')
const f = spawn('/Applications/Firefox.app/Contents/MacOS/firefox', ['--headless', '--no-remote', '--new-instance', '--profile', prof, '--remote-debugging-port', String(porta), `--width=${w}`, `--height=${h}`], { stdio: 'ignore' })
const dormi = ms => new Promise(r => setTimeout(r, ms)); let ws
for (let i = 0; i < 60 && !ws; i++) { await dormi(250); ws = await new Promise(r => { const s = new WebSocket(`ws://127.0.0.1:${porta}/session`); s.onopen = () => r(s); s.onerror = () => r(null) }) }
if (!ws) { f.kill(); throw Error('Firefox non risponde') }
let n = 0; const att = new Map(), log = []
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { att.get(m.id)?.(m); att.delete(m.id) } else if (m.method === 'log.entryAdded' && ['error', 'warn'].includes(m.params.level)) log.push(m.params.level + ' ' + String(m.params.text).slice(0, 500)) }
const cmd = (method, params) => new Promise(r => { att.set(++n, r); ws.send(JSON.stringify({ id: n, method, params })) })
await cmd('session.new', { capabilities: {} }); await cmd('session.subscribe', { events: ['log.entryAdded'] })
const ctx = (await cmd('browsingContext.getTree', {})).result.contexts[0].context
await cmd('browsingContext.setViewport', { context: ctx, viewport: { width: w, height: h }, devicePixelRatio: +(process.env.DPR || 1) })
const js = async s => { const r = await cmd('script.evaluate', { expression: s, target: { context: ctx }, awaitPromise: true }); return r.result?.type === 'exception' ? 'ERR ' + r.result.exceptionDetails.text : r.result?.result?.value }
await cmd('browsingContext.navigate', { context: ctx, url: (process.env.SITO || 'http://localhost:5178/') + (process.env.CODA || ''), wait: 'interactive' })
for (let i = 0; i < 200; i++) { if (await js("!!(window.__fz&&__fz.ui&&document.getElementById('attesa').classList.contains('via'))")) break; await dormi(200) }
for (const q of passi) { const [s, a, file] = q.split(';;').map(x => x.trim()); if (s) { const r = await js(s); if (r !== undefined) console.log(JSON.stringify(r)) } await dormi(+a || 0)
  if (file) { const r = await cmd('browsingContext.captureScreenshot', { context: ctx, format: { type: 'image/jpeg', quality: .86 } }); if (r.result) fs.writeFileSync(file, Buffer.from(r.result.data, 'base64')); else console.log('foto fallita', JSON.stringify(r).slice(0, 200)) } }
if (log.length) console.log('LOG ' + [...new Set(log)].slice(0, 12).join('\n')); ws.close(); f.kill(); await dormi(600); fs.rmSync(prof, { recursive: true, force: true })
