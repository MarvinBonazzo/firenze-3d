import * as T from 'three'
import { U } from './shader/comune'
import type { Mondo } from './mondo'
// Passate: ombre vicine -> riflesso nell'Arno -> scena -> alone delle luci -> schermo.
const BIAS = new T.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1), BIAS_R = new T.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, 1, 0, 0, 0, 0, 1)
export class Resa {
  R: T.WebGLRenderer; rt!: T.WebGLRenderTarget; b1!: T.WebGLRenderTarget; b2!: T.WebGLRenderTarget; rif: T.WebGLRenderTarget | null = null; omb: T.WebGLRenderTarget | null = null
  quad: T.Mesh; qs = new T.Scene(); qc = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); mB: T.RawShaderMaterial; mF: T.RawShaderMaterial; w = 1; h = 1; scala = 1; rev = false
  camO = new T.OrthographicCamera(-1, 1, 1, -1, 1, 700); camR = new T.PerspectiveCamera(); aggOmbre: ((c: T.OrthographicCamera) => void) | null = null; dopo: T.Object3D[] = []
  constructor(tela: HTMLCanvasElement) {
    this.R = new T.WebGLRenderer({ canvas: tela, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', reversedDepthBuffer: true } as any)
    this.R.outputColorSpace = T.LinearSRGBColorSpace; this.R.toneMapping = T.NoToneMapping; this.R.autoClear = true; this.R.info.autoReset = false; this.R.setClearColor(0, 1); this.rev = !!(this.R.capabilities as any).reversedDepthBuffer
    const V = 'in vec3 position;out vec2 v;void main(){v=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}', P = 'precision highp float;in vec2 v;out vec4 o;uniform sampler2D t;uniform vec2 p;'
    this.mB = new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: { value: null }, p: { value: new T.Vector2() }, s: { value: 0 } }, vertexShader: V,
      fragmentShader: P + 'uniform float s;void main(){vec3 c=vec3(0.);if(s>.5){for(int i=0;i<4;i++){vec2 q=vec2(float(i&1)*2.-1.,float(i>>1)*2.-1.);c+=texture(t,v+q*p).rgb;}c*=.25;float l=max(c.r,max(c.g,c.b));c*=smoothstep(.80,1.,l);}else{for(int i=-4;i<=4;i++){float w=exp(-float(i*i)/7.);c+=texture(t,v+p*float(i)).rgb*w;}c/=4.65;}o=vec4(c,1.);}' })
    this.mF = new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: { value: null }, b: { value: null }, p: { value: new T.Vector2() }, f: { value: 0 }, uTempo: U.uTempo }, vertexShader: V,
      fragmentShader: P + 'uniform sampler2D b;uniform float f,uTempo;void main(){vec3 c=texture(t,v).rgb;c+=texture(b,v).rgb*f*(1.-c*.7);vec2 q=v-.5;c*=1.-dot(q,q)*.22;float n=fract(sin(dot(v,vec2(12.9898,78.233))+uTempo)*43758.5453);c+=(n-.5)/255.;o=vec4(c,1.);}' })
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.quad = new T.Mesh(g, this.mF); this.quad.frustumCulled = false; this.qs.add(this.quad)
  }
  private bers(w: number, h: number, msaa: number) {
    const r = new T.WebGLRenderTarget(w, h, { samples: msaa, minFilter: T.LinearFilter, magFilter: T.LinearFilter, generateMipmaps: false }); const d = new T.DepthTexture(w, h, T.FloatType); r.depthTexture = d; return r
  }
  misura(w: number, h: number, dpr: number, q: Mondo['q']) {
    const W = Math.max(2, Math.round(w * dpr)), H = Math.max(2, Math.round(h * dpr)); if (this.rt && this.w === W && this.h === H && this.rt.samples === q.msaa && !!this.rif === !!q.rifl && !!this.omb === !!q.ombre) return
    for (const r of [this.rt, this.b1, this.b2, this.rif]) { r?.depthTexture?.dispose(); r?.dispose() }
    this.w = W; this.h = H; this.R.setPixelRatio(1); this.R.setSize(W, H, false); this.rt = this.bers(W, H, q.msaa)
    const o = { minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false }; this.b1 = new T.WebGLRenderTarget(W >> 2, H >> 2, o); this.b2 = new T.WebGLRenderTarget(W >> 2, H >> 2, o)
    this.rif = q.rifl ? this.bers(Math.max(2, Math.round(W * q.rifl)), Math.max(2, Math.round(H * q.rifl)), 0) : null
    if (q.ombre && !this.omb) { this.omb = new T.WebGLRenderTarget(2048, 2048, { minFilter: T.NearestFilter, magFilter: T.NearestFilter }); const d = new T.DepthTexture(2048, 2048, T.UnsignedIntType); d.compareFunction = this.rev ? T.GreaterEqualCompare : T.LessEqualCompare; d.minFilter = d.magFilter = T.LinearFilter; this.omb.depthTexture = d; this.R.setRenderTarget(this.omb); this.R.clear(); U.tOmb.value = d }   // va creata subito: partendo di notte nessuno la disegna
    if (!U.tOmb.value) { const d = new T.DepthTexture(2, 2, T.UnsignedIntType); d.compareFunction = T.LessEqualCompare; const r = new T.WebGLRenderTarget(2, 2); r.depthTexture = d; this.R.setRenderTarget(r); this.R.clear(); U.tOmb.value = d }
    if (!q.ombre) U.uOmbR.value = 0
  }
  disegna(m: Mondo, cam: T.PerspectiveCamera, q: Mondo['q'], fuoco: T.Vector3) {
    const R = this.R; R.info.reset(); U.uCam.value.copy(cam.position); cam.updateMatrixWorld()
    // ---- ombre nitide attorno al giocatore
    const alto = cam.position.y - m.suolo(cam.position.x, cam.position.z)
    if (this.omb && q.ombre && alto < 90 && U.uNotte.value < .75) {
      const r = q.ombre, o = this.camO, s = U.uSole.value as T.Vector3, passo = 2 * r / 2048; o.left = o.bottom = -r; o.right = o.top = r; o.near = 1; o.far = 520; o.updateProjectionMatrix()
      o.position.copy(fuoco).addScaledVector(s, 260); o.lookAt(fuoco); o.updateMatrixWorld(); const c = fuoco.clone().applyMatrix4(o.matrixWorldInverse); c.x = c.x - Math.round(c.x / passo) * passo; c.y = c.y - Math.round(c.y / passo) * passo; o.position.add(new T.Vector3(c.x, c.y, 0).applyQuaternion(o.quaternion)); o.updateMatrixWorld()
      const vis: [T.Object3D, boolean][] = []; for (const x of m.scena.children) { vis.push([x, x.visible]); x.visible = x.visible && (!!x.userData.ombra || (x.userData.t === 'v' || x.userData.t === 'm' || x.userData.t === 'w') && Math.hypot(x.position.x - fuoco.x, x.position.z - fuoco.z) < r + (x.userData.t === 'w' ? 360 : 190)) }
      this.aggOmbre?.(o); const sc: [T.Mesh, any][] = []; m.scena.traverseVisible(x => { const e = x as T.Mesh; if (e.isMesh) { sc.push([e, e.material]); e.material = e.userData.ombra || m.ombraM } })
      R.setRenderTarget(this.omb); R.clear(); R.render(m.scena, o); for (const [e, a] of sc) e.material = a; for (const [x, v] of vis) x.visible = v
      const M = U.uOmbM.value as T.Matrix4; M.multiplyMatrices(o.projectionMatrix, o.matrixWorldInverse); M.premultiply(this.rev ? BIAS_R : BIAS); U.uOmbB.value = this.rev ? .00025 : -.00025; U.uOmbR.value = r * .96; U.uOmbC.value.copy(fuoco)
    } else U.uOmbR.value = 0
    // ---- riflesso
    const ac = m.acqua, um = (ac.material as T.RawShaderMaterial).uniforms, Y = 41.6; um.uRifOn.value = 0
    if (this.rif && this.vicinoAcqua(cam)) {
      const c = this.camR; c.copy(cam as any); const p = cam.position, d = new T.Vector3(); cam.getWorldDirection(d); const u = new T.Vector3(0, 1, 0).applyQuaternion(cam.quaternion)
      c.position.set(p.x, 2 * Y - p.y, p.z); c.up.set(u.x, -u.y, u.z).multiplyScalar(-1); d.y *= -1; c.up.set(-u.x, u.y, -u.z); c.lookAt(c.position.clone().add(d)); c.projectionMatrix.copy(cam.projectionMatrix); c.updateMatrixWorld()
      const via: T.Object3D[] = []; for (const x of m.scena.children) if (x.visible && (x === ac || x.userData.t === 'l' && Math.hypot(x.position.x - p.x, x.position.z - p.z) > 1500 || x.userData.t === 'v' && Math.hypot(x.position.x - p.x, x.position.z - p.z) > 900 || x.userData.noRif)) { x.visible = false; via.push(x) }
      U.uRiflY.value = Y - .1; U.uCam.value.copy(c.position); this.cielo(m, c); R.setRenderTarget(this.rif); R.clear(); R.render(m.scena, c); U.uRiflY.value = -1e4; U.uCam.value.copy(p); for (const x of via) x.visible = true
      um.tRif.value = this.rif.texture; um.uRifOn.value = 1; um.uRiM.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse)
    }
    this.cielo(m, cam); R.setRenderTarget(this.rt); R.clear(); R.render(m.scena, cam)
    const f = q.bloom ? .08 + .46 * U.uLumi.value : 0
    if (f > 0) { this.quad.material = this.mB; const B = this.mB.uniforms; B.t.value = this.rt.texture; B.s.value = 1; B.p.value.set(1 / this.w, 1 / this.h); R.setRenderTarget(this.b1); R.render(this.qs, this.qc)
      B.s.value = 0; for (const k of [1, 2.6]) { B.t.value = this.b1.texture; B.p.value.set(k * 4 / this.w, 0); R.setRenderTarget(this.b2); R.render(this.qs, this.qc); B.t.value = this.b2.texture; B.p.value.set(0, k * 4 / this.h); R.setRenderTarget(this.b1); R.render(this.qs, this.qc) } }
    this.quad.material = this.mF; const F = this.mF.uniforms; F.t.value = this.rt.texture; F.b.value = this.b1.texture; F.f.value = f; R.setRenderTarget(null); R.render(this.qs, this.qc)
  }
  private cielo(m: Mondo, c: T.PerspectiveCamera) { const u = (m.cielo.material as T.RawShaderMaterial).uniforms; u.uInv.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).invert(); u.uZeta.value = this.rev ? 0 : 1 }
  private vicinoAcqua(c: T.PerspectiveCamera) {       // asse dell'Arno spezzato: basta sapere se siamo entro qualche centinaio di metri
    const A = [[-1536, 60], [-1000, -190], [-560, -400], [-216, -590], [274, -770], [850, -830], [1792, -920]], x = c.position.x, n = -c.position.z; let m = 1e9
    for (let i = 0; i < A.length - 1; i++) { const [ax, an] = A[i], [bx, bn] = A[i + 1], ux = bx - ax, un = bn - an, t = Math.max(0, Math.min(1, ((x - ax) * ux + (n - an) * un) / (ux * ux + un * un))); m = Math.min(m, Math.hypot(x - ax - t * ux, n - an - t * un)) }
    return m < 330 && c.position.y > 42
  }
}
