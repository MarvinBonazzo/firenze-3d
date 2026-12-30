import * as T from 'three'
// Uniform condivisi da tutti i materiali: un solo posto dove cambiano giorno, notte e ombre.
// tabella di numeri casuali (sempre gli stessi) per il rumore morbido
const casuali = () => { const n = 256, d = new Uint8Array(n * n); let h = 20261230; for (let i = 0; i < d.length; i++) { h = Math.imul(h ^ h >>> 15, h | 1); h ^= h + Math.imul(h ^ h >>> 7, h | 61); h = h + 0x6D2B79F5 | 0; d[i] = (h ^ h >>> 14) >>> 24 } const t = new T.DataTexture(d, n, n, T.RedFormat); t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = t.magFilter = T.LinearFilter; t.needsUpdate = true; return t }
export const U: Record<string, { value: any }> = {
  uNotte: { value: 0 }, uLumi: { value: 0 }, uTempo: { value: 0 }, uCam: { value: new T.Vector3() },
  uSole: { value: new T.Vector3(0, 1, 0) }, uSoleC: { value: new T.Vector3() }, uZen: { value: new T.Vector3() }, uOriz: { value: new T.Vector3() }, uBasso: { value: new T.Vector3() },
  uVelo: { value: 1 }, uEspo: { value: 1 }, uArea: { value: new T.Vector4(-1536, 1152, 3328, 3072) },
  tAlt: { value: null }, tMed: { value: null }, tLon: { value: null }, tLuce: { value: null }, tVetr: { value: null }, tSuoA: { value: null }, tSuoB: { value: null }, tLonC: { value: null }, tLonL: { value: null },
  tCas: { value: casuali() }, tMat: { value: null }, tNor: { value: null }, tFin: { value: null }, tFinM: { value: null }, tFinN: { value: null }, tFac: { value: null }, tFacN: { value: null }, tMon: { value: null }, tOrto: { value: null }, tNuv: { value: null }, tRum: { value: null },
  tOmb: { value: null }, uOmbM: { value: new T.Matrix4() }, uOmbR: { value: 0 }, uOmbB: { value: .00025 }, uOmbC: { value: new T.Vector3() },
  tOmb2: { value: null }, uOmb2M: { value: new T.Matrix4() }, uOmb2R: { value: 0 }, uAda: { value: 1 },
  uFaroP: { value: new T.Vector3() }, uFaroD: { value: new T.Vector3(0, 0, 1) }, uFaroI: { value: 0 },
  uRiflY: { value: -1e4 }, uDett: { value: 1 },
}
export const TESTA = /* glsl */`precision highp float;precision highp int;precision highp sampler2DArray;precision highp sampler2DShadow;
#define PI 3.14159265
uniform float uNotte,uLumi,uTempo,uVelo,uEspo,uOmbR,uOmb2R,uFaroI,uRiflY,uDett,uAda;uniform vec3 uCam,uSole,uSoleC,uZen,uOriz,uBasso,uOmbC,uFaroP,uFaroD;uniform vec4 uArea;
uniform sampler2D tAlt,tMed,tLon,tLuce,tVetr,tRum;
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
uniform sampler2D tCas;
float vn(vec2 p){vec2 i=floor(p),f=p-i;f=f*f*(3.-2.*f);return textureLod(tCas,(i+f+.5)*(1./256.),0.).r;}                 // rumore morbido letto da una tabella: una lettura al posto di quattro calcoli
vec2 uvA(vec2 xz){return vec2((xz.x-uArea.x)/uArea.z,(xz.y+uArea.y)/uArea.w);}
float bordoA(vec2 xz){vec2 a=vec2(xz.x-uArea.x,xz.y+uArea.y),b=uArea.zw-a;return min(min(a.x,a.y),min(b.x,b.y));}
float altezza(vec2 xz){
  float d=bordoA(xz),m=0.;
  if(d<48.){float r=max(abs(xz.x),abs(xz.y));vec2 q=xz/16384.+.5;m=textureLod(tMed,q,0.).r*32.;
    if(r>7300.){float l=textureLod(tLon,xz/49152.+.5,0.).r*32.;m=mix(m,l,smoothstep(7400.,8100.,r));}
    if(d<=0.)return m;}
  float v=textureLod(tAlt,uvA(xz),0.).r+49.;return d<48.?mix(m,v,d/48.):v;}
`
export const LUCE = /* glsl */`
uniform sampler2DShadow tOmb,tOmb2;uniform mat4 uOmbM,uOmb2M;uniform float uOmbB;
float gOmb=1.;                                                                       // ombra propria del rilievo, decisa da chi disegna
vec3 cieloC(vec3 d){float y=max(d.y,0.);float k=pow(1.-y,3.2);vec3 c=mix(uZen,uOriz,k);c=mix(c,uOriz*vec3(1.10,1.05,.99),pow(1.-y,14.)*.55);
  float s=max(dot(d,uSole),0.);c+=uSoleC*(pow(s,5.)*.032+pow(s,40.)*.085)*(1.-.75*uNotte);
  return c;}
vec3 velo(vec3 c,vec3 p){vec3 v=p-uCam;float l=length(v);vec3 d=v/max(l,.001);
  float h=max(uCam.y,p.y)-50.,k=uVelo*mix(1.,.55,clamp(h/400.,0.,1.));float x=l*k;
  vec3 f=1.-exp(-x*vec3(.80,1.,1.30)-x*x*.22);                                         // l'aria vela prima gli azzurri: le colline si fanno celesti
  vec3 o=cieloC(normalize(vec3(d.x,max(d.y,.03),d.z)));return mix(c,o*mix(vec3(.80,.90,1.),vec3(1.),min(x*.6,1.)),min(f,vec3(.93)));}
float pcf(sampler2DShadow t,vec3 c,float e){return .25*(texture(t,vec3(c.xy+vec2(-.7,-.4)*e,c.z))+texture(t,vec3(c.xy+vec2(.4,-.7)*e,c.z))+texture(t,vec3(c.xy+vec2(.7,.4)*e,c.z))+texture(t,vec3(c.xy+vec2(-.4,.7)*e,c.z)));}
// prova veloce: questo punto del muro puo' prendere il sole? (evita calcoli nei vicoli in ombra)
bool alSole(vec3 p,vec3 N){if(bordoA(p.xz)<=20.)return true;float r=textureLod(tLuce,uvA(p.xz+N.xz*1.7),0.).r;return p.y+1.6>r*r*100.+textureLod(tAlt,uvA(p.xz+N.xz*1.7),0.).r+49.;}
float ombraS(vec3 p,vec3 N){
  float r=1.,o=0.;float ob=1.-max(dot(N,uSole),0.);                                     // r: quota ancora da decidere, dalla mappa piu' fine alla piu' larga
  if(uOmbR>0.){vec3 c=(uOmbM*vec4(p+N*(.022+.05*ob),1.)).xyz;float q=max(abs(c.x-.5),abs(c.y-.5));if(q<.5){float w=smoothstep(.5,.42,q);c.z+=uOmbB;o+=pcf(tOmb,c,1./1300.)*w;r-=w;}}
  if(r>0.&&uOmb2R>0.){vec3 c=(uOmb2M*vec4(p+N*(.06+.10*ob),1.)).xyz;float q=max(abs(c.x-.5),abs(c.y-.5));if(q<.5){float w=smoothstep(.5,.44,q)*r;c.z+=uOmbB*1.6;o+=pcf(tOmb2,c,1./1900.)*w;r-=w;}}
  if(r>.001){float s1=1.,b=bordoA(p.xz);
    if(b>1.){vec4 t=textureLod(tLuce,uvA(p.xz+N.xz*1.7),0.);float g=textureLod(tAlt,uvA(p.xz+N.xz*1.7),0.).r+49.;float s=t.r*t.r*100.+g;
      s1=smoothstep(-.35,.45,p.y+N.y*.35+.12+1.3*step(.3,N.y)*smoothstep(3.,6.,p.y-g)-s);s1=mix(1.,s1,clamp(b/20.,0.,1.));}
    o+=s1*r;}
  return o;}
// cio' che si specchia in vetri e marmi lucidi: cielo in alto, case di fronte piu' in basso (cv = cielo visibile)
vec3 dintorni(vec3 R,float cv){float so=mix(.95,.10,cv);vec3 cs=vec3(.60,.50,.37)*(uSoleC*.17+uZen*.22+uOriz*.16)*(.85+.3*vn(R.xz/(abs(R.y)+.6)*1.3))+vec3(1.,.62,.30)*uLumi*.035;
  return mix(cs,cieloC(normalize(vec3(R.x,max(R.y,.03),R.z))),smoothstep(so-.07,so+.07,R.y));}
// albedo lineare, normale, posizione, rugosita', occlusione propria, riflesso
vec3 illumina(vec3 a,vec3 N,vec3 P,float ru,float ao,float spec){
  vec3 V=normalize(uCam-P);float b=bordoA(P.xz);vec4 t=vec4(0.,.9,0.,0.);float g=P.y,ve=0.,rb=.8;
  if(b>1.){vec2 q=uvA(P.xz+N.xz*1.3);t=textureLod(tLuce,q,0.);g=textureLod(tAlt,uvA(P.xz+N.xz*1.7),0.).r+49.;vec3 vq=textureLod(tVetr,q,0.).rgb;ve=vq.r;rb=mix(.8,vq.b,clamp(b/20.,0.,1.));if(vq.g>0.)g=max(g,40.+vq.g*63.75);}
  float hh=max(P.y-g,0.);if(P.y<g-1.)hh=9.;float cv=mix(t.g,1.,clamp(hh/22.,0.,1.));cv=mix(1.,cv,clamp(b/20.,0.,1.));
  float nl=max(dot(N,uSole),0.),om=nl>0.&&gOmb>0.?ombraS(P,N)*gOmb:0.;
  // cielo: piu' chiaro verso il sole e all'orizzonte
  vec3 sh=normalize(vec3(uSole.x,0.,uSole.z));vec3 zz=uZen*.95+uOriz*.40;zz=mix(zz,vec3(dot(zz,vec3(.3,.5,.2)))*vec3(1.04,1.,.95),.50*(1.-uNotte));zz*=1.+.30*dot(N,sh)*(1.-uNotte);
  float cq=mix(cv*(.35+.65*cv),cv*.80+.20,uNotte);vec3 am=mix(uBasso,zz,N.y*.5+.5)*mix(cq*.98+.34,cq,uNotte);
  // il sole rimbalza dal lastricato e dalle facciate di fronte
  am+=uSoleC*vec3(1.,.87,.68)*(1.-uNotte)*rb*(.19-.115*N.y)*mix(1.,.72,clamp(hh/25.,0.,1.));am+=uSoleC*vec3(1.,.90,.76)*(1.-uNotte)*.030;
  vec3 c=a*(uSoleC*nl*om+am*ao);
  if(spec>0.){vec3 H=normalize(V+uSole);float e=exp2(10.*(1.-ru)+1.);c+=uSoleC*om*spec*pow(max(dot(N,H),0.),e)*(e+8.)*.03*nl;
    float fr=spec*(.03+pow(1.-max(dot(N,V),0.),4.));c+=dintorni(reflect(-V,N),cv)*fr*(1.-ru)*ao;}
  if(uLumi>.001){float L=-log(max(1.-t.b,.004))*.9;L=L/(1.+L*.42);float lg=smoothstep(220.,1200.,length(uCam-P));L*=1.+2.7*lg;float W=-log(max(1.-ve,.004))*1.1;
    float fa=mix(exp(-max(hh-4.2,0.)*mix(.34,.15,lg)),1.,step(.7,N.y)*step(hh,1.5));float up=mix(.85,1.,abs(N.y));
    vec3 lc=vec3(1.,.63,.30)*L*fa*up*1.05+vec3(1.,.72,.42)*W*exp(-hh*.45)*.55;
    if(b<=1.)lc=vec3(0.);
    c+=a*lc*uLumi*(.35+.65*ao);
    if(spec>0.)c+=lc*uLumi*spec*(1.-ru)*.10*pow(1.-max(dot(N,V),0.),3.);               // il lastricato lucido riporta la luce dei lampioni
    // chiarore diffuso della citta'
    c+=a*vec3(1.,.70,.42)*(.024+.026*lg)*uLumi*cv*ao;}
  if(uFaroI>0.){vec3 f=P-uFaroP;float d=length(f);f/=max(d,.01);float k=smoothstep(.86,.97,dot(f,uFaroD))*uFaroI/(1.+d*d*.035);c+=a*vec3(1.,.93,.8)*k*(.35+.65*max(dot(N,-f),0.));}
  return c;}
// curva fotografica (AgX): le luci forti sbiancano dolcemente invece di diventare arancioni o gialle
vec3 tono(vec3 c){c*=uEspo*uAda;
  c=max(mat3(.842479,.0423282,.0423756,.0784336,.878468,.0784336,.0792237,.0791661,.879142)*c,1e-6);c=clamp((log2(c)+12.47393)/16.5,0.,1.);
  vec3 q=c*c,p=q*q;c=15.5*p*q-40.14*p*c+31.96*p-6.868*q*c+.4298*q+.1191*c-.00232;
  c=pow(max(c,0.),vec3(mix(1.24,1.14,uNotte)));float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,mix(1.20,1.34,uNotte));
  c=mat3(1.19688,-.0528968,-.0529716,-.0980209,1.15190,-.0980434,-.0990297,-.0989612,1.15107)*c;return clamp(c,0.,1.);}
vec3 lin(vec3 c){return c*c*(c*.305+.682)+c*.0125;}
// colore di un punto della foto aerea (gia' ripulita dalla foschia in 16_ortofoto.py)
vec3 aerea(vec3 c){return lin(c)/2.2;}
void taglia(vec3 p){if(p.y<uRiflY)discard;}
`
/** come materiale(), ma il taglio sotto il pelo dell'acqua esiste solo nella versione per il riflesso: senza "discard" la scheda grafica salta da sola i muri nascosti */
export function materialeCitta(vs: string, fs: string, p: T.ShaderMaterialParameters & { u?: any } = {}) { const m = materiale(vs, fs, p), r = materiale(vs, fs, { ...p, defines: { ...p.defines, RIFL: 1 } }); for (const k in m.uniforms) r.uniforms[k] = m.uniforms[k]; m.userData.rif = r; return m }
export function materiale(vs: string, fs: string, p: T.ShaderMaterialParameters & { u?: any } = {}) {
  const { u, ...r } = p
  return new T.RawShaderMaterial({ glslVersion: T.GLSL3, uniforms: { ...U, ...(u || {}) },
    vertexShader: TESTA + 'uniform mat4 projectionMatrix,viewMatrix,modelMatrix;\n' + vs, fragmentShader: TESTA + LUCE + 'out vec4 o;\n' + fs, ...r })
}
