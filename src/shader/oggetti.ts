// Oggetti a istanze: arredi, veicoli, persone, alberi; piu' sagome lontane degli alberi e aloni dei lampioni.
const POSA = /* glsl */`
in vec3 position;in vec3 normal;in vec4 aC;in vec4 iP;in vec4 iA;in vec4 iB;in vec4 iS;
void gira(inout vec3 p,inout vec3 n,float y0,float z0,float t){float c=cos(t),s=sin(t);vec2 q=p.yz-vec2(y0,z0);p.yz=vec2(q.x*c-q.y*s,q.x*s+q.y*c)+vec2(y0,z0);n.yz=vec2(n.y*c-n.z*s,n.y*s+n.z*c);}
void posa(inout vec3 p,inout vec3 n,int parte){
#ifdef PERSONE
  float A=iS.z,f=iS.w;bool sx=(parte&1)==1;float g=sx?f:f+PI;
  if(A>-.5){float a=min(A,1.7),sw=sin(g)*.52*a;
    if(parte==1||parte==2||parte==3||parte==4){if(parte>2)gira(p,n,.5,0.,max(0.,sin(g-1.25)*.95+.25)*a);gira(p,n,.92,0.,-sw);}
    if(parte>=5){if(parte>6)gira(p,n,1.13,0.,-(.18+.5*a*.6));gira(p,n,1.4,0.,sw*.85+.02);p.x*=1.+.02*a;}
    p.y+=abs(cos(f))*.035*a-.018*a;p.z+=(p.y-.9)*.05*a*step(.9,p.y);
    if(A<.05&&parte<1)p.x+=sin(f*.35)*.012*step(1.,p.y);
  }else if(A>-1.5){                                             // in bici: si china sul manubrio e pedala
    if(parte>=1&&parte<=4){if(parte>2)gira(p,n,.5,0.,1.25+.42*sin(g+.5));gira(p,n,.92,0.,-(1.02+.36*sin(g)));}
    else{if(parte>=5){if(parte>6)gira(p,n,1.13,0.,-.32);gira(p,n,1.4,0.,-.92);}gira(p,n,.92,0.,.36);}
    p.y+=.075;p.z-=.2;
  }else{                                                        // seduto
    if(parte>=1&&parte<=4){if(parte>2)gira(p,n,.5,0.,1.5);gira(p,n,.92,0.,-1.5);}
    else if(parte>=5){if(parte>6)gira(p,n,1.13,0.,-1.1);gira(p,n,1.4,0.,-.45+.12*sin(f*.6+float(parte)));}
    else p.x+=sin(f*.4)*.01*step(1.,p.y);
    p.y-=.43;}
#else
  if(parte==10||parte==11){float R=.34,z=parte==10?-.52:.54,y=R;
#ifdef AUTO
    y=.31;z=(position.z>0.)?AUTOZ1:AUTOZ0;
#endif
    gira(p,n,y,z,iS.w);}
#endif
}
void istanza(out vec3 P,out vec3 N,out int m){
  int c=int(aC.a*255.+.5);m=c>>4;vec3 p=position,n=normal;
#ifndef FOGLIE
  posa(p,n,c&15);
#endif
  p*=vec3(iS.x,iS.y,iS.x);n/=vec3(iS.x,iS.y,iS.x);
#ifndef FOGLIE
  float pt=iB.w;if(pt!=0.){float cp=cos(pt),sp_=sin(pt);p=vec3(p.x,p.y*cp+p.z*sp_,p.z*cp-p.y*sp_);n=vec3(n.x,n.y*cp+n.z*sp_,n.z*cp-n.y*sp_);}
#endif
#ifdef FOGLIE
  float vv=sin(uTempo*1.3+iP.x*.3+iP.z*.21+p.y*.4)*.012+sin(uTempo*2.9+position.x*21.+iP.x)*.006;p.xz+=vec2(vv,vv*.7)*position.y*iS.y;
#endif
  float s=sin(iP.w),o=cos(iP.w);P=vec3(p.x*o+p.z*s,p.y,-p.x*s+p.z*o)+iP.xyz;N=normalize(vec3(n.x*o+n.z*s,n.y,-n.x*s+n.z*o));}
`
export const VS = POSA + /* glsl */`
out vec3 vP;out vec3 vN;out vec3 vC;out vec2 vL;flat out int vM;flat out vec4 vA;flat out vec4 vB;flat out vec2 vI;
void main(){int m;istanza(vP,vN,m);vC=aC.rgb;vM=m;vA=iA;vB=iB;vI=vec2(iS.z,iS.w);vL=vec2(0.);
#ifdef FOGLIE
  int c=int(aC.a*255.+.5);if(m==8)vL=vec2(float(c&1),float((c>>1)&1))+float((c>>2)&3)*2.;
#endif
  gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`
