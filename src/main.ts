import * as T from 'three'
import { Mondo, PRESET, type Qualita } from './mondo'
import { Atmosfera } from './atmosfera'
import { Resa } from './resa'
import { U } from './shader/comune'
import { BASE, arrivo, congeda } from './dati'
import { Oggetti, Gruppo } from './oggetti'
import { Vita } from './vita'
import { Gioco, PANORAMA, type Modo } from './gioco'
import { Suoni } from './audio'
import { Interfaccia, mem, type Scelta } from './ui'
import { campana, Forma } from './forme'
import { CAMPANE, setLingua, t, type Lingua } from './testi'
void Forma
const $ = (i: string) => document.getElementById(i)!, tela = $('tela') as HTMLCanvasElement
setLingua((mem.g('lingua') as Lingua) || (navigator.language.toLowerCase().startsWith('it') ? 'it' : 'en'))
const mess = (a: string, b = '', ricarica = false) => { $('attesa-t').textContent = a + (b ? '. ' + b : ''); if (b) { $('attesa-b').style.display = 'none'; if (ricarica) { const q = document.createElement('button'); q.textContent = t('ricarica'); q.onclick = () => location.reload(); $('attesa-t').after(q) } } }, barra = (f: number) => { $('attesa-b').textContent = Math.round(f * 100) + '%' }
mess(t('carico'))
const prova = document.createElement('canvas').getContext('webgl2'); prova?.getExtension('WEBGL_lose_context')?.loseContext()
if (!prova || /[?&]senzawebgl/.test(location.search)) mess(t('webgl'), t('webgl2')); else via().catch(e => { console.error(e); mess(t('errore'), t('errore2'), true) })

