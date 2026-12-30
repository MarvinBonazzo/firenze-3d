import * as T from 'three'
import { U } from './shader/comune'
import type { Mondo } from './mondo'
// Passate: ombre (fine vicino, larga riusata) -> riflesso nell'Arno -> scena -> ombra raccolta negli angoli -> alone delle luci -> schermo.
const BIAS = new T.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1), BIAS_R = new T.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, 1, 0, 0, 0, 0, 1)
export class Resa {
  R: T.WebGLRenderer; rt!: T.WebGLRenderTarget; b1!: T.WebGLRenderTarget; b2!: T.WebGLRenderTarget; rif: T.WebGLRenderTarget | null = null; omb: T.WebGLRenderTarget | null = null; omb2: T.WebGLRenderTarget | null = null; oc1: T.WebGLRenderTarget | null = null; oc2: T.WebGLRenderTarget | null = null
  private rifOk = false; private c2 = new T.Vector3(1e9, 0, 0); private n2 = -1; private giro = 0; private ada = new T.WebGLRenderTarget(1, 1, { depthBuffer: false }); private adaV = 1; private adaT = 1; private leggo = false; mO: T.RawShaderMaterial; mS: T.RawShaderMaterial; mA: T.RawShaderMaterial
  quad: T.Mesh; qs = new T.Scene(); qc = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); mB: T.RawShaderMaterial; mF: T.RawShaderMaterial; w = 1; h = 1; scala = 1; rev = false
  camO = new T.OrthographicCamera(-1, 1, 1, -1, 1, 700); camR = new T.PerspectiveCamera(); aggOmbre: ((c: T.OrthographicCamera) => void) | null = null; dopo: T.Object3D[] = []
  constructor(tela: HTMLCanvasElement) {
    this.R = new T.WebGLRenderer({ canvas: tela, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', reversedDepthBuffer: true } as any)
    this.R.outputColorSpace = T.LinearSRGBColorSpace; this.R.toneMapping = T.NoToneMapping; this.R.autoClear = true; this.R.info.autoReset = false; this.R.setClearColor(0, 1); this.rev = !!(this.R.capabilities as any).reversedDepthBuffer
    const V = 'in vec3 position;out vec2 v;void main(){v=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}', P = 'precision highp float;in vec2 v;out vec4 o;uniform sampler2D t;uniform vec2 p;'
    this.mB = new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: { value: null }, p: { value: new T.Vector2() }, s: { value: 0 } }, vertexShader: V,
      fragmentShader: P + 'uniform float s;void main(){vec3 c=vec3(0.);if(s>.5){for(int i=0;i<4;i++){vec2 q=vec2(float(i&1)*2.-1.,float(i>>1)*2.-1.);c+=texture(t,v+q*p).rgb;}c*=.25;float l=max(c.r,max(c.g,c.b));c*=smoothstep(.80,1.,l);}else{for(int i=-4;i<=4;i++){float w=exp(-float(i*i)/7.);c+=texture(t,v+p*float(i)).rgb*w;}c/=4.65;}o=vec4(c,1.);}' })
    this.mF = new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: { value: null }, b: { value: null }, oc: { value: null }, p: { value: new T.Vector2() }, f: { value: 0 }, k: { value: 0 }, su: { value: 0 }, uTempo: U.uTempo }, vertexShader: V,
      fragmentShader: P + `uniform sampler2D b,oc;uniform float f,k,su,uTempo;
        // quando la scena ha meno punti dello schermo: ingrandimento morbido (Catmull-Rom) con i bordi rinforzati, senza aloni
        vec3 netto(){vec2 R=vec2(textureSize(t,0)),s=v*R,a=floor(s-.5)+.5,q=s-a,w0=q*(-.5+q*(1.-.5*q)),w1=1.+q*q*(-2.5+1.5*q),w2=q*(.5+q*(2.-1.5*q)),w3=q*q*(-.5+.5*q),w=w1+w2,A=(a-1.)/R,D=(a+2.)/R,M=(a+w2/w)/R;
          vec3 m=texture(t,M).rgb;vec4 z=vec4(m,1.)*w.x*w.y+vec4(texture(t,vec2(M.x,A.y)).rgb,1.)*w.x*w0.y+vec4(texture(t,vec2(A.x,M.y)).rgb,1.)*w0.x*w.y+vec4(texture(t,vec2(D.x,M.y)).rgb,1.)*w3.x*w.y+vec4(texture(t,vec2(M.x,D.y)).rgb,1.)*w.x*w3.y;vec3 c=z.rgb/z.w;
          ivec2 i=ivec2(a),L=ivec2(R)-1;vec3 e=texelFetch(t,clamp(i,ivec2(0),L),0).rgb,g=texelFetch(t,clamp(i+ivec2(1,0),ivec2(0),L),0).rgb,h=texelFetch(t,clamp(i+ivec2(0,1),ivec2(0),L),0).rgb,o=texelFetch(t,clamp(i+1,ivec2(0),L),0).rgb,mn=min(min(e,g),min(h,o)),mx=max(max(e,g),max(h,o));
          c+=(c-(e+g+h+o)*.25)*.45;return clamp(c,mn,mx);}
        void main(){vec3 c=su>0.?netto():texture(t,v).rgb;
        if(k>0.){float a=texture(oc,v).r;float l=dot(c,vec3(.3,.6,.1));a=mix(a,1.,smoothstep(.55,.95,l)*.55);c*=mix(1.,a,k);}
        if(f>0.)c+=texture(b,v).rgb*f*(1.-c*.7);vec2 q=v-.5;c*=1.-dot(q,q)*.14;float n=fract(sin(dot(v,vec2(12.9898,78.233))+uTempo)*43758.5453);c+=(n-.5)/255.;o=vec4(c,1.);}` })
    // ombra raccolta: quanto e' chiuso attorno ogni punto, ricavato dalla sola profondita', a meta' risoluzione
    this.mO = new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, defines: { N: 6, REV: this.rev ? 1 : 0 }, uniforms: { t: { value: null }, p: { value: new T.Vector2() }, inv: { value: new T.Matrix4() }, sc: { value: 1 } }, vertexShader: V,
      fragmentShader: 'precision highp float;in vec2 v;out vec4 o;uniform highp sampler2D t;uniform vec2 p;uniform mat4 inv;uniform float sc;' + `
        vec3 pos(vec2 u){vec2 Z=vec2(textureSize(t,0));u=(floor(u*Z)+.5)/Z;float d=textureLod(t,u,0.).r;vec4 q=inv*vec4(u*2.-1.,REV==1?d:d*2.-1.,1.);return q.xyz/q.w;}
        void main(){float d=textureLod(t,v,0.).r;if(REV==1?d<=1e-6:d>=1.){o=vec4(1.);return;}vec3 P=pos(v);float z=-P.z;
          vec3 a=pos(v+vec2(p.x,0.))-P,b=P-pos(v-vec2(p.x,0.)),c=pos(v+vec2(0.,p.y))-P,e=P-pos(v-vec2(0.,p.y));vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(e.z)?c:e));
          float R=mix(.9,3.5,clamp(z/90.,0.,1.)),r=min(R*sc/z,.16);float s=0.;ivec2 g=ivec2(gl_FragCoord.xy)&3;int by=((g.x^g.y)&1)*8+(g.y&1)*4+(((g.x>>1)^(g.y>>1))&1)*2+((g.y>>1)&1);float f=6.2832*float(by)/16.;
          if(r<p.y*1.5){o=vec4(1.,fract(z*.5),0.,1.);return;}
          for(int i=0;i<N;i++){float t1=(float(i)+.5)/float(N),an=f+float(i)*2.3999632;vec2 u=v+vec2(cos(an),sin(an))*r*sqrt(t1)*vec2(p.x/p.y,1.);if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)continue;vec3 q=pos(u)-P;float dd=dot(q,q);s+=max(dot(q,n)-.02-z*.002,0.)/(dd+.02)*max(1.-dd/(R*R),0.)*sqrt(dd+.02);}
          float ao=clamp(1.-2.7*s/float(N),0.,1.);float zz=clamp(z/400.,0.,.999)*255.;o=vec4(ao,floor(zz)/255.,fract(zz),1.);}` })
    this.mS = new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: { value: null }, p: { value: new T.Vector2() } }, vertexShader: V,
      fragmentShader: P + 'float z(vec4 c){return c.g+c.b/255.;}void main(){vec4 c=texture(t,v);float z0=z(c),s=0.,w=0.;for(int i=-1;i<3;i++)for(int j=-1;j<3;j++){vec4 q=texture(t,v+vec2(float(i),float(j))*p);float k=max(0.,1.-abs(z(q)-z0)*60./(z0+.02))+.001;s+=q.r*k;w+=k;}o=vec4(vec3(s/w),1.);}' })
    // quanta luce c'e' attorno al giocatore: l'occhio si abitua ai vicoli
    this.mA = new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: U.tLuce, p: { value: new T.Vector2() } }, vertexShader: V, fragmentShader: P + 'void main(){float s=0.;for(int i=0;i<16;i++){vec2 q=vec2(float(i&3)-1.5,float(i>>2)-1.5)*.0018;s+=textureLod(t,p+q,0.).g;}o=vec4(s/16.);}' })
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.quad = new T.Mesh(g, this.mF); this.quad.frustumCulled = false; this.qs.add(this.quad)
  }
  private bers(w: number, h: number, msaa: number) {
    const r = new T.WebGLRenderTarget(w, h, { samples: msaa, minFilter: T.LinearFilter, magFilter: T.LinearFilter, generateMipmaps: false }); const d = new T.DepthTexture(w, h, T.FloatType); r.depthTexture = d; return r
  }
  private wt = 0; private ht = 0
  /** dpr: punti disegnati per la scena; dprT: punti veri della tela sullo schermo (se sono di piu' si ingrandisce con i bordi netti) */
  misura(w: number, h: number, dpr: number, q: Mondo['q'], dprT = dpr) {
    const WT = Math.max(2, Math.round(w * Math.max(dpr, dprT))), HT = Math.max(2, Math.round(h * Math.max(dpr, dprT))); if (WT !== this.wt || HT !== this.ht) { this.wt = WT; this.ht = HT; this.R.setPixelRatio(1); this.R.setSize(WT, HT, false) }
    const W = Math.max(2, Math.round(w * dpr)), H = Math.max(2, Math.round(h * dpr)); if (this.rt && this.w === W && this.h === H && this.rt.samples === q.msaa && !!this.rif === !!q.rifl && !!this.omb === !!q.ombre && this.omb2?.width === q.latoOmbre && (this.oc1 ? this.mO.defines.N : 0) === q.occl) return
    for (const r of [this.rt, this.b1, this.b2, this.rif]) { r?.depthTexture?.dispose(); r?.dispose() }
    this.w = W; this.h = H; this.rt = this.bers(W, H, q.msaa)
    const o = { minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false }; this.b1 = new T.WebGLRenderTarget(W >> 2, H >> 2, o); this.b2 = new T.WebGLRenderTarget(W >> 2, H >> 2, o)
    this.rif = q.rifl ? this.bers(Math.max(2, Math.round(W * q.rifl)), Math.max(2, Math.round(H * q.rifl)), 0) : null
    const lato = q.latoOmbre, fai = (n: number) => { const r = new T.WebGLRenderTarget(n, n, { minFilter: T.NearestFilter, magFilter: T.NearestFilter }), d = new T.DepthTexture(n, n, T.UnsignedIntType); d.compareFunction = this.rev ? T.GreaterEqualCompare : T.LessEqualCompare; d.minFilter = d.magFilter = T.LinearFilter; r.depthTexture = d; this.R.setRenderTarget(r); this.R.clear(); return r }   // va svuotata subito: partendo di notte nessuno la disegna
    if (q.ombre && !this.omb) this.omb = fai(lato); if (!q.ombre && this.omb) { this.omb.depthTexture?.dispose(); this.omb.dispose(); this.omb = null }
    if (this.omb2 && this.omb2.width !== lato) { this.omb2.depthTexture?.dispose(); this.omb2.dispose(); this.omb2 = null } if (!this.omb2) { this.omb2 = fai(lato); this.n2 = -1 }
    U.tOmb2.value = this.omb2.depthTexture; U.tOmb.value = (this.omb || this.omb2).depthTexture; if (!q.ombre) U.uOmbR.value = 0
    const oq = { minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false }; for (const r of [this.oc1, this.oc2]) r?.dispose(); this.oc1 = q.occl ? new T.WebGLRenderTarget(W >> 1, H >> 1, { ...oq, minFilter: T.NearestFilter, magFilter: T.NearestFilter }) : null; this.oc2 = q.occl ? new T.WebGLRenderTarget(W >> 1, H >> 1, oq) : null
    if (q.occl) { this.mO.defines.N = q.occl; this.mO.needsUpdate = true }
  }
  disegna(m: Mondo, cam: T.PerspectiveCamera, q: Mondo['q'], fuoco: T.Vector3) {
    const R = this.R; R.info.reset(); U.uCam.value.copy(cam.position); cam.updateMatrixWorld()
    this.giro++; U.uDett.value = q.dett
    const alto = cam.position.y - m.suolo(cam.position.x, cam.position.z), dir = new T.Vector3(); cam.getWorldDirection(dir); dir.y = 0; dir.normalize()
    // ---- ombre: la larga si rifa' solo quando ci si sposta o arriva un tassello nuovo, la fine a ogni fotogramma
    if (alto < 90 && U.uNotte.value < .85) {
      const c2 = cam.position.clone(); c2.y -= Math.min(alto, 90) - 6; const r2 = q.ombre2
      if (this.n2 !== m.pronti || this.c2.distanceTo(c2) > r2 * .13 || U.uOmb2R.value !== r2) { this.ombra(m, this.omb2!, c2, r2, U.uOmb2M.value, false); this.c2.copy(c2); this.n2 = m.pronti; U.uOmb2R.value = r2 }
      if (this.omb && q.ombre && alto < q.ombre) { const f = cam.position.clone().addScaledVector(dir, q.ombre * .74); f.y = m.quota(f.x, f.z) + 3; this.ombra(m, this.omb, f, q.ombre, U.uOmbM.value, true); U.uOmbR.value = q.ombre } else U.uOmbR.value = 0
    } else { U.uOmbR.value = 0; U.uOmb2R.value = 0 }
    U.uOmbB.value = this.rev ? .00012 : -.00012; void fuoco
    // ---- riflesso
    const ac = m.acqua, um = (ac.material as T.RawShaderMaterial).uniforms, Y = 41.6; um.uRifOn.value = 0
    if (this.rif && q.rifl < .45 && this.giro % 2 && this.rifOk) um.uRifOn.value = this.vicinoAcqua(cam) ? 1 : 0                  // fuori dalla qualita' alta: riflesso rifatto un fotogramma si' e uno no
    else if (this.rif && this.vicinoAcqua(cam)) { this.rifOk = true
      const c = this.camR; c.copy(cam as any); const p = cam.position, d = new T.Vector3(); cam.getWorldDirection(d); const u = new T.Vector3(0, 1, 0).applyQuaternion(cam.quaternion)
      c.position.set(p.x, 2 * Y - p.y, p.z); c.up.set(u.x, -u.y, u.z).multiplyScalar(-1); d.y *= -1; c.up.set(-u.x, u.y, -u.z); c.lookAt(c.position.clone().add(d)); c.projectionMatrix.copy(cam.projectionMatrix); c.updateMatrixWorld()
      const via: T.Object3D[] = [], arno = (x: T.Object3D) => x.userData.arno ??= this.dArno(x.position.x, -x.position.z);          // nell'acqua si specchia solo cio' che sta lungo il fiume
      for (const x of m.scena.children) if (x.visible && (x === ac || x.userData.t === 'l' && (Math.hypot(x.position.x - p.x, x.position.z - p.z) > 1500 || arno(x) > 700) || (x.userData.t === 'v' || x.userData.t === 'w') && (Math.hypot(x.position.x - p.x, x.position.z - p.z) > 900 || arno(x) > (x.userData.t === 'v' ? 300 : 420)) || x.userData.noRif)) { x.visible = false; via.push(x) }
      const ric: [T.Mesh, any][] = []; m.scena.traverseVisible(x => { const e = x as T.Mesh, r = e.isMesh && (e.material as any).userData?.rif; if (r) { ric.push([e, e.material]); e.material = r } })
      U.uRiflY.value = Y - .1; U.uCam.value.copy(c.position); this.cielo(m, c); R.setRenderTarget(this.rif); R.clear(); R.render(m.scena, c); U.uRiflY.value = -1e4; U.uCam.value.copy(p); for (const [e, a] of ric) e.material = a; for (const x of via) x.visible = true
      um.tRif.value = this.rif.texture; um.uRifOn.value = 1; um.uRiM.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse)
    }
    this.cielo(m, cam); R.setRenderTarget(this.rt); R.clear(); R.render(m.scena, cam)
    const passa = (mt: T.RawShaderMaterial, su: T.WebGLRenderTarget | null) => { this.quad.material = mt; R.setRenderTarget(su); R.render(this.qs, this.qc) }
    if (this.oc1 && this.oc2) { const O = this.mO.uniforms, w = this.oc1.width, h = this.oc1.height; O.t.value = this.rt.depthTexture; O.p.value.set(1 / w, 1 / h); O.inv.value.copy(cam.projectionMatrixInverse); O.sc.value = cam.projectionMatrix.elements[5] * .5; passa(this.mO, this.oc1); this.mS.uniforms.t.value = this.oc1.texture; this.mS.uniforms.p.value.set(1 / w, 1 / h); passa(this.mS, this.oc2) }
    this.occhio(cam, dir, alto)
    const f = q.bloom ? .08 + .46 * U.uLumi.value : 0
    if (f > 0) { this.quad.material = this.mB; const B = this.mB.uniforms; B.t.value = this.rt.texture; B.s.value = 1; B.p.value.set(1 / this.w, 1 / this.h); R.setRenderTarget(this.b1); R.render(this.qs, this.qc)
      B.s.value = 0; for (const k of [1, 2.6]) { B.t.value = this.b1.texture; B.p.value.set(k * 4 / this.w, 0); R.setRenderTarget(this.b2); R.render(this.qs, this.qc); B.t.value = this.b2.texture; B.p.value.set(0, k * 4 / this.h); R.setRenderTarget(this.b1); R.render(this.qs, this.qc) } }
    this.quad.material = this.mF; const F = this.mF.uniforms; F.t.value = this.rt.texture; F.b.value = this.b1.texture; F.f.value = f; F.oc.value = this.oc2?.texture || null; F.k.value = this.oc2 ? .92 : 0; F.su.value = this.wt > this.w ? 1 : 0; R.setRenderTarget(null); R.render(this.qs, this.qc)
  }
  private ombra(m: Mondo, rt: T.WebGLRenderTarget, f: T.Vector3, r: number, M: T.Matrix4, vivi: boolean) {
    const R = this.R, o = this.camO, s = U.uSole.value as T.Vector3, passo = 2 * r / rt.width; o.left = o.bottom = -r; o.right = o.top = r; o.near = 1; o.far = 520; o.updateProjectionMatrix()
    o.position.copy(f).addScaledVector(s, 260); o.lookAt(f); o.updateMatrixWorld(); const c = f.clone().applyMatrix4(o.matrixWorldInverse); c.x = c.x - Math.round(c.x / passo) * passo; c.y = c.y - Math.round(c.y / passo) * passo; o.position.add(new T.Vector3(c.x, c.y, 0).applyQuaternion(o.quaternion)); o.updateMatrixWorld()
    const vis: [T.Object3D, boolean][] = []; for (const x of m.scena.children) { const u = x.userData; vis.push([x, x.visible]); x.visible = x.visible && (!!u.ombra && (vivi || !u.vivo) || (u.t === 'v' || u.t === 'm' || u.t === 'w') && Math.hypot(x.position.x - f.x, x.position.z - f.z) < r + (u.t === 'w' ? 360 : 190)) }
    this.aggOmbre?.(o); const sc: [T.Mesh, any][] = []; m.scena.traverseVisible(x => { const e = x as T.Mesh; if (e.isMesh) { sc.push([e, e.material]); e.material = e.userData.ombra || m.ombraM } })
    R.setRenderTarget(rt); R.clear(); R.render(m.scena, o); for (const [e, a] of sc) e.material = a; for (const [x, v] of vis) x.visible = v
    M.multiplyMatrices(o.projectionMatrix, o.matrixWorldInverse); M.premultiply(this.rev ? BIAS_R : BIAS)
  }
  private occhio(cam: T.PerspectiveCamera, dir: T.Vector3, alto: number) {
    if (this.giro % 24 === 0 && !this.leggo && alto < 25) {
      const a = U.uArea.value as T.Vector4, x = cam.position.x + dir.x * 9, z = cam.position.z + dir.z * 9; this.mA.uniforms.p.value.set((x - a.x) / a.z, (z + a.y) / a.w); this.quad.material = this.mA; this.R.setRenderTarget(this.ada); this.R.render(this.qs, this.qc)
      const b = new Uint8Array(4); this.leggo = true; this.R.readRenderTargetPixelsAsync(this.ada, 0, 0, 1, 1, b).then(() => { this.leggo = false; this.adaT = 1 + 1.6 * (1 - T.MathUtils.smoothstep(b[0] / 255, .18, .70)) }).catch(() => { this.leggo = false })
    } else if (alto >= 25) this.adaT = 1
    this.adaV += (this.adaT - this.adaV) * .035; U.uAda.value = 1 + (this.adaV - 1) * (1 - .75 * U.uNotte.value)
  }
  occhioSubito() { this.adaV = this.adaT }
  private cielo(m: Mondo, c: T.PerspectiveCamera) { const u = (m.cielo.material as T.RawShaderMaterial).uniforms; u.uInv.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).invert(); u.uZeta.value = this.rev ? 0 : 1 }
  private vicinoAcqua(c: T.PerspectiveCamera) { return c.position.y > 41.7 && this.dArno(c.position.x, -c.position.z) < 330 }
  private dArno(x: number, n: number) {       // asse dell'Arno spezzato: basta sapere se siamo entro qualche centinaio di metri
    const A = [[-1536, 60], [-1000, -190], [-560, -400], [-216, -590], [274, -770], [850, -830], [1792, -920]]; let m = 1e9
    for (let i = 0; i < A.length - 1; i++) { const [ax, an] = A[i], [bx, bn] = A[i + 1], ux = bx - ax, un = bn - an, t = Math.max(0, Math.min(1, ((x - ax) * ux + (n - an) * un) / (ux * ux + un * un))); m = Math.min(m, Math.hypot(x - ax - t * ux, n - an - t * un)) }
    return m
  }
}