const FOGLIA = /* glsl */`
uniform sampler2DArray tFog;
vec4 foglia(vec2 l){float k=floor(l.x*.5+.001);vec2 q=l-k*2.;float r=k>.5&&k<2.5?2.:1.;vec2 dx=dFdx(q)*r,dy=dFdy(q)*r;q=fract(q*r);vec4 f=textureGrad(tFog,vec3(q.x,1.-q.y,k),vec2(dx.x,-dx.y),vec2(dy.x,-dy.y));vec2 z=(abs(dx)+abs(dy))*512.;float lv=max(0.,log2(max(min(z.x,z.y),1.)));vec2 b=min(q,1.-q);f.a*=(1.+.16*min(lv,3.))*smoothstep(.004,.018+.006*lv,min(b.x,b.y));return f;}   // da lontano le foglie non devono diradarsi`
export const FS = /* glsl */`
in vec3 vP;in vec3 vN;in vec3 vC;in vec2 vL;flat in int vM;flat in vec4 vA;flat in vec4 vB;flat in vec2 vI;uniform vec2 uFade;uniform sampler2DArray tMat;
` + '#ifdef FOGLIE\n' + FOGLIA + '\n#endif\n' + /* glsl */`
void main(){taglia(vP);vec3 N=normalize(vN);float d=length(vP-uCam);
  if(uFade.y>0.){float f=smoothstep(uFade.x,uFade.y,d);if(f>h21(gl_FragCoord.xy)*.98+.01)discard;}
  vec3 c=lin(vC),em=vec3(0.),tras=vec3(0.);float ru=.85,sp=0.,ao=1.;
#ifdef FOGLIE
  if(vM==8){vec4 f=foglia(vL);vec3 V=normalize(uCam-vP);f.a*=smoothstep(.10,.55,abs(dot(V,normalize(cross(dFdx(vP),dFdy(vP))))));if(f.a<.42)discard;float in_=vC.r;c=lin(f.rgb)*vA.rgb*vec3(1.05,1.,.86);c=mix(c,vec3(dot(c,vec3(.3,.6,.1))),.24)*1.0;ao=mix(.30,1.,in_)*clamp(N.y*.25+.82,.5,1.);
    float con=max(dot(-V,uSole),0.);tras=c*vec3(1.05,1.10,.50)*(.10+.50*con*con)*in_;}
  else{if(!gl_FrontFacing)N=-N;vec2 q=vec2(atan(N.x,N.z)*.32,vP.y*.55);vec4 m=texture(tMat,vec3(q,15.));c=lin(m.rgb)*mix(vec3(1.),c/max(dot(c,vec3(.33)),.01),.35)*.85;c=mix(c,vec3(dot(c,vec3(.3,.6,.1))),.45);}
#else
  if(!gl_FrontFacing)N=-N;
  if(vM==1)c*=lin(vA.rgb);else if(vM==2)c*=lin(vB.rgb);
  else if(vM==3){sp=.5;ru=.45;}
  else if(vM==4){vec3 V=normalize(uCam-vP);float fr=.06+.94*pow(1.-max(dot(V,N),0.),4.);vec3 R=reflect(-V,N);c=vec3(.012,.015,.018);em+=cieloC(normalize(vec3(R.x,abs(R.y)+.1,R.z)))*fr*.7*(1.-.6*uLumi);
#ifdef TRAM
    em+=vec3(.9,.88,.75)*uLumi*.35;
#endif
  }
  else if(vM==5){em+=vec3(1.,.66,.32)*uLumi*1.25;c*=.75;sp=.3;}
  else if(vM==6){em+=vec3(.9,.03,.01)*uLumi*step(.001,abs(vI.x))*.9;}
  else if(vM==7){em+=vec3(1.,.93,.78)*uLumi*step(.001,abs(vI.x))*1.6;sp=.4;}
  else if(vM==9){
#ifdef PERSONE
    float t=h11(vA.w*77.);c=mix(vec3(.62,.38,.26),vec3(.30,.16,.09),t*t);
#else
    sp=.9;ru=.30;vec3 V=normalize(uCam-vP);c=vec3(1.,.56,.13);em+=c*dintorni(reflect(-V,N),.55)*1.15+c*uLumi*.13*(.4+.6*max(dot(N,V),0.));c*=.16;
#endif
  }
#ifdef VERNICE
  if(vM==1){sp=.55;ru=.25;}
#endif
#endif
  vec3 L=illumina(c,N,vP,ru,ao,sp)+em;
#ifdef VERNICE
  if(vM==1||vM==4){vec3 V=normalize(uCam-vP);float b=pow(1.-max(dot(N,V),0.),4.);L+=dintorni(reflect(-V,N),.6)*(vM==4?.10+.75*b:.045+.55*b);}      // lucido della carrozzeria e dei vetri
#endif
if(tras.g>0.)L+=tras*uSoleC*ombraS(vP+uSole*.25,uSole);
#ifdef STICK
  {vec3 V=normalize(uCam-vP);float b=pow(1.-max(dot(N,V),0.),2.5);L+=dintorni(reflect(-V,N),.7)*(.05+.30*b)+vec3(1.,.72,.42)*uLumi*b*.10;}      // un filo di luce sul bordo: si distingue anche di notte
#endif
  o=vec4(tono(velo(L,vP)),1.);}`