async function via() {
  const tocco = matchMedia('(pointer: coarse)').matches, Q = new URLSearchParams(location.search); const GRADI: Qualita[] = ['bassa', 'media', 'alta']
  // qualita' automatica: la prima volta si cronometra la scena vera su questo dispositivo, poi si ricorda il risultato per tre giorni
  let scelta = (Q.get('q') || mem.g('qualita') || 'auto') as Scelta; if (!PRESET[scelta as Qualita]) scelta = 'auto'; if (tocco) { PRESET.media.fini = false; PRESET.media.dprMax = 2; PRESET.bassa.dprMax = 1.7; PRESET.bassa.msaa = 4 }          // gli schermi dei telefoni hanno due o tre punti per lato: con uno solo l'immagine si sgrana
  const [gv, gt] = (mem.g('grado5') || '').split('|'), noto = scelta === 'auto' && GRADI.includes(gv as Qualita) && Date.now() - +gt < 2592e5; let qn: Qualita = scelta !== 'auto' ? scelta : noto ? gv as Qualita : tocco ? 'bassa' : 'media'; const segna = () => mem.s('grado5', qn + '|' + Date.now())
  // se il telefono toglie la memoria grafica alla pagina si riparte da soli, piu' leggeri; alla seconda volta si avvisa
  tela.addEventListener('webglcontextlost', e => { e.preventDefault(); const via = () => { if (sessionStorage.getItem('fz.perso')) { mess(t('errore'), t('errore2'), true); return } sessionStorage.setItem('fz.perso', '1'); mem.s('grado5', 'bassa|' + Date.now()); location.reload() }; document.hidden ? document.addEventListener('visibilitychange', via, { once: true }) : via() })
  const resa = new Resa(tela), mondo = new Mondo(resa.R), atm = new Atmosfera(); mondo.q = PRESET[qn]; atm.vai(true, true)          // si parte di notte
  const cam = new T.PerspectiveCamera(60, innerWidth / innerHeight, .12, 40000); (cam as any)._reversedDepth = resa.rev; cam.rotation.order = 'YXZ'
  const F: any = { T, resa, mondo, atm, cam, U, PRESET, pronto: false, fps: [], scala: 1 }; (window as any).__fz = F
  arrivo.dillo = () => barra(.02 + .5 * Math.min(1, arrivo.conta / (mondo.q.fini ? 31 : 27))); barra(.02)
  const ind = await fetch(BASE + 'indice.json').then(r => r.json()); await mondo.base()
  const ogg = new Oggetti(mondo), vita = new Vita(mondo, ogg); await ogg.carica(); await vita.carica(); arrivo.dillo = () => {}; barra(.52); const gioco = new Gioco(mondo, vita, cam); gioco.prepara(ogg.citta.giro); const suoni = new Suoni(); suoni.musica = mem.g('musica') !== '0'
  Object.assign(F, { ogg, vita, gioco, suoni })
  // ---- collegamento condiviso: #v=x,y,z,rotta,inclinazione,campo&g=mezzo,x,z,rotta,vista&a=n
  const H = new URLSearchParams(location.hash.slice(1)), num = (k: string) => (H.get(k) || '').split(',').map(Number), hv = num('v'), hg = (H.get('g') || '').split(','); const daLink = hv.length === 6 && hv.every(Number.isFinite) && ['piedi', 'bici', 'auto', 'volo'].includes(hg[0]); let posaFoto: T.Vector3 | null = null
  if (daLink) { if (H.get('a') !== 'n') atm.vai(false, true); gioco.vai(+hg[1] || hv[0], +hg[2] || hv[2], (+hg[3] || 0) * Math.PI / 180); gioco.vista = hg[4] === 't' ? 'terza' : 'prima'; if (hg[0] === 'volo') { gioco.volo = 1; gioco.hv = Math.max(20, hv[1] - mondo.suolo(hv[0], hv[2])); gioco.y = hv[1] } } else gioco.parti()
  gioco.evento = (n, d) => { ui.evento(n, d); if (n === 'urto') suoni.clic() }
  let scatto = false
  const ui = new Interfaccia(gioco, {
    notte: b => { atm.vai(b); ui.stato() }, ènotte: () => atm.meta === 1, audio: b => { if (b !== undefined) { b ? suoni.accendi() : suoni.spegni() } return suoni.acceso }, musica: b => { if (b !== undefined) { suoni.musica = b; mem.s('musica', b ? '1' : '0') } return suoni.musica },
    qualita: q => { if (q) { scelta = q; if (q !== 'auto') qn = q; else { cronometra(); segna() } mondo.q = PRESET[qn]; F.scala = 1; mem.s('qualita', q); if (mondo.q.fini) mondo.materialiFini() } return scelta }, grado: () => qn, scatta: () => { scatto = true },
    link: () => { const p = cam.position, g = 180 / Math.PI, f = (v: number, n = 1) => +v.toFixed(n), y = Math.atan2(Math.sin(-cam.rotation.y), Math.cos(-cam.rotation.y)); return `${location.origin}${location.pathname}#v=${[f(p.x, 2), f(p.y, 2), f(p.z, 2), f(y * g, 2), f(cam.rotation.x * g, 2), f(cam.fov)].join()}&g=${[gioco.volo ? 'volo' : gioco.modo, f(gioco.x), f(gioco.z), f(gioco.rotta * g), gioco.vista[0]].join()}${atm.meta ? '&a=n' : ''}` },
    teletrasporto: f => ui.buio(f, () => { respiro(); gioco.aggiorna(0); return mondo.tutto(x => ui.attesa(x)) }) }); F.ui = ui; ui.percorso = ogg.citta.giro.map(p => [p[0], -p[1]])
  const oro = new Gruppo(campana(), 24, {}, mondo.scena); oro.m.userData.vivo = true; const sede = CAMPANE.map(c => { const q = vita.suolo.vicina(c.x, c.z, v => v !== 1) || [c.x, c.z]; return { k: c.k, x: q[0], z: q[1], y: mondo.quota(q[0], q[1]) } }); F.sede = sede
  const disegnaCampane = (tm: number, dt: number) => { oro.zero(); for (const s of sede) { if (ui.trovate.has(s.k)) continue; const d = Math.hypot(s.x - cam.position.x, s.z - cam.position.z); const vo = gioco.volo ? 2.6 : 1.05; if (d < 260) oro.metti(s.x, s.y + 1.15 + Math.sin(tm * 1.7 + s.x) * .09, s.z, tm * 1.1, [1, 1, 1], 0, undefined, 0, vo, vo); if (dt && !gioco.fermo && Math.hypot(s.x - gioco.x, s.z - gioco.z) < (gioco.volo ? 16 : 4.2) && gioco.y - s.y < (gioco.volo ? 70 : 5) && s.y - gioco.y < 5) { suoni.raccolta(); ui.raccogli(s.k) } } oro.fine() }
  // ---- per le prove automatiche: camera fissa, niente interfaccia
  F.guarda = (x: number, z: number, h: number, yaw: number, pitch: number, fov = 60) => { gioco.fermo = true; gioco.ferma(); gioco.x = x; gioco.z = z; document.body.classList.add('nudo'); cam.position.set(x, mondo.quota(x, z) + h, z); cam.fov = fov; cam.rotation.set(pitch * Math.PI / 180, -yaw * Math.PI / 180, 0, 'YXZ'); cam.updateProjectionMatrix() }
  const primo = mondo.tasselli(ind, gioco.x, gioco.z, f => barra(.52 + .47 * f), null)               // si apre solo quando c'e' tutta la citta': niente che compare dopo
  document.addEventListener('visibilitychange', () => suoni.sospendi(document.hidden)); await primo
  if (daLink) { posaFoto = new T.Vector3(hv[0], hv[1], hv[2]); const base = gioco.vista === 'prima' ? 62 : 60; cam.fov = hv[5]; cam.position.copy(posaFoto); cam.rotation.set(hv[4] * Math.PI / 180, -hv[3] * Math.PI / 180, 0); F.fovFoto = hv[5]; void base; ui.scattaFoto(true, { yaw: hv[3] * Math.PI / 180, pitch: hv[4] * Math.PI / 180, zoom: 1 }) }
  let t0 = performance.now(), lenti = 0, veloci = 0, somma = 0, n = 0, primi = 0, periodo = 1, prima = 0, fisso30 = false; const d3 = new T.Vector3(); let fotoFov = 0, eraFoto = false
  // punti disegnati per ogni punto dello schermo: mai sotto un minimo, altrimenti l'immagine si sgrana. La tela resta fitta: l'ingrandimento rinforza i bordi
  const pieno = () => Math.min(devicePixelRatio || 1, Math.max(mondo.q.dprMax, 1)), minScala = () => Math.min(1, (tocco ? 1.35 : .72) / pieno()), nitidezza = () => pieno() * Math.max(F.scala, minScala())
  const quadro = (dt: number, tm: number) => {
    const q = mondo.q, dpr = nitidezza(); resa.misura(innerWidth, innerHeight, dpr, q, tocco ? Math.min(devicePixelRatio || 1, 2.5) : pieno()); cam.aspect = innerWidth / innerHeight
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(); atm.aggiorna(dt); F.riquadri = mondo.aggiornaTerreno(cam, q.lod * Math.max(1, 1 / Math.max(.3, Math.tan(cam.fov * Math.PI / 360) / .6))); mondo.aggiornaTasselli(cam.position, 2 * Math.tan(cam.fov * Math.PI / 360) / (innerHeight * dpr)); ogg.aggiorna(cam.position, tm); if (gioco.fermo) { vita.giocatore.x = cam.position.x; vita.giocatore.z = cam.position.z } cam.getWorldDirection(vita.avanti); vita.aggiorna(dt, U.uTempo.value, cam.position); disegnaCampane(U.uTempo.value, dt); (ogg.aloni.material as any).uniforms.uPx.value = innerHeight * dpr / 2 / Math.tan(cam.fov * Math.PI / 360)
    cam.getWorldDirection(d3); const f = cam.position.clone().addScaledVector(d3, 38); f.y = mondo.quota(f.x, f.z) + 8; resa.disegna(mondo, cam, q, f)
  }
  // cronometro: qualche fotogramma vero, aspettando ogni volta che la scheda grafica abbia finito
  const cronometra = () => {
    const gl = resa.R.getContext() as WebGL2RenderingContext, px = new Uint8Array(4), s0 = F.scala
    const blocco = (n: number) => { const a = performance.now(); for (let i = 0; i < n; i++) quadro(0, a); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now() - a }
    // il primo giro prepara, poi si confrontano sequenze lunghe e corte: la differenza e' il costo vero di un fotogramma
    // (Firefox e Safari preparano i materiali solo al primo uso, anche per due secondi: quei primi fotogrammi non si contano, poi si aspetta che il tempo smetta di scendere)
    const ms = (g: Qualita) => { mondo.q = PRESET[g]; F.scala = 1; for (let i = 0, w = 1e9; i < 4 && w > 60; i++) { const x = blocco(1); if (i > 1 && x > w * .8) break; w = x } const t1 = performance.now(); let p = blocco(2) / 2; for (let i = 0; i < 9 && performance.now() - t1 < 1600; i++) { const w = blocco(2) / 2, fermo = w > p * .85; p = Math.min(p, w); if (fermo && i > 1) break } if (p > 60) return p; const v = [0, 1, 2].map(() => (blocco(8) - blocco(2)) / 6).sort((a, b) => a - b); return Math.max(.1, v[0]) }
    // si misura qui e dal Piazzale, il punto piu' pesante: il grado e la nitidezza scelti adesso devono bastare ovunque, cosi' l'immagine non cambia sotto gli occhi
    const viste: (() => void)[] = [() => {}, () => { cam.position.set(PANORAMA.x, mondo.quota(PANORAMA.x, PANORAMA.z) + 1.7, PANORAMA.z); cam.rotation.set(PANORAMA.pitch * Math.PI / 180, -PANORAMA.yaw * Math.PI / 180, 0, 'YXZ'); cam.fov = 50 }], c0 = cam.position.clone(), r0 = cam.rotation.clone(), f0 = cam.fov
    const peggio = (g: Qualita) => { let m = 0; for (const v of viste) { v(); m = Math.max(m, ms(g)); cam.position.copy(c0); cam.rotation.copy(r0); cam.fov = f0; if (m > 40) break } return m }, tetto = tocco ? 24 : 10.5
    const M: any = F.cronometro = { media: peggio('media'), alta: 0, bassa: 0 }; qn = M.media < tetto * (tocco ? 1.35 : 1.5) ? 'media' : 'bassa'; let m = M.media; if (!tocco && M.media < 6) { M.alta = peggio('alta'); if (M.alta < 9) { qn = 'alta'; m = M.alta } } if (qn === 'bassa') m = M.bassa = peggio('bassa')
    mondo.q = PRESET[qn]; void s0; F.scala = Math.max(minScala(), Math.min(1, Math.sqrt(tetto / m))); mem.s('scala3', F.scala.toFixed(3))
  }
  if (noto) F.scala = Math.max(minScala(), Math.min(1, +(mem.g('scala3') || 1) || 1))
  F.grado = () => qn; F.cronometra = cronometra; F.quadro = quadro; await Promise.race([mondo.scalda(cam), new Promise(ok => setTimeout(ok, 5000))])
  if (scelta === 'auto' && !noto && !document.hidden) { if (!gioco.fermo) gioco.aggiorna(0); cronometra(); segna() }
  // se il dispositivo fatica cala un poco la nitidezza, a passi piccoli; migliorare si puo' solo durante un salto, a schermo coperto. Gli edifici non si tolgono mai
  const regola = (m: number) => {
    periodo = Math.min(periodo, m); if (fisso30 && m < .028) fisso30 = false
    const lim = fisso30 ? 1 / 27 : tocco ? 1 / 28 : 1 / 45, minimo = minScala()
    if (m > lim) { veloci = 0; if (++lenti < 3) return; lenti = 1
      if (Math.abs(m - 1 / 30) < .0012 && prima && Math.abs(m - prima) < .0008) { fisso30 = true; prima = 0; return }          // il dispositivo e' bloccato a 30 (risparmio energia): inutile sfocare
      prima = m
      if (F.scala > minimo + .01) F.scala = Math.max(minimo, F.scala * .94)
      else if (scelta === 'auto' && qn !== 'bassa') { giu = true; if (m > 1 / 26) respiro() } }
    else { lenti = 0; if (m < lim * .74 || m < periodo * 1.06) veloci++ }
  }
  /** cambi di qualita' che si noterebbero: si fanno mentre lo schermo e' coperto */
  const respiro = () => {
    if (giu) { giu = false; qn = GRADI[Math.max(0, GRADI.indexOf(qn) - 1)]; mondo.q = PRESET[qn]; F.scala = 1; segna(); mem.s('scala3', '1') }
    else if (veloci > 14) { veloci = 0; if (F.scala < 1) F.scala = Math.min(1, F.scala * 1.12) }
  }; F.respiro = respiro
  let giu = false
  const ciclo = (tm: number) => {
    requestAnimationFrame(ciclo); const grezzo = (tm - t0) / 1000, dt = Math.min(.1, Math.max(0, grezzo)); t0 = tm; F.fps.push(dt); if (F.fps.length > 600) F.fps.shift(); U.uTempo.value += dt; mondo.unPasso(); mondo.cresci(dt)
    if (!document.hidden && grezzo < .25 && ++primi > 90) { somma += grezzo; if (++n >= 45) { const m = somma / n; somma = n = 0; regola(m) } }
    if (ui.foto) { if (!eraFoto) { fotoFov = daLink && posaFoto ? F.fovFoto : cam.fov; eraFoto = true } cam.rotation.set(ui.foto.pitch, -ui.foto.yaw, 0); cam.fov = 2 * Math.atan(Math.tan(fotoFov * Math.PI / 360) / ui.foto.zoom) * 180 / Math.PI; if (posaFoto) cam.position.copy(posaFoto) } else { if (eraFoto) { eraFoto = false; posaFoto = null } gioco.aggiorna(dt) }
    quadro(dt, tm)
    if (scatto) { scatto = false; tela.toBlob(b => { if (!b) return; const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `firenze-3d-${atm.meta ? 'notte' : 'giorno'}.jpg`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000) }, 'image/jpeg', .94) }
    ui.aggiorna(dt); suoni.aggiorna(dt, gioco, vita); F.pronto = mondo.pronti >= mondo.totale
  }
  mondo.aperta = true; congeda(); requestAnimationFrame(ciclo); let giri = 0; const apri = () => { if (++giri < 12) { requestAnimationFrame(apri); return } $('attesa').classList.add('via'); if (!daLink && !tocco) setTimeout(() => { if (!gioco.fermo) ui.avviso(t('suggerisci'), 7000) }, 1500) }; requestAnimationFrame(apri)
}
