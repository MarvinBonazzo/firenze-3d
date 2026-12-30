import * as T from 'three'
// Uniform condivisi da tutti i materiali: un solo posto dove cambiano giorno, notte e ombre.
export const U: Record<string, { value: any }> = {
  uNotte: { value: 0 }, uLumi: { value: 0 }, uTempo: { value: 0 }, uCam: { value: new T.Vector3() },
  uSole: { value: new T.Vector3(0, 1, 0) }, uSoleC: { value: new T.Vector3() }, uZen: { value: new T.Vector3() }, uOriz: { value: new T.Vector3() }, uBasso: { value: new T.Vector3() },
  uVelo: { value: 1 }, uEspo: { value: 1 }, uArea: { value: new T.Vector4(-1536, 1152, 3328, 3072) },
  tAlt: { value: null }, tMed: { value: null }, tLon: { value: null }, tLuce: { value: null }, tVetr: { value: null }, tSuoA: { value: null }, tSuoB: { value: null }, tLonC: { value: null }, tLonL: { value: null },
  tMat: { value: null }, tNor: { value: null }, tFin: { value: null }, tFinM: { value: null }, tRum: { value: null },
  tOmb: { value: null }, uOmbM: { value: new T.Matrix4() }, uOmbR: { value: 0 }, uOmbB: { value: .00025 }, uOmbC: { value: new T.Vector3() },
  uFaroP: { value: new T.Vector3() }, uFaroD: { value: new T.Vector3(0, 0, 1) }, uFaroI: { value: 0 },
  uRiflY: { value: -1e4 }, uDett: { value: 1 },
}
export const TESTA = /* glsl */`precision highp float;precision highp int;precision highp sampler2DArray;precision highp sampler2DShadow;
#define PI 3.14159265
uniform float uNotte,uLumi,uTempo,uVelo,uEspo,uOmbR,uFaroI,uRiflY,uDett;uniform vec3 uCam,uSole,uSoleC,uZen,uOriz,uBasso,uOmbC,uFaroP,uFaroD;uniform vec4 uArea;
uniform sampler2D tAlt,tMed,tLon,tLuce,tVetr,tRum;
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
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
uniform sampler2DShadow tOmb;uniform mat4 uOmbM;uniform float uOmbB;
vec3 cieloC(vec3 d){float y=max(d.y,0.);float k=pow(1.-y,3.5);vec3 c=mix(uZen,uOriz,k);
  float s=max(dot(d,uSole),0.);c+=uSoleC*(pow(s,6.)*.035+pow(s,48.)*.09)*(1.-.75*uNotte);
  return c;}
vec3 velo(vec3 c,vec3 p){vec3 v=p-uCam;float l=length(v);vec3 d=v/max(l,.001);
  float h=max(uCam.y,p.y)-50.,k=uVelo*mix(1.,.55,clamp(h/400.,0.,1.));float f=1.-exp(-l*k-pow(l*k*.55,2.));
  vec3 o=cieloC(normalize(vec3(d.x,max(d.y,.02),d.z)));return mix(c,o,min(f,.92));}
float ombraS(vec3 p,vec3 N){
  float o=1.;float b=bordoA(p.xz);
  if(b>1.){vec4 t=textureLod(tLuce,uvA(p.xz+N.xz*.9),0.);float g=textureLod(tAlt,uvA(p.xz),0.).r+49.;float s=t.r*t.r*100.+g;
    o=smoothstep(-.35,.45,p.y+N.y*.35+.12-s);o=mix(1.,o,clamp(b/20.,0.,1.));}
  if(uOmbR>0.){vec3 q=p+N*.05-uOmbC;float r=max(length(q.xz),abs(q.y)*.7);if(r<uOmbR){
    vec4 s=uOmbM*vec4(p+N*(.06+.05*(1.-max(dot(N,uSole),0.))),1.);vec3 c=s.xyz;c.z+=uOmbB;float e=1./2048.,v=0.;
    v+=texture(tOmb,vec3(c.xy+vec2(-.6,-.35)*e,c.z));v+=texture(tOmb,vec3(c.xy+vec2(.35,-.6)*e,c.z));v+=texture(tOmb,vec3(c.xy+vec2(.6,.35)*e,c.z));v+=texture(tOmb,vec3(c.xy+vec2(-.35,.6)*e,c.z));
    float w=smoothstep(uOmbR,uOmbR*.8,r);o=mix(o,v*.25,w);}}
  return o;}
// albedo lineare, normale, posizione, rugosita', occlusione propria, riflesso
vec3 illumina(vec3 a,vec3 N,vec3 P,float ru,float ao,float spec){
  vec3 V=normalize(uCam-P);float b=bordoA(P.xz);vec4 t=vec4(0.,.9,0.,0.);float g=P.y,ve=0.;
  if(b>1.){vec2 q=uvA(P.xz+N.xz*1.3);t=textureLod(tLuce,q,0.);g=textureLod(tAlt,uvA(P.xz),0.).r+49.;vec2 vq=textureLod(tVetr,q,0.).rg;ve=vq.r;if(vq.g>0.)g=max(g,40.+vq.g*63.75);}
  float hh=max(P.y-g,0.);if(P.y<g-1.)hh=9.;float cv=mix(t.g,1.,clamp(hh/22.,0.,1.));cv=mix(1.,cv,clamp(b/20.,0.,1.));cv=mix(cv,1.,.06)*ao;
  float nl=max(dot(N,uSole),0.),om=nl>0.?ombraS(P,N):0.;
  vec3 zz=uZen*1.12+uOriz*.32;zz=mix(zz,vec3(dot(zz,vec3(.3,.5,.2)))*vec3(1.02,1.,.98),.42*(1.-uNotte));vec3 am=mix(uBasso,zz,N.y*.5+.5)*mix(cv*.62+.44,cv*.80+.20,uNotte);
  // rimbalzo caldo dai muri e dal lastricato al sole
  am+=uSoleC*vec3(1.,.86,.66)*.125*(1.-uNotte)*(.62+.38*cv)*(1.-.35*N.y)*ao;
  vec3 c=a*(uSoleC*nl*om+am);
  if(spec>0.){vec3 H=normalize(V+uSole);float e=exp2(10.*(1.-ru)+1.);c+=uSoleC*om*spec*pow(max(dot(N,H),0.),e)*(e+8.)*.03*nl;
    float fr=spec*pow(1.-max(dot(N,V),0.),4.);c+=cieloC(reflect(-V,N))*fr*cv*(1.-ru);}
  if(uLumi>.001){float L=-log(max(1.-t.b,.004))*.9;L=L/(1.+L*.42);float lg=smoothstep(220.,1200.,length(uCam-P));L*=1.+1.9*lg;float W=-log(max(1.-ve,.004))*1.1;
    float fa=mix(exp(-max(hh-4.2,0.)*mix(.34,.15,lg)),1.,step(.7,N.y)*step(hh,1.5));float up=mix(.85,1.,abs(N.y));
    vec3 lc=vec3(1.,.63,.30)*L*fa*up*1.05+vec3(1.,.72,.42)*W*exp(-hh*.45)*.55;
    if(b<=1.){float z=textureLod(tLon,vec2(0.),0.).r;lc=vec3(0.);}
    c+=a*lc*uLumi*(.55+.45*ao);
    // chiarore diffuso della citta'
    c+=a*vec3(1.,.70,.42)*(.014+.022*lg)*uLumi*cv;}
  if(uFaroI>0.){vec3 f=P-uFaroP;float d=length(f);f/=max(d,.01);float k=smoothstep(.86,.97,dot(f,uFaroD))*uFaroI/(1.+d*d*.035);c+=a*vec3(1.,.93,.8)*k*(.35+.65*max(dot(N,-f),0.));}
  return c;}
vec3 tono(vec3 c){c*=uEspo;                                   // curva filmica morbida: neri aperti, luci che non bruciano
  c=max(c,0.);vec3 x=c*(c*2.43+.05)/(c*(c*2.20+.60)+.14);float l=dot(x,vec3(.2126,.7152,.0722));x=mix(vec3(l),x,1.08);
  return pow(clamp(x,0.,1.),vec3(1./2.2));}
vec3 lin(vec3 c){return c*c*(c*.305+.682)+c*.0125;}
void taglia(vec3 p){if(p.y<uRiflY)discard;}
`
export function materiale(vs: string, fs: string, p: T.ShaderMaterialParameters & { u?: any } = {}) {
  const { u, ...r } = p
  return new T.RawShaderMaterial({ glslVersion: T.GLSL3, uniforms: { ...U, ...(u || {}) },
    vertexShader: TESTA + 'uniform mat4 projectionMatrix,viewMatrix,modelMatrix;\n' + vs, fragmentShader: TESTA + LUCE + 'out vec4 o;\n' + fs, ...r })
}
