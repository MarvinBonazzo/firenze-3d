export const VS = /* glsl */`
in vec3 position;in vec4 aN;               // aN: x,z angolo del riquadro, lato, distanza massima del livello
uniform vec4 uRif;out vec3 vP;out vec3 vN;out float vD;
void main(){
  float c=aN.z/16.;vec2 g=position.xy*16.;vec2 p=aN.xy+.5+g*c;          // mezzo metro: i vertici cadono al centro delle celle misurate, cosi uno scalino resta largo un metro solo
  float d=length(vec3(p-uRif.xy,uRif.z));float t=clamp((d/aN.w-.62)/.32,0.,1.);
  g-=fract(g*.5)*2.*t;p=aN.xy+.5+g*c;
  float h=altezza(p),e=max(c,1.);
  vN=normalize(vec3(altezza(p-vec2(e,0.))-altezza(p+vec2(e,0.)),2.*e,altezza(p-vec2(0.,e))-altezza(p+vec2(0.,e))));
  vP=vec3(p.x,h,p.y);vD=d;vec4 v=viewMatrix*vec4(vP,1.);gl_Position=projectionMatrix*v;
  float dv=length(v.xyz),ri=0.;if(h<51.&&dv>20.){float r=2.*e;ri=max(max(abs(altezza(p+vec2(r,0.))-h),abs(altezza(p-vec2(r,0.))-h)),max(abs(altezza(p+vec2(0.,r))-h),abs(altezza(p-vec2(0.,r))-h)));ri=smoothstep(.9,1.8,ri);}      // accanto a un argine
  gl_Position.z=projectionMatrix[2][2]*v.z+projectionMatrix[3][2]/(1.+(clamp(dv*.006-.12,0.,1.1)+ri*clamp(dv*.09-1.,0.,18.))/max(dv,1.));}      // la profondita' arretra di poco con la distanza: il terreno, a maglie larghe, non buca muri e argini`
