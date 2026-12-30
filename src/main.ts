import * as T from 'three'
import { Mondo, PRESET, type Qualita } from './mondo'
import { Atmosfera } from './atmosfera'
import { Resa } from './resa'
import { U } from './shader/comune'
import { BASE } from './dati'
import { Oggetti, Gruppo } from './oggetti'
import { Vita } from './vita'
import { Gioco, PANORAMA, type Modo } from './gioco'
import { Suoni } from './audio'
import { Interfaccia, mem } from './ui'
import { campana, Forma } from './forme'
import { CAMPANE, setLingua, t, type Lingua } from './testi'
void Forma
const $ = (i: string) => document.getElementById(i)!, tela = $('tela') as HTMLCanvasElement
setLingua((mem.g('lingua') as Lingua) || (navigator.language.toLowerCase().startsWith('it') ? 'it' : 'en'))
const mess = (a: string, b = '', ricarica = false) => { $('attesa-t').textContent = a + (b ? '. ' + b : ''); if (b) { ($('attesa-b').parentElement as HTMLElement).style.display = 'none'; if (ricarica) { const q = document.createElement('button'); q.textContent = t('ricarica'); q.onclick = () => location.reload(); $('attesa-t').after(q) } } }, barra = (f: number) => $('attesa-b').style.width = Math.round(f * 100) + '%'
mess(t('carico'))
const prova = document.createElement('canvas').getContext('webgl2'); prova?.getExtension('WEBGL_lose_context')?.loseContext()
if (!prova || /[?&]senzawebgl/.test(location.search)) mess(t('webgl'), t('webgl2')); else via().catch(e => { console.error(e); mess(t('errore'), t('errore2'), true) })