export const VS_OMB = `precision highp float;precision highp int;
#define PI 3.14159265
uniform mat4 projectionMatrix,viewMatrix;uniform float uTempo;out vec2 vL;` + POSA + /* glsl */`
void main(){int m;vec3 P,N;istanza(P,N,m);vL=vec2(-1.);
#ifdef FOGLIE
  int c=int(aC.a*255.+.5);if(m==8)vL=vec2(float(c&1),float((c>>1)&1))+float((c>>2)&3)*2.;
#endif
  gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}`
export const FS_OMB = 'precision highp float;precision highp sampler2DArray;in vec2 vL;out vec4 o;\n#ifdef FOGLIE\n' + FOGLIA + '\n#endif\n' + 'void main(){\n#ifdef FOGLIE\nif(vL.x>=0.&&foglia(vL).a<.42)discard;\n#endif\no=vec4(1.);}'

// ---- sagome: un solo rettangolo per albero, colore e normali presi dal modello vero
export const VS_SAG = /* glsl */`
in vec3 position;in vec4 iP;in vec4 iA;uniform float uVic;out vec3 vP;out vec2 vU;flat out vec3 vD;flat out vec3 vT;flat out float vK;
void main(){vec3 b=iP.xyz;vec2 v=uCam.xz-b.xz;float l=length(v);float d=length(vec3(v,uCam.y-b.y-iP.w*.5));vec2 f=v/max(l,.01);vec2 r=vec2(f.y,-f.x);
  float s=iP.w;if(iA.w<uVic)s*=step(uVic-9.,d);float q=position.x*1.1;if(fract(iA.x*7.)>.5)q=-q;
  vP=b+vec3(r.x*q*s*iA.z,position.y*1.1*s-.02*s,r.y*q*s*iA.z);vU=vec2(position.x+.5,position.y);vK=iA.y;vD=vec3(d,iA.x,iA.w);vT=vec3(f.x,0.,f.y);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`
