export const VS = /* glsl */`
in vec3 position;in vec4 aN;               // aN: x,z angolo del riquadro, lato, distanza massima del livello
uniform vec4 uRif;out vec3 vP;out vec3 vN;out float vD;
void main(){
  float c=aN.z/16.;vec2 g=position.xy*16.;vec2 p=aN.xy+g*c;
  float d=length(vec3(p-uRif.xy,uRif.z));float t=clamp((d/aN.w-.62)/.32,0.,1.);
  g-=fract(g*.5)*2.*t;p=aN.xy+g*c;
  float h=altezza(p),e=max(c,1.);
  vN=normalize(vec3(altezza(p-vec2(e,0.))-altezza(p+vec2(e,0.)),2.*e,altezza(p-vec2(0.,e))-altezza(p+vec2(0.,e))));
  vP=vec3(p.x,h,p.y);vD=d;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`
export const FS = /* glsl */`
in vec3 vP;in vec3 vN;in float vD;
uniform sampler2D tSuoA,tSuoB,tLonC,tLonL;uniform sampler2DArray tMat,tNor;
vec4 M(float l,vec2 u,vec2 dx,vec2 dy){return textureGrad(tMat,vec3(u,l),dx,dy);}
void main(){
  taglia(vP);
  vec3 N=normalize(vN);vec2 p=vP.xz,dx=dFdx(p),dy=dFdy(p);float b=bordoA(p);float px=max(length(dx),length(dy));
  if(b>0.&&vP.y<56.){float q=textureLod(tAlt,uvA(p),0.).r+49.;if(vP.y>q+.8&&min(min(abs(q-44.22),abs(q-40.)),abs(q-35.22))<.12)discard;}   // da lontano il terreno grezzo non deve coprire l'Arno
  vec3 a;float ru=.95,ao=1.,sp=0.;vec3 em=vec3(0.);
  vec3 lo=lin(texture(tLonC,p/16384.+.5).rgb);float ll=texture(tLonL,p/16384.+.5).r;
  float r1=vn(p*.21),r2=vn(p*.037+7.),rf=vn(p*1.7+3.);
  if(max(abs(p.x),abs(p.y))>8100.)lo=mix(vec3(.105,.125,.06),vec3(.19,.17,.10),vn(p*.0016))*(.75+.5*vn(p*.006));
  lo=mix(lo,vec3(dot(lo,vec3(.3,.6,.1))),.12)*vec3(.60,.64,.52);lo*=.86+.28*r2;lo*=mix(1.,.8+.4*vn(p*.09),smoothstep(30.,4.,px));
  if(b>0.){
    vec2 q=uvA(p);vec4 A=texture(tSuoA,q);vec3 s=(A.rgb*255.-128.)/16.;                  // carreggiata, verde, case
    ivec2 ic=ivec2(q*uArea.zw);vec4 B=texelFetch(tSuoB,ic,0);int id=int(B.r*255.+.5);float an=(B.g*255.-1.)/254.*PI;
    int pst=id&3,pma=(id>>2)&3,gr=(id>>4)&15;
    float w=max(px*.7,.02),strada=smoothstep(-w,w,s.r),verde=smoothstep(-w-.12,w+.12,s.g+(rf-.5)*.35);
    int pt=strada>.5?pst:pma;                              // 1 pietra, 2 asfalto o cemento, 3 ghiaia
    // direzione della posa: lastre di traverso alla strada
    float ca=cos(an),sa=sin(an);vec2 u=vec2(p.x*ca-p.y*sa,p.x*sa+p.y*ca);vec2 dux=vec2(dx.x*ca-dx.y*sa,dx.x*sa+dx.y*ca),duy=vec2(dy.x*ca-dy.y*sa,dy.x*sa+dy.y*ca);
    vec3 n3=vec3(0.,0.,1.);
    if(pt==1){float k=strada>.5?.25:.36;vec4 m=M(4.,u*k,dux*k,duy*k);a=lin(m.rgb)*mix(vec3(1.),vec3(1.08,1.05,1.),1.-strada);a=mix(a,vec3(dot(a,vec3(.33))),.45)*vec3(.60,.595,.58);a*=.80+.3*r1+.14*r2;ru=.60;sp=.35;
      if(px<.03){n3=textureGrad(tNor,vec3(u*k,4.),dux*k,duy*k).xyz*2.-1.;}}
    else if(pt==2){float k=.52;vec4 m=M(5.,p*k,dx*k,dy*k);a=lin(m.rgb);a=mix(a,vec3(.17,.17,.172),.45)*(strada>.5?vec3(.80,.80,.82):vec3(1.25,1.21,1.14));a*=.85+.25*r1;if(px<.03)n3=textureGrad(tNor,vec3(p*k,5.),dx*k,dy*k).xyz*2.-1.;}
    else {float k=.4;a=lin(M(8.,p*k,dx*k,dy*k).rgb)*vec3(1.12,1.04,.88);a*=.85+.3*r1;}
    // cordolo in pietra
    float bo=(1.-smoothstep(.10,.10+w*1.5,abs(s.r+.12)))*(pt==2&&pma==2?.55:1.)*(pst==1&&pma==1?.4:1.);if(s.b<.2&&s.g<.2){a=mix(a,vec3(.26,.25,.23)*(.8+.4*rf),bo*.8);ao*=1.-.35*(1.-smoothstep(.0,.3+w,abs(s.r-.18)));}
    if(verde>.01){vec3 v;float k=.3;
      if(gr==8||gr==9){v=lin(M(8.,p*k,dx*k,dy*k).rgb)*(gr==9?vec3(.75,.68,.6):vec3(.95,.92,.78));if(gr==8)v=mix(v,vec3(.10,.14,.045)*(.6+.8*rf),smoothstep(.42,.62,r1*.6+r2*.6));}
      else if(gr==6)v=vec3(.27,.115,.07)*(.85+.3*r1);
      else{v=lin(M(7.,p*k,dx*k,dy*k).rgb);v=mix(v,vec3(dot(v,vec3(.3,.6,.1))),.28)*.62;v*=mix(vec3(.80,.92,.6),vec3(1.35,1.15,.62),smoothstep(.35,.75,r2*.7+r1*.4)*(gr==1?.55:1.));
        if(gr==3)v=mix(v*.55,lin(M(12.,p*k,dx*k,dy*k).rgb)*.75,.65);if(gr==4)v=mix(v,vec3(.23,.2,.11),.35);if(gr==5){float f=abs(fract(u.y*.4)-.5);v=mix(v,vec3(.2,.155,.09),.55*smoothstep(.1,.25,f));}}
      a=mix(a,v,verde);ru=mix(ru,1.,verde);sp*=1.-verde;}
    float th=p.x>800.?47.4:(p.x>-1000.?44.5:40.8),riva=smoothstep(th,th-.9,vP.y)*(1.-strada);if(riva>0.){vec3 fa=lin(M(8.,p*.4,dx*.4,dy*.4).rgb)*vec3(.36,.36,.27);vec3 er=lin(M(7.,p*.3,dx*.3,dy*.3).rgb)*vec3(.55,.56,.34);a=mix(a,mix(er,fa,smoothstep(th-.9,th-2.6,vP.y+r1*.8)),riva);ru=mix(ru,.9,riva);sp*=1.-riva;}
    float rip=smoothstep(.72,.5,N.y);if(rip>0.&&vP.y<130.){vec3 w3=abs(N);vec2 uw=w3.x>w3.z?p.yx:p;uw.y=vP.y;uw*=.4;vec4 mr=texture(tMat,vec3(uw,vP.y<51.?1.:9.));a=mix(a,lin(mr.rgb)*vec3(.78,.74,.66),rip);verde*=1.-rip;}
    ao*=mix(.62,1.,smoothstep(-.1,1.3,-s.b));                                             // sporco e ombra ai piedi dei muri
    if(px<.03){float sg=1.-verde;vec2 nn=n3.xy*sg*.7;N=normalize(N+vec3(nn.x*ca+nn.y*sa,0.,-nn.x*sa+nn.y*ca));}
    a=mix(lo,a,smoothstep(0.,60.,b));
  }else a=lo;
  vec3 c=illumina(a,N,vP,ru,ao,sp);
  if(b<60.)c+=a*vec3(1.,.62,.3)*ll*uLumi*1.5*smoothstep(60.,0.,b);
  o=vec4(tono(velo(c,vP)),1.);}`