async function via() {
  const tocco = matchMedia('(pointer: coarse)').matches, Q = new URLSearchParams(location.search); let qn = (Q.get('q') || mem.g('qualita') || (tocco ? 'bassa' : 'media')) as Qualita; if (!PRESET[qn]) qn = 'media'
  const resa = new Resa(tela), mondo = new Mondo(resa.R), atm = new Atmosfera(); mondo.q = PRESET[qn]; atm.vai(false, true)
  const cam = new T.PerspectiveCamera(60, innerWidth / innerHeight, .12, 40000); (cam as any)._reversedDepth = resa.rev; cam.rotation.order = 'YXZ'
  const F: any = { T, resa, mondo, atm, cam, U, PRESET, pronto: false, fps: [], scala: 1 }; (window as any).__fz = F
  barra(.05); const ind = await (await fetch(BASE + 'indice.json')).json(); await mondo.base(); barra(.45)
  const ogg = new Oggetti(mondo), vita = new Vita(mondo, ogg); await ogg.carica(); await vita.carica(); barra(.6); const gioco = new Gioco(mondo, vita, cam); gioco.prepara(ogg.citta.giro); const suoni = new Suoni()
  Object.assign(F, { ogg, vita, gioco, suoni })
  // ---- collegamento condiviso: #v=x,y,z,rotta,inclinazione,campo&g=mezzo,x,z,rotta,vista&a=n
  const H = new URLSearchParams(location.hash.slice(1)), num = (k: string) => (H.get(k) || '').split(',').map(Number), hv = num('v'), hg = (H.get('g') || '').split(','); const daLink = hv.length === 6 && hv.every(Number.isFinite) && ['piedi', 'bici', 'auto'].includes(hg[0]); let posaFoto: T.Vector3 | null = null
  if (H.get('a') === 'n') atm.vai(true, true); if (daLink) { gioco.modo = hg[0] as Modo; gioco.vai(+hg[1] || hv[0], +hg[2] || hv[2], (+hg[3] || 0) * Math.PI / 180); gioco.vista = hg[4] === 'p' ? 'prima' : 'terza' } else gioco.parti()
  gioco.evento = (n, d) => { ui.evento(n, d); if (n === 'urto') suoni.clic() }
  let scatto = false
  const ui = new Interfaccia(gioco, {
    notte: b => { atm.vai(b); ui.stato() }, ènotte: () => atm.meta === 1, audio: b => { if (b !== undefined) { b ? suoni.accendi() : suoni.spegni() } return suoni.acceso },
    qualita: q => { if (q) { qn = q; mondo.q = PRESET[q]; F.scala = 1; mem.s('qualita', q) } return qn }, scatta: () => { scatto = true }, campanello: () => { suoni.campanello(gioco.modo); vita.campanello() },
    link: () => { const p = cam.position, g = 180 / Math.PI, f = (v: number, n = 1) => +v.toFixed(n), y = Math.atan2(Math.sin(-cam.rotation.y), Math.cos(-cam.rotation.y)); return `${location.origin}${location.pathname}#v=${[f(p.x, 2), f(p.y, 2), f(p.z, 2), f(y * g, 2), f(cam.rotation.x * g, 2), f(cam.fov)].join()}&g=${[gioco.modo, f(gioco.x), f(gioco.z), f(gioco.rotta * g), gioco.vista[0]].join()}${atm.meta ? '&a=n' : ''}` },
    teletrasporto: f => ui.buio(f) }); F.ui = ui; ui.percorso = ogg.citta.giro.map(p => [p[0], -p[1]])
  const oro = new Gruppo(campana(), 24, {}, mondo.scena), sede = CAMPANE.map(c => { const q = vita.suolo.vicina(c.x, c.z, v => v !== 1) || [c.x, c.z]; return { k: c.k, x: q[0], z: q[1], y: mondo.quota(q[0], q[1]) } }); F.sede = sede
  const disegnaCampane = (tm: number, dt: number) => { oro.zero(); for (const s of sede) { if (ui.trovate.has(s.k)) continue; const d = Math.hypot(s.x - cam.position.x, s.z - cam.position.z); if (d < 260) oro.metti(s.x, s.y + 1.15 + Math.sin(tm * 1.7 + s.x) * .09, s.z, tm * 1.1, [1, 1, 1], 0, undefined, 0, 1.05, 1.05); if (dt && !gioco.volo && !gioco.fermo && Math.hypot(s.x - gioco.x, s.z - gioco.z) < (gioco.modo === 'piedi' ? 2.4 : 4.2) && Math.abs(s.y - gioco.y) < 5) { suoni.raccolta(); ui.raccogli(s.k) } } oro.fine() }
  // ---- per le prove automatiche: camera fissa, niente interfaccia
  F.guarda = (x: number, z: number, h: number, yaw: number, pitch: number, fov = 60) => { gioco.fermo = true; gioco.ferma(); gioco.x = x; gioco.z = z; document.body.classList.add('nudo'); cam.position.set(x, mondo.quota(x, z) + h, z); cam.fov = fov; cam.rotation.set(pitch * Math.PI / 180, -yaw * Math.PI / 180, 0, 'YXZ'); cam.updateProjectionMatrix() }
  const primo = mondo.tasselli(ind, gioco.x, gioco.z, f => barra(.6 + .4 * f))
  document.addEventListener('visibilitychange', () => suoni.sospendi(document.hidden)); await primo
  if (daLink) { posaFoto = new T.Vector3(hv[0], hv[1], hv[2]); const base = gioco.vista === 'prima' ? 62 : 60; cam.fov = hv[5]; cam.position.copy(posaFoto); cam.rotation.set(hv[4] * Math.PI / 180, -hv[3] * Math.PI / 180, 0); F.fovFoto = hv[5]; void base; ui.scattaFoto(true, { yaw: hv[3] * Math.PI / 180, pitch: hv[4] * Math.PI / 180, zoom: 1 }) }
  let t0 = performance.now(), lenti = 0, veloci = 0, somma = 0, n = 0, primi = 0; const d3 = new T.Vector3(); let fotoFov = 0, eraFoto = false
  const ciclo = (tm: number) => {
    requestAnimationFrame(ciclo); const grezzo = (tm - t0) / 1000, dt = Math.min(.1, Math.max(0, grezzo)); t0 = tm; F.fps.push(dt); if (F.fps.length > 600) F.fps.shift(); U.uTempo.value += dt
    const q = mondo.q, dpr = Math.min(devicePixelRatio || 1, Math.max(q.dprMax, 1)) * F.scala; resa.misura(innerWidth, innerHeight, dpr, q); cam.aspect = innerWidth / innerHeight
    // risoluzione che si adatta: se il computer non sta al passo si abbassa a gradini, senza togliere edifici
    if (!document.hidden && grezzo < .25 && ++primi > 90) { somma += grezzo; if (++n >= 45) { const m = somma / n; somma = n = 0; const lim = tocco ? 1 / 27 : 1 / 48; if (m > lim) { veloci = 0; if (++lenti >= 2 && F.scala > .5) { F.scala = Math.max(.5, F.scala * .86); lenti = 0 } } else { lenti = 0; if (m < lim * .78 && F.scala < 1 && ++veloci > 14) { F.scala = Math.min(1, F.scala * 1.1); veloci = 0 } } } }
    if (ui.foto) { if (!eraFoto) { fotoFov = daLink && posaFoto ? F.fovFoto : cam.fov; eraFoto = true } cam.rotation.set(ui.foto.pitch, -ui.foto.yaw, 0); cam.fov = 2 * Math.atan(Math.tan(fotoFov * Math.PI / 360) / ui.foto.zoom) * 180 / Math.PI; if (posaFoto) cam.position.copy(posaFoto) } else { if (eraFoto) { eraFoto = false; posaFoto = null } gioco.aggiorna(dt) }
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(); atm.aggiorna(dt); F.riquadri = mondo.aggiornaTerreno(cam, q.lod * Math.max(1, 1 / Math.max(.3, Math.tan(cam.fov * Math.PI / 360) / .6))); mondo.aggiornaTasselli(cam.position); ogg.aggiorna(cam.position, tm); if (gioco.fermo) { vita.giocatore.x = cam.position.x; vita.giocatore.z = cam.position.z } vita.aggiorna(dt, U.uTempo.value, cam.position); disegnaCampane(U.uTempo.value, dt); (ogg.aloni.material as any).uniforms.uPx.value = innerHeight * dpr / 2 / Math.tan(cam.fov * Math.PI / 360)
    cam.getWorldDirection(d3); const f = cam.position.clone().addScaledVector(d3, 38); f.y = mondo.quota(f.x, f.z) + 8; resa.disegna(mondo, cam, q, f)
    if (scatto) { scatto = false; tela.toBlob(b => { if (!b) return; const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `firenze-3d-${atm.meta ? 'notte' : 'giorno'}.jpg`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000) }, 'image/jpeg', .94) }
    ui.aggiorna(dt); suoni.aggiorna(dt, gioco, vita); F.pronto = mondo.pronti >= mondo.totale
  }
  requestAnimationFrame(ciclo); requestAnimationFrame(() => requestAnimationFrame(() => { $('attesa').classList.add('via'); if (!daLink && !tocco) setTimeout(() => { if (!gioco.fermo) ui.avviso(t('suggerisci'), 7000) }, 1500) })); void PANORAMA
}