export const FS = /* glsl */`
in vec3 vP;in vec3 vN;in float vD;
uniform sampler2D tSuoA,tSuoB,tLonC,tLonL,tOrto;uniform sampler2DArray tMat,tNor;
float gCav=1.;
vec3 Nm(float l,vec2 u,vec2 dx,vec2 dy){vec3 q=textureGrad(tNor,vec3(u,l),dx,dy).xyz;vec2 n=q.xy*2.-1.;gCav=q.z;return vec3(n,sqrt(max(1.-dot(n,n),.05)));}
vec4 M(float l,vec2 u,vec2 dx,vec2 dy){return textureGrad(tMat,vec3(u,l),dx,dy);}
void main(){
#ifdef RIFL
  taglia(vP);
#endif
  vec3 N=normalize(vN);vec2 p=vP.xz,dx=dFdx(p),dy=dFdy(p);vec3 Ng=normalize(cross(dFdy(vP),dFdx(vP)));Ng*=sign(Ng.y);if(Ng.y>.985)N=normalize(mix(N,Ng,smoothstep(.02,.12,length(N-Ng))));      // accanto a un salto la normale dei vertici e' storta anche dove il suolo e' piatto: li' vale la pendenza vera
  float b=bordoA(p);float px=max(length(dx),length(dy));
  bool mur=false;const float ALTO=16.;                                                  // dall'alto un buco lascerebbe vedere il cielo: li' si dipinge il muraglione
  if(b>0.&&vP.y<56.){float q=textureLod(tAlt,uvA(p),0.).r+49.;if(vP.y>q+.8&&min(min(abs(q-44.22),abs(q-40.)),abs(q-35.22))<.12){if(uCam.y-vP.y>ALTO)mur=true;else discard;}}   // da lontano il terreno grezzo non deve coprire l'Arno
  if(b>0.&&vP.y<52.&&vP.y>42.){float q=textureLod(tAlt,uvA(p),0.).r+49.;if(q<46.4&&vP.y>q+.25&&length(vP-uCam)>12.){if(uCam.y-vP.y>ALTO)mur=mur||vP.y>q+.8;else discard;}}                    // sotto i muraglioni la rete larga del terreno farebbe dei denti: il muro vero e' dietro
  vec3 a;float ru=.95,ao=1.,sp=0.;vec3 em=vec3(0.);
  vec3 lo=aerea(texture(tLonC,p/16384.+.5).rgb);float ll=texture(tLonL,p/16384.+.5).r;
  float r1=vn(p*.21),r2=vn(p*.037+7.),rf=vn(p*1.7+3.);
  if(max(abs(p.x),abs(p.y))>8100.)lo=mix(vec3(.105,.125,.06),vec3(.19,.17,.10),vn(p*.0016))*(.75+.5*vn(p*.006));
  lo*=mix(1.,.72+.56*vn(p*.23),smoothstep(12.,3.,px));
  if(b>0.){
    vec2 q=uvA(p);vec4 A=texture(tSuoA,q);vec3 s=(A.rgb*255.-128.)/16.;                  // carreggiata, verde, case
    vec2 qt=q*uArea.zw-.5;ivec2 ib=ivec2(floor(qt));vec2 ft=fract(qt);vec4 BB[4];float pe[4];pe[0]=(1.-ft.x)*(1.-ft.y);pe[1]=ft.x*(1.-ft.y);pe[2]=(1.-ft.x)*ft.y;pe[3]=ft.x*ft.y;
    vec4 vs=vec4(0.),vm=vec4(0.);for(int i=0;i<4;i++){BB[i]=texelFetch(tSuoB,ib+ivec2(i&1,i>>1),0);int d=int(BB[i].r*255.+.5);vs[d&3]+=pe[i];vm[(d>>2)&3]+=pe[i];}      // i quattro quadretti vicini votano: il confine fra pietra e asfalto e' una linea, non una scaletta
    int pst=0,pma=0;for(int i=1;i<4;i++){if(vs[i]>vs[pst])pst=i;if(vm[i]>vm[pma])pma=i;}
    ivec2 ic=ivec2(q*uArea.zw);vec4 B=texelFetch(tSuoB,ic,0);int id=int(B.r*255.+.5);if((id&3)!=pst){float me=-1.;for(int i=0;i<4;i++)if((int(BB[i].r*255.+.5)&3)==pst&&pe[i]>me){me=pe[i];B.g=BB[i].g;}}float an=(B.g*255.-1.)/254.*PI;int gr=(id>>4)&15;
    float w=max(px*.7,.02),strada=smoothstep(-w,w,s.r),verde=smoothstep(-w-.10,w+.10,s.g+(rf-.5)*.42+(vn(p*7.)-.5)*.30);
    int pt=strada>.5?pst:pma;                              // 1 pietra, 2 asfalto o cemento, 3 ghiaia
    // direzione della posa: lastre di traverso alla strada
    float ca=cos(an),sa=sin(an);vec2 u=vec2(p.x*ca-p.y*sa,p.x*sa+p.y*ca);vec2 dux=vec2(dx.x*ca-dx.y*sa,dx.x*sa+dx.y*ca),duy=vec2(dy.x*ca-dy.y*sa,dy.x*sa+dy.y*ca);
    vec3 n3=vec3(0.,0.,1.);vec3 oa=aerea(texture(tOrto,q).rgb);oa=mix(oa,vec3(.95,1.05,.60)*dot(oa,vec3(.3,.6,.1)),smoothstep(-.02,.02,max(oa.b-oa.g*.92,oa.r-oa.g*1.35)));      // auto, barche e ombre viola non sono prato
    oa.r=max(oa.r,oa.g*.74);oa.b=min(oa.b,oa.g*.50);                      // ne' lo e' l'acqua bassa: niente erba turchese sulle rive

    float nf=.8;vec2 qn=vec2(1.,0.);                                                  // qn: orientamento della foto, per girare la normale
    if(pt==1){float k=strada>.5?.40:.46;vec4 m=M(4.,u*k,dux*k,duy*k);float bg=M(4.,u*.061+.3,dux*.061,duy*.061).r*2.27;a=lin(m.rgb)*mix(vec3(1.40,1.39,1.35),vec3(1.62,1.58,1.50),1.-strada)*(.35+1.5*m.g);a*=mix(1.,bg,.45)*(.78+.30*r1+.16*r2);
      a*=1.-.18*smoothstep(.62,.80,vn(p*.9+31.))*smoothstep(.4,.7,rf);ru=.52;sp=.42;if(px<.05){n3=Nm(4.,u*k,dux*k,duy*k);sp*=.4+.9*gCav;}qn=vec2(ca,sa);
      vec2 tc=floor(p/17.),tp=(fract(p/17.)-.5)*17.-(h22(tc)-.5)*12.;tp=vec2(tp.x*ca-tp.y*sa,tp.x*sa+tp.y*ca);float td=max(abs(tp.x),abs(tp.y));                                  // tombini in ghisa
      if(px<.05&&strada>.5&&td<.36&&h21(tc+5.)<.55){float gr=step(.5,fract(tp.x*14.))*step(.35,fract(tp.y*14.));a=mix(vec3(.050,.049,.047)*(.8+.7*gr),a*.55,step(.32,td));n3=vec3(0.,0.,1.);sp=.7;ru=.45;}}
    else if(pt==2){float k=.5;vec4 m=M(5.,p*k,dx*k,dy*k);a=lin(m.rgb);a*=(strada>.5?vec3(1.02,1.01,1.02):vec3(1.34,1.30,1.22));a*=(.78+.26*r1+.20*r2);float to=step(.62,vn(floor(p/vec2(5.3,3.1))*7.1))*step(.2,h21(floor(p/vec2(5.3,3.1))));a*=1.-.10*to;vec4 mf=M(5.,p*1.7,dx*1.7,dy*1.7);a*=mix(1.,.45+mf.g*5.2,.7*smoothstep(.05,.008,px));ru=.7;sp=.16;if(px<.03)n3=Nm(5.,p*k,dx*k,dy*k);}
    else {float k=.4;a=lin(M(8.,p*k,dx*k,dy*k).rgb)*vec3(1.05,1.,.92);a*=.80+.3*r1+.1*r2;if(px<.03)n3=Nm(8.,p*k,dx*k,dy*k);}
    if(px<.05)ao*=mix(1.,gCav,.7*(1.-verde)*smoothstep(.05,.015,px));
    // cordolo in pietra
    float bo=(1.-smoothstep(.10,.10+w*1.5,abs(s.r+.12)))*(pt==2&&pma==2?.55:1.)*(pst==1&&pma==1?.4:1.);if(s.b<.2&&s.g<.2){a=mix(a,vec3(.37,.36,.33)*(.75+.5*rf),bo*.85);ao*=1.-.42*(1.-smoothstep(.0,.13+w,abs(s.r-.06)));}
    if(verde>.01){vec3 v;float k=.3;
      if(gr==8||gr==9){v=lin(M(8.,p*k,dx*k,dy*k).rgb)*(gr==9?vec3(.75,.68,.6):vec3(.95,.92,.78));if(gr==8)v=mix(v,vec3(.10,.14,.045)*(.6+.8*rf),smoothstep(.42,.62,r1*.6+r2*.6));}
      else if(gr==6)v=vec3(.27,.115,.07)*(.85+.3*r1);
      else{vec4 mm=M(7.,p*k,dx*k,dy*k),m2=M(7.,p.yx*.11+.4,dx.yx*.11,dy.yx*.11);v=lin(mm.rgb)*(.45+.55*lin(m2.rgb).g*9.);v=mix(v,vec3(dot(v,vec3(.3,.6,.1))),.30)*1.05;v*=mix(vec3(.82,.95,.72),vec3(1.40,1.12,.62),smoothstep(.35,.80,r2*.6+r1*.35+rf*.15)*(gr==1?.6:1.));v=mix(v,oa*(.45+.55*lin(mm.rgb).g*9.)*1.05,.75);if(px<.03){n3=mix(n3,Nm(7.,p*k,dx*k,dy*k),verde);nf=1.;}
        if(gr==3)v=mix(v*.55,lin(M(12.,p*k,dx*k,dy*k).rgb)*.75,.65);if(gr==4)v=mix(v,vec3(.23,.2,.11),.35);if(gr==5){float f=abs(fract(u.y*.4)-.5);v=mix(v,vec3(.2,.155,.09),.55*smoothstep(.1,.25,f));}}
      a=mix(a,v,verde);ru=mix(ru,1.,verde);sp*=1.-verde;}
    float th=(p.x>800.?47.4:(p.x>-1000.?44.5:40.8))+(r1-.5)*.30+(rf-.5)*.20,riva=smoothstep(th+.05,th-.35,vP.y)*(1.-strada);if(riva>0.){vec3 fa=lin(M(8.,p*.4,dx*.4,dy*.4).rgb)*vec3(.36,.36,.27);vec3 er=mix(lin(M(7.,p*.3,dx*.3,dy*.3).rgb)*vec3(.55,.56,.34),oa*(.4+.6*lin(M(7.,p*.3,dx*.3,dy*.3).rgb).g*9.),.8);a=mix(a,mix(er,fa,smoothstep(th-1.0,th-1.9,vP.y+r1*.8+rf*.4)),riva);ru=mix(ru,.9,riva);sp*=1.-riva;}
    float ny=N.y;if(px<.25&&N.y<.97){vec2 e=vec2(1.5,0.);float hx=altezza(p-e.xy)-altezza(p+e.xy),hz=altezza(p-e.yx)-altezza(p+e.yx);ny=3./sqrt(9.+hx*hx+hz*hz);}      // pendenza letta punto per punto: con quella dei vertici il confine fra prato e muro faceva dei denti
    float rip=max(smoothstep(.70,.58,ny+(rf-.5)*.12)*step(vP.y,140.),(1.-verde)*smoothstep(.93,.87,ny)*step(42.5,vP.y));if(mur)rip=1.;if(rip>0.){      // muri a retta e terrazzamenti
     vec3 w3=abs(N);vec2 uw=w3.x>w3.z?p.yx:p;uw.y=vP.y;uw*=.4;vec4 mr=texture(tMat,vec3(uw,vP.y<51.?1.:9.));vec3 am=lin(mr.rgb)*vec3(.78,.76,.71);am=mix(am,vec3(dot(am,vec3(.3,.6,.1))),vP.y<51.?.15:.45);a=mix(a,am,rip);verde*=1.-rip;}
    ao*=mix(.62,1.,smoothstep(-.1,1.3,-s.b));                                             // sporco e ombra ai piedi dei muri
    if(px<.05){vec2 nn=n3.xy*nf*smoothstep(.05,.02,px);nn=pt==1&&verde<.5?vec2(nn.x*ca-nn.y*sa,-nn.x*sa-nn.y*ca):vec2(nn.x,-nn.y);N=normalize(N+vec3(nn.x,0.,nn.y));}
    a=mix(lo,a,smoothstep(0.,60.,b));
  }else a=lo;
  vec3 c=illumina(a,N,vP,ru,ao,sp);
  if(b<60.)c+=a*vec3(1.,.62,.3)*ll*uLumi*1.5*smoothstep(60.,0.,b);
  o=vec4(tono(velo(c,vP)),1.);}`