export const FS_SAG = /* glsl */`
in vec3 vP;in vec2 vU;flat in vec3 vD;flat in vec3 vT;flat in float vK;uniform sampler2D tSagC,tSagN;uniform float uVic;
void main(){taglia(vP);vec2 q=vec2((vK+clamp(vU.x,.01,.99))/8.,vU.y);vec4 c=texture(tSagC,q);float a=c.a,w=fwidth(a);if(a<mix(.42,.28,smoothstep(150.,900.,vD.x)))discard;
  if(vD.z<uVic){float f=smoothstep(uVic-9.,uVic,vD.x);if(f<h21(gl_FragCoord.xy)*.98+.01)discard;}
  vec3 n=texture(tSagN,q).rgb*2.-1.;vec3 R=vec3(vT.z,0.,-vT.x);vec3 N=normalize(R*n.x+vec3(0.,1.,0.)*n.y+vT*max(n.z,.05));
  vec3 al=lin(c.rgb/max(c.a,.2));al=mix(al,vec3(dot(al,vec3(.3,.6,.1))),.22)*1.02;al*=vec3(.86+.3*h11(vD.y*31.),.88+.24*h11(vD.y*57.),.84+.2*h11(vD.y*13.));
  float con=max(dot(normalize(vP-uCam),uSole),0.);o=vec4(tono(velo(illumina(al,N,vP,.95,.86,0.)+al*vec3(1.05,1.1,.5)*uSoleC*(.05+.20*con*con),vP)),1.);}`
export const FS_CATT = /* glsl */`in vec3 vP;in vec3 vN;in vec3 vC;in vec2 vL;flat in int vM;flat in vec4 vA;flat in vec4 vB;flat in vec2 vI;uniform float uModo;
` + FOGLIA + /* glsl */`
void main(){vec3 c=vC;if(vM==8){vec4 f=foglia(vL);if(f.a<.42)discard;c=f.rgb*mix(.62,1.04,vC.r);}vec3 N=normalize(vN);o=uModo>.5?vec4(N*.5+.5,1.):vec4(c,1.);}`
// ---- aloni
export const VS_ALO = /* glsl */`in vec3 position;in vec4 iK;uniform float uPx;out vec3 vC;out float vF;out vec3 vP;
void main(){vP=position;float d=length(uCam-position);vec4 q=projectionMatrix*viewMatrix*vec4(position,1.);float s=iK.w*uPx/max(d,1.);
  vF=min(s/2.2,1.);vF*=vF;vF=max(vF,mix(0.,.95,smoothstep(150.,700.,d))*mix(1.,.6,smoothstep(1800.,7500.,d)));vF*=mix(1.,.62,smoothstep(20.,4.,d));gl_PointSize=clamp(s,mix(1.8,3.3,smoothstep(300.,900.,d))*uPx/900.*mix(1.,.8,smoothstep(2500.,7000.,d)),150.);vC=iK.rgb*mix(vec3(1.),vec3(.34,.27,.20),smoothstep(1500.,3800.,d));if(uLumi<.01)q=vec4(2.,2.,2.,1.);gl_Position=q;}`
export const FS_ALO = /* glsl */`in vec3 vC;in float vF;in vec3 vP;void main(){taglia(vP);vec2 q=gl_PointCoord*2.-1.;float r=dot(q,q);if(r>1.)discard;float a=pow(1.-r,3.)*.42+exp(-r*26.)*.9;o=vec4(vC*a*vF*uLumi,1.);}`
// ---- insegne e binari
export const VS_INS = /* glsl */`in vec3 position;in vec4 iP;in vec4 iA;out vec3 vP;out vec2 vU;out vec3 vN;flat out float vS;
void main(){float s=sin(iP.w),c=cos(iP.w);vec3 p=vec3(position.x*iA.x,position.y*iA.y,position.z);vP=iP.xyz+vec3(p.x*c+p.z*s,p.y,-p.x*s+p.z*c);vN=vec3(s,0.,c);vec2 k=vec2(mod(iA.z,4.),floor(iA.z/4.));vU=(k+vec2(position.x+.5,.5-position.y))/vec2(4.,32.);vS=iA.w;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`
export const FS_INS = /* glsl */`in vec3 vP;in vec2 vU;in vec3 vN;flat in float vS;uniform sampler2D tIns;
void main(){taglia(vP);vec4 t=texture(tIns,vU);vec3 a=lin(t.rgb);float ch=smoothstep(.35,.8,max(t.r,max(t.g,t.b)));o=vec4(tono(velo(illumina(a,normalize(vN),vP,.7,1.,.1)+a*uLumi*(.25+ch*.9),vP)),1.);}`
export const VS_BIN = /* glsl */`in vec3 position;out vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`
export const FS_BIN = /* glsl */`in vec3 vP;void main(){taglia(vP);o=vec4(tono(velo(illumina(vec3(.10,.10,.105),vec3(0.,1.,0.),vP,.35,1.,.8),vP)),1.);}`
