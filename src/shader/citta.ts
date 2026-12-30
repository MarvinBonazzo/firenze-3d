import { FACCIATE } from './facciate'
import { MONFOTO } from './monfoto'
// Un solo materiale per tutta l'architettura: facciate fiorentine, tetti, gronde, monumenti.
export const VS = /* glsl */`
in vec3 position;in vec3 normal;in vec2 uv;in uvec4 aA,aB,aC;
out vec3 vP;out vec3 vN;out vec2 vU;flat out uvec4 vA,vB,vC;
void main(){vP=(modelMatrix*vec4(position,1.)).xyz;vN=normal;vU=uv*.01;vA=aA;vB=aB;vC=aC;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`
export const VS_OMBRA = /* glsl */`
in vec3 position;void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}`
export const FS = /* glsl */`
in vec3 vP;in vec3 vN;in vec2 vU;flat in uvec4 vA,vB,vC;
${FACCIATE}
${MONFOTO}
uniform sampler2DArray tMat,tNor,tFin,tFinM,tFinN,tFac,tFacN,tMon;uniform sampler2D tOrto;
const vec3 TIN[12]=vec3[12](vec3(.74,.62,.40),vec3(.48,.09,.08),vec3(.90,.85,.72),vec3(.16,.27,.20),vec3(.62,.74,.80),vec3(.33,.22,.14),vec3(.72,.38,.28),vec3(.80,.74,.62),vec3(.68,.58,.43),vec3(.30,.36,.30),vec3(.86,.83,.76),vec3(.55,.50,.46));      // tinte dei modelli: ocra dell'arcone, rosso, crema, verde, celeste, legno, marmo rosso, giallo di Siena
const vec3 INT[16]=vec3[16](vec3(.87,.77,.57),vec3(.89,.81,.64),vec3(.83,.70,.49),vec3(.91,.86,.74),vec3(.85,.75,.58),vec3(.80,.67,.49),vec3(.90,.87,.79),vec3(.82,.78,.69),vec3(.88,.75,.53),vec3(.78,.74,.66),vec3(.88,.79,.68),vec3(.84,.71,.53),vec3(.92,.89,.82),vec3(.80,.66,.55),vec3(.85,.81,.73),vec3(.89,.76,.52));
// varianti: TIPO 0 case, 1 monumenti e ponti; LONTANO senza grana ne' rilievo (da piu' di ~150 m non si vedrebbero); LEGGERO per i dispositivi deboli
#if defined(RIFL)||defined(LONTANO)
const bool VICINO=false;
#else
const bool VICINO=true;
#endif
float gCav=1.,gPx=0.;
vec4 M(float l,vec2 u,vec2 dx,vec2 dy){return textureGrad(tMat,vec3(u,l),dx,dy);}
vec3 Nm(float l,vec2 u,vec2 dx,vec2 dy){if(!VICINO||gPx>.12)return vec3(0.,0.,1.);vec3 q=textureGrad(tNor,vec3(u,l),dx,dy).xyz;vec2 n=q.xy*2.-1.;gCav=q.z;return vec3(n,sqrt(max(1.-dot(n,n),.05)));}
float zona(vec2 p,vec2 c,vec2 a,vec2 r){p-=c;vec2 q=abs(vec2(dot(p,a),dot(p,vec2(-a.y,a.x)))/r);return step(max(q.x,q.y),1.);}
// altezza dal muro, in metri, degli elementi di una finestra: davanzali e persiane sporgono, i vetri rientrano
float hF(vec2 t,float e,float l){vec2 q=clamp(t,0.,1.);float h=(textureLod(tFinN,vec3(t,e),l).b-.5)*.64;return q==t?h:0.;}
// i verdi delle foto (persiane, muschio) sono troppo accesi: riportati verso il verde scuro vero
vec3 spegni(vec3 c){float v=c.g-max(c.r,c.b*.92);if(v>0.){float g=dot(c,vec3(.3,.6,.1));c=mix(c,g*vec3(.72,1.0,.78),smoothstep(.0,.06,v)*.80);}return c;}
float hP(vec2 t,float e,float l){return (textureLod(tFacN,vec3(clamp(t,.002,.998),e),l).b-.5)*.64;}
// interno di un negozio visto dal vetro: una stanza finta con scaffali, pavimento e faretti
vec3 stanza(vec2 p,vec3 r,vec2 L,float se,float px){
  float D=2.6+2.2*h11(se);vec3 b=vec3(((r.x>0.?.5:-.5)*L.x-p.x)/(abs(r.x)<.001?.001:r.x),((r.y>0.?L.y:0.)-p.y)/(abs(r.y)<.001?.001:r.y),D/max(r.z,.05));float t=min(abs(b.x),min(abs(b.y),b.z));vec3 q=vec3(p,0.)+r*t;
  vec3 mu=mix(vec3(.62,.52,.38),mix(vec3(.55,.55,.52),vec3(.38,.22,.15),step(.6,h11(se+2.))),step(.4,h11(se+1.)));vec3 c;
  if(t==abs(b.y)){if(r.y>0.){vec2 f=fract(q.xz*vec2(1.1,.9))-.5;c=vec3(.58,.53,.45)+vec3(2.6,2.2,1.6)*smoothstep(.09,.05,length(f));}else c=vec3(.22,.16,.11)*(.8+.4*vn(q.xz*vec2(1.5,9.)));}
  else{vec2 w=(t==b.z?q.xy:q.zy)+vec2(9.,0.);vec2 g=w/vec2(.36+.3*h11(se+4.),.40),i=floor(g),f=fract(g);float r1=h21(i+se*17.),r2=h21(i*1.7+se*5.);c=mu*(.55+.25*(1.-q.y/L.y));
    float sc=smoothstep(.12,.03,px);if(q.y<L.y*.74){c=mix(c,mix(vec3(.62,.30,.18),mix(vec3(.75,.68,.50),mix(vec3(.18,.28,.34),vec3(.30,.36,.18),step(.75,r2)),step(.5,r2)),step(.25,r2))*(.5+.8*r1),sc*step(.22,r1)*step(abs(f.x-.5),.38)*step(f.y,.35+.5*r2)*step(.07,f.y));c*=mix(1.,.45,sc*step(f.y,.07));}}
  return c*(1.15-.55*q.z/D);}
#ifdef NASCE
uniform float uNasce;
#endif
void main(){
#ifdef NASCE
  if(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>uNasce)discard;
#endif
#ifdef RIFL
  taglia(vP);
#endif
  int k=int(vA.x);if(k==16&&(gl_FrontFacing?vN.y:-vN.y)<-.3)k=22;                    // il rovescio di un tetto e' un soffitto, non altre tegole
  vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;
  vec2 u=vU,dx=dFdx(u),dy=dFdy(u);float px=max(length(dx),length(dy)),sm=float(vA.y),dist=length(uCam-vP);gPx=px;
  float vic=VICINO?smoothstep(.16,.08,gPx):0.;                                                  // da lontano la grana non si vede: niente letture inutili
  vec3 a=vec3(.5),em=vec3(0.),nt=vec3(0.,0.,1.);float ru=.92,ao=1.,sp=0.,flood=0.,hf=20.,rn=.8;
  float g1=vn(vP.xz*.35+vP.y*.21),g2=vn(vP.xz*.07+vP.y*.05+11.);
  // base tangente
  vec3 Tg=abs(N.y)>.93?vec3(1.,0.,0.):normalize(vec3(N.z,0.,-N.x));vec3 Bt=cross(N,Tg);if(abs(N.y)<=.93&&Bt.y<0.)Bt=-Bt;
#if TIPO==0
  if(k<=6){
    float bw=max(float(vA.z)/20.,.5),hp=max(float(vA.w)/40.,1.),h0=float(vB.z)/30.;int nb=int(vB.x),nf=int(vB.y),co=int(vB.w),fl=int(vC.w);bool corte=(fl&1)==1;
    float s=u.x,y=u.y,ht=h0+hp*float(max(nf-1,0)),eta=h11(sm+60.);vec3 sl=vec3(dot(uSole,Tg),dot(uSole,Bt),max(dot(uSole,N),.12));
    // facciate fotografate: ogni palazzo prende una casa vera di via dei Servi, campata per campata e piano per piano
    int Lf=int(h11(sm+17.)*float(NFAC));if(k==1){int q=int(h11(sm+17.)*6.);Lf=q==0?5:(q==1?4:(q==2?8:(q==3?11:(q==4?0:1))));}
    int fvv=fl>>1;bool vero=fvv>0;if(vero)Lf=NFAC+fvv-1;
    float bfo=s/bw;int ibo=clamp(int(floor(bfo)),0,max(nb-1,0)),fo=y<h0?0:min(1+int(floor((y-h0)/hp)),nf-1);bool diFoto=(k==0||k==1||k==3)&&nb>0;
    vec3 Tf=lin(INT[co&15])*(vec3(1.)+(vec3(h11(sm+1.),h11(sm+2.),h11(sm+3.))-.5)*vec3(.16,.12,.14))/mFac[Lf];Tf/=dot(Tf,vec3(.3,.6,.1));Tf=mix(vec3(1.),Tf,.5)*(.80+.34*h11(sm+8.));if(vero)Tf=vec3(1.);
    bool foto=diFoto&&y<ht&&y>-.05&&s>-.02&&s<bw*float(nb)+.02&&!(fo==0&&corte);
    bool bot=foto&&fo==0&&((int(vC.x)|(int(vC.y)<<8))>>(ibo&15)&1)==1;ivec2 bn=lNeg[int(h21(vec2(float(ibo)*3.7,sm))*float(NNEG))%NNEG];if(bot){Tf*=mFac[Lf]/mFac[bn.x];Lf=bn.x;}      // dove c'e' un negozio vero la campata prende una vetrina fotografata
    if(foto){
      int nbp=nFac[Lf].x,nfp=nFac[Lf].y;bool mi;int bp;if(nb<=nbp){mi=h11(sm+6.)<.5;bp=mi?nbp-1-ibo:ibo;}else{int j=(ibo+int(h11(sm+5.)*float(2*nbp)))%(2*nbp);mi=j>=nbp;bp=mi?2*nbp-1-j:j;}if(vero){mi=false;bp=ibo%nbp;}if(bot){bp=bn.y;mi=h21(vec2(sm,float(ibo)))<.5;}
      int fp=fo==0?0:(fo==nf-1?nfp-1:1+(fo-1)%max(nfp-2,1));float xl=clamp(bfo-float(ibo),0.,1.),fh=fo==0?h0:hp,y0=fo==0?0.:h0+float(fo-1)*hp;if(vero){float r=ht/dFac[Lf].y;fp=0;for(int i=1;i<nfp;i++)if(y>=vFac[Lf*6+i]*r)fp=i;fo=fp;y0=vFac[Lf*6+fp]*r;fh=(vFac[Lf*6+fp+1]-vFac[Lf*6+fp])*r;}if(mi)xl=1.-xl;
      float u0=uFac[Lf*6+bp],u1=uFac[Lf*6+bp+1],v0=vFac[Lf*6+fp],v1=vFac[Lf*6+fp+1];vec2 sg=min(vec2(u1-u0,v1-v0)/vec2(bw,fh),1.15);float lw=bw*sg.x;
      vec2 pm=vec2(clamp(cFac[Lf*5+bp],u0+lw*.5,u1-lw*.5)+(xl-.5)*lw,v0+max(y-y0,0.)*sg.y),D=dFac[Lf];if(mi)sg.x=-sg.x;vec2 kd=vec2(sg.x,-sg.y)/D;float E=float(vero?Lf+NBOT:Lf);
      vec2 t=vec2(pm.x/D.x,1.-pm.y/D.y),tx=dx*kd,ty=dy*kd;vec3 V=normalize(uCam-vP);float hz=0.,la=0.,hs=h21(vec2(float(ibo)+sm*7.,float(fo)*3.+sm));
#ifndef LEGGERO
      if(VICINO&&gPx<.05){
        vec2 z=vec2(textureSize(tFacN,0).xy);float lf=max(0.,.5*log2(max(min(dot(tx*z,tx*z),dot(ty*z,ty*z)),1e-6))+.5);vec2 dv=vec2(dot(V,Tg),dot(V,Bt))/max(dot(V,N),.24)*kd;hz=hP(t,E,lf);
        float lg=max(lf,2.6);          // sporgenza dell'anta intera: le stecche, piu' fini, farebbero un puntinato
        if(gPx<.02){vec2 q=t+dv*.10;if(hP(q,E,lg)>.06){t=q;hz=.10;}else if(hz<-.045){q=t+dv*hz;float h2=hP(q,E,lf);if(h2>-.03)la=1.;t=q;}}
        if(uNotte<.6&&dot(uSole,N)>.02&&alSole(vP,N)){vec2 sd=sl.xy/sl.z*kd;float li=.23-hz;for(int i=1;i<=4;i++){float dz=li*(float(i)-.4)*.25;gOmb*=1.-smoothstep(.0,.03,hP(t+sd*dz,E,max(lf,1.6))-hz-dz-.006);}}
      }
#endif
      vec4 F=textureGrad(tFac,vec3(clamp(t,.001,.999),E),tx,ty);vec3 fc=spegni(lin(F.rgb));float lu=dot(fc,vec3(.3,.6,.1));fc*=mix(vec3(1.),Tf,smoothstep(.03,.20,lu));fc*=.92+.16*vn(vec2(s*.33+sm*3.,y*.4+sm));
      rn=1.;if(VICINO&&px<.05){vec3 q=textureGrad(tFacN,vec3(t,E),tx,ty).xyz;vec2 n=q.xy*2.-1.;if(mi)n.x=-n.x;nt=vec3(n,sqrt(max(1.-dot(n,n),.05)));}
      if(VICINO&&vic>0.){vec4 m=M(0.,u*.55+sm*.13,dx*.55,dy*.55);fc*=mix(1.,clamp(m.r*2.,.45,1.55),.42*vic);vec3 n2=Nm(0.,u*.55+sm*.13,dx*.55,dy*.55);nt.xy+=n2.xy*.45*vic;}
      if(la>.5){fc*=.62;F.a=0.;}
      a=min(fc*1.22,vec3(.86));ao*=.86+.14*smoothstep(0.,1.,y);
      float me=h11(sm+50.)*.36+.24;if(fo==0)me*=.35;float acc=mix(step(hs*.999,me),me,smoothstep(.35,1.1,px/bw)),gl=F.a;vec3 tc=mix(vec3(1.,.50,.17),vec3(1.,.70,.38),h21(vec2(hs*97.,sm)));if(h21(vec2(sm,hs*31.))<.06)tc=vec3(.65,.80,1.);
      if(gl>.02){
        vec2 pw=vec2((pm.x-cFac[Lf*5+bp]),y-y0),pn=floor(pw*vec2(2.2,1.7));vec2 tl=(h22(pn+hs*91.+sm)-.5)*.05+(vec2(vn(pw*2.3+sm),vn(pw.yx*2.1+sm+7.))-.5)*.03;vec3 Ng=normalize(N+Tg*tl.x+Bt*tl.y);
        float cv=.6;if(bordoA(vP.xz)>1.)cv=mix(textureLod(tLuce,uvA(vP.xz+N.xz*1.6),0.).g,1.,clamp(y/30.,0.,1.));float fr=.07+.93*pow(1.-max(dot(V,Ng),0.),5.);vec3 ri=dintorni(reflect(-V,Ng),cv);ri=mix(ri,vec3(dot(ri,vec3(.3,.6,.1))),.45);
        float pie=.72+.28*sin(pw.x*62.+sin(pw.y*2.+hs*9.)*1.5),cu=h11(hs*13.+sm)<.55?smoothstep(.10,.18,abs(pw.x)-.30*h11(hs*41.)):0.;vec3 inn=a*.55*(uZen*.10+uOriz*.10)*4.+lin(vec3(.80,.74,.62))*pie*.30*cu*(uZen*.10+uOriz*.10);
        inn+=tc*acc*(.62+.30*vn(pw*5.+hs*9.))*uLumi*.50*mix(1.,pie*1.1,cu)*(1.+.9*smoothstep(150.,900.,dist))*(.6+.8*h11(hs*77.));a*=1.-gl;em+=(inn*(1.-fr)+ri*fr*(1.-.45*uLumi))*gl;}
      else if(uLumi>0.&&hz<-.02&&fo>0)em+=tc*acc*a*.16*uLumi;
      if(bot&&uLumi>0.){float v=smoothstep(.40,.34,abs(pm.x-cFac[Lf*5+bp])/lw)*smoothstep(3.3,2.9,y)*smoothstep(.25,.6,y);em+=(a*2.2+.035)*v*mix(vec3(1.,.72,.42),vec3(1.,.90,.74),h21(vec2(sm+5.,float(ibo))))*uLumi*(.55+.5*h21(vec2(float(ibo),sm+2.)));}
      ru=.9;
    }else{
    vec3 col=lin(INT[co&15]);if(k==5)col=mix(col,vec3(.62,.50,.33),.45);col*=vec3(1.)+(vec3(h11(sm+1.),h11(sm+2.),h11(sm+3.))-.5)*vec3(.18,.16,.13);col=mix(vec3(dot(col,vec3(.3,.6,.1))),col,.78);
    if(k==1)col=mix(col,lin(vec3(.88,.82,.70)),.55);if(k==4)col=mix(col,lin(vec3(.86,.83,.76)),.5);if(k==5)col=mix(col,lin(vec3(.78,.71,.59)),.45)*.93;if(corte)col=mix(col,lin(vec3(.87,.81,.70)),.4);if(diFoto)col=mFac[Lf]*Tf*1.12;
    // intonaco vero: grana, velature larghe, umidita' in basso, colature, zone scrostate nelle case vecchie
    vec4 m=vec4(.5),mg=vec4(.245,.746,.512,1.);if(VICINO&&vic>0.){m=mix(m,M(0.,u*.4+sm*.13,dx*.4,dy*.4),vic);mg=mix(mg,M(14.,u*.17+vec2(sm*.71,sm*.37),dx*.17,dy*.17),vic);}float big=M(0.,u.yx*.071+sm*.37,dx.yx*.071,dy.yx*.071).r*2.,col1=vn(vec2(s*1.9+sm,y*.22)),col2=vn(vec2(s*.33+sm*3.,y*.4+sm));
    float gr=clamp(m.r*2.,.3,1.7),basso=smoothstep(2.4,0.,y),alto=smoothstep(1.8,0.,ht-y);
    a=col*.86*mix(1.,gr*gr,.62)*mix(1.,big,.55)*(.90+.14*col2+.06*g1);
    a*=mix(vec3(1.),vec3(.80,.77,.74),clamp(smoothstep(.45,.95,mg.b)*(.20+.55*eta)+smoothstep(.55,.95,col1)*(.25+.45*alto)*(.4+.6*eta),0.,1.));
    a=mix(a,a*vec3(.62,.60,.58),smoothstep(.9+col1*1.1,.0,y)*.8);
    float sc=mg.r*smoothstep(.62,.86,eta*.62+basso*.36+alto*.10+big*.16);a=mix(a,lin(vec3(.67,.62,.54))*(.35+.75*mg.g),sc*.9);
    if(VICINO&&px<.03){nt=Nm(0.,u*.4+sm*.13,dx*.4,dy*.4);nt.xy*=.8;if(sc>.02){vec3 n2=Nm(14.,u*.17+vec2(sm*.71,sm*.37),dx*.17,dy*.17);nt=mix(nt,n2,sc);}}
    bool pietra=k==2||(k==6);
    if(k==2){bool ru2=y<h0;float kk=ru2?.30:.36;float L=ru2?2.:1.;m=M(L,u*kk,dx*kk,dy*kk);a=lin(m.rgb);a=mix(a,vec3(dot(a,vec3(.3,.6,.1))),.22)*mix(vec3(1.),vec3(1.08,1.02,.92),h11(sm))*(.82+.30*g2)*mix(1.,big,.3);nt=Nm(L,u*kk,dx*kk,dy*kk);nt.xy*=ru2?1.25:1.;rn=1.;a*=1.-.25*smoothstep(1.2,0.,y);}
    if(k==6){m=M(9.,u*.36,dx*.36,dy*.36);a=lin(m.rgb)*(.80+.30*g2)*mix(1.,big,.3);nt=Nm(9.,u*.36,dx*.36,dy*.36);rn=1.;}
    vec3 ser=lin(vec3(.56,.55,.51))*(.80+.25*g1)*mix(.75,1.2,m.r);                    // pietra serena
    // cornici marcapiano: sporgono, fanno ombra sotto
    if((k==1||k==3)&&!corte){
      float yb=y<h0?h0-y:fract((y-h0)/hp)*hp;if(y>h0)yb=min(yb,hp-yb);float w=.13+px*.4;
      if(nf>1&&y<h0+hp*float(nf-1)+.3){float my=y<h0+.4?y-h0:mod(y-h0+hp*.5,hp)-hp*.5;float ci=smoothstep(w,w-.05-px*.4,abs(yb-.05))*(k==3?.55:.85);a=mix(a,ser*(k==3?1.5:1.),ci);
        float som=smoothstep(-.13-.16*sl.y/sl.z,-.13,my)*step(my,-.12)*smoothstep(.10,.03,px);if(my<-.12)gOmb*=1.-som*.8;ao*=1.-.30*smoothstep(-.5,-.13,my)*step(my,-.12);nt.y+=smoothstep(.04,.0,abs(my-.08))*.9*step(px,.03);}
      if(k==1&&y<1.&&y>-.2){a=mix(a,ser*1.05,.85*smoothstep(1.,.9,y));nt.y+=smoothstep(.05,.0,abs(y-.96))*.8*step(px,.03);}}
    if(k==0&&!corte&&y<.75&&h11(sm+9.)<.55)a=mix(a,ser*1.1,.65);
    // ombra raccolta sotto la gronda e ai piedi del muro
    ao*=1.-.42*exp(-max(ht-y,0.)*1.3)*step(1.5,float(nf));ao*=.72+.28*smoothstep(0.,1.1,y);
    // pluviale in rame accanto allo spigolo
    if(VICINO&&!corte&&k<5&&h11(sm+71.)<.62&&px<.12&&y>.05&&y<ht+.4){float xp=s-(.30+.25*h11(sm+72.)),r=.052;float z=xp/r;float cv=clamp(1.-(abs(xp)-r)/max(px,.004),0.,1.);
      float om=smoothstep(r+.02,r-.01,abs(xp+sl.x/sl.z*.09));gOmb*=1.-om*.75*(1.-cv);ao*=1.-.3*exp(-abs(xp)*14.)*(1.-cv);
      if(cv>0.){float an=smoothstep(.045,.03,abs(fract(y/2.1)-.5)*2.1);a=mix(a,mix(lin(vec3(.40,.30,.23)),lin(vec3(.36,.40,.36)),step(.5,h11(sm+73.)))*(.75+.5*vn(vec2(y*2.,sm)))*(1.-.25*an),cv);nt=mix(nt,vec3(clamp(z,-.92,.92),0.,sqrt(max(1.-z*z,.12))),cv);rn=1.;sp=.25*cv;ru=mix(ru,.5,cv);}}
    if(nb>0&&y>-.05){
      float bf=s/bw;int ib=int(floor(bf));float fx=(bf-float(ib)-.5)*bw;int f=y<h0?0:1+int(floor((y-h0)/hp));float fy=f==0?y:y-h0-float(f-1)*hp;
      if(f<nf&&ib>=0&&ib<nb){
        float hs=h21(vec2(float(ib)+sm*7.,float(f)*3.+sm)),hb=h11(sm+20.);int e=-1;vec2 d=vec2(1.);float ss=.9;bool shop=false,porta=false;
        if(f==0){
          int q=(int(vC.x)|(int(vC.y)<<8))>>(ib&15)&1;porta=int(vC.z)==ib&&!corte;
          if(porta){e=(k==0&&h0<4.2&&hb<.5)?7:6;d=e==7?vec2(1.45,min(2.75,h0-.3)):vec2(min(2.7,bw*.94),min(4.,h0-.25));ss=0.;}
          else if(q==1&&!corte){shop=true;e=(k==1||k==2||hs<.45)?8:9;d=vec2(min(3.1,bw*.95),min(3.5,h0-.2));ss=0.;}
          else if(corte){e=hs<.4?12:-1;d=vec2(1.1,.95);ss=1.7;}
          else if(k==4){e=hs<.35?11:9;d=vec2(min(2.8,bw*.92),min(2.9,h0-.3));ss=0.;}
          else {e=hs<.62?10:(hs<.74?11:-1);d=e==11?vec2(min(2.4,bw*.85),min(2.7,h0-.5)):vec2(1.2,1.5);ss=e==11?0.:1.5;if(k==1||k==2){e=15;d=vec2(1.65,2.3);ss=1.45;}}
        }else{
          bool att=f==nf-1&&nf>2&&hp<3.3;float ch=h21(vec2(float(ib)*1.7+sm,float(f)+sm*.3));
          if(k==0){e=ch<.52?0:(ch<.8?13:1);d=vec2(min(2.15,bw*.86),min(2.05,hp-.75));if(e==1)d.x*=.56;if(att&&hb<.5){e=12;d=vec2(1.15,1.);}}
          else if(k==1){e=hb<.45?2:(ch<.6?0:13);d=e==2?vec2(min(1.9,bw*.6),min(3.,hp-.75)):vec2(min(2.3,bw*.78),min(2.4,hp-.85));if(att){e=12;d=vec2(1.2,1.);}}
          else if(k==2){e=3;d=vec2(min(2.4,bw*.62),min(3.5,hp-.55));}
          else if(k==3){e=hb<.35?14:(ch<.62?0:(ch<.85?13:1));d=e==14?vec2(min(1.8,bw*.6),min(2.6,hp-.6)):vec2(min(2.2,bw*.84),min(2.2,hp-.75));if(e==1)d.x*=.56;}
          else if(k==4){e=4;d=vec2(min(1.9,bw*.66),min(1.65,hp-.9));}
          else if(k==6){e=-1;}
          else {e=ch<.42?12:-1;d=vec2(1.05,1.05);}
          if(corte&&e>=0&&e!=12&&k<2){e=ch<.55?1:(ch<.8?12:-1);d=e==1?vec2(1.15,min(1.9,hp-.9)):vec2(1.,1.);}
          ss=(hp-d.y)*.42;if(e==3)ss=.25;
        }
        if(e>=0){
          float E=float(e);vec2 w=vec2(fx/d.x+.5,(fy-ss)/d.y),mr=vec2(.32)/d;
          if(w.x>-mr.x&&w.x<1.+mr.x&&w.y>-mr.y*1.6&&w.y<1.+mr.y){
            vec2 t=vec2(w.x,1.-w.y),tx=vec2(dx.x/d.x,-dx.y/d.y),ty=vec2(dy.x/d.x,-dy.y/d.y);vec3 V=normalize(uCam-vP);float hz=0.,la=0.;
#ifndef LEGGERO
            float lf=0.;if(VICINO){vec2 z=vec2(textureSize(tFinN,0).xy);lf=max(0.,.5*log2(max(min(dot(tx*z,tx*z),dot(ty*z,ty*z)),1e-6))+.5);}
#endif
#ifndef LEGGERO
            if(VICINO&&gPx<.014){                                                  // profondita' vera: si segue lo sguardo dentro il rilievo
              vec2 vt=vec2(dot(V,Tg),-dot(V,Bt))/max(dot(V,N),.24)/d;float fd=(e==3||e==5||e==6||e==7||e==8)?-.185:-.135;vec2 q=t+vt*.145;float hh=hF(q,E,lf);
              if(hh>.095){t=q;hz=.145;}else{q=t+vt*.05;hh=hF(q,E,lf);if(hh>.028){t=q;hz=.05;}else{hh=hF(t,E,lf);
                if(hh<-.045){q=t+vt*fd;float h2=hF(q,E,lf);if(h2<-.045)t=q;else{t=q;la=1.;}hz=fd;}else hz=0.;}}
            }else if(VICINO&&gPx<.06)hz=hF(t,E,lf);
            if(VICINO&&uNotte<.6&&gPx<.06&&dot(uSole,N)>.02&&alSole(vP,N)){                                  // ombra di cornicioni, davanzali e spallette
              vec2 sd=vec2(sl.x,-sl.y)/sl.z/d;const int ns=4;float li=.21-hz;for(int i=1;i<=ns;i++){float dz=li*(float(i)-.4)/float(ns);gOmb*=1.-smoothstep(.0,.025,hF(t+sd*dz,E,lf)-hz-dz-.004);}}
#endif
            if(t.x>0.&&t.x<1.&&t.y>0.&&t.y<1.){
            vec4 mk=textureGrad(tFinM,vec3(t,E),tx,ty),F=textureGrad(tFin,vec3(clamp(t,.002,.998),E),tx,ty);vec3 fc=spegni(lin(F.rgb));
            if(VICINO&&px<.03&&F.a>.3){vec3 q=textureGrad(tFinN,vec3(t,E),tx,ty).xyz;vec2 n=q.xy*2.-1.;nt=mix(nt,vec3(n,sqrt(max(1.-dot(n,n),.05))),F.a);rn=1.;}
            int si=int(h11(sm+31.)*8.);vec3 ts=si<3?lin(vec3(.27,.34,.29)):(si<5?lin(vec3(.39,.30,.23)):(si==5?lin(vec3(.50,.51,.46)):(si==6?lin(vec3(.36,.43,.38)):lin(vec3(.29,.22,.17)))));
            fc=mix(fc,ts*fc*8.6*(.80+.4*vn(vec2(fx*2.+hs*30.,fy*1.3)))*(.9+.25*eta),mk.g);if(porta)fc*=mix(vec3(1.),vec3(.62,.95,.72),step(.6,h11(sm+40.)));
            if(la>.5){fc=lin(vec3(.62,.58,.51))*(.6+.5*m.r);F.a=1.;mk=vec4(0.,0.,.55,1.);nt=vec3(0.,0.,1.);}                      // spalletta del vano
            a=mix(a,fc,F.a);ao*=mix(1.,mk.b,F.a);
            if(mk.g>.4){sp=.08;ru=.6;}
            // luce accesa
            float me=h11(sm+50.)*.32+.18;float acc=step(hs*.999,shop?.86:(porta?0.:me));float sf=smoothstep(.35,1.1,px/bw);acc=mix(acc,shop?.86:me,sf);
            vec3 tc=mix(vec3(1.,.50,.17),vec3(1.,.70,.38),h21(vec2(hs*97.,sm)));if(h21(vec2(sm,hs*31.))<.06)tc=vec3(.65,.80,1.);
            float gl=mk.r;
            if(gl>.02){                                                             // vetro: ogni lastra e' appena inclinata e specchia un pezzo diverso di cielo e di case
              vec2 pn=floor(t*(shop?vec2(3.,1.):vec2(2.,4.)));vec2 tl=(h22(pn+hs*91.+sm)-.5)*.05+(vec2(vn(vec2(fx,fy)*2.3+sm),vn(vec2(fy,fx)*2.1+sm+7.))-.5)*.030;vec3 Ng=normalize(N+Tg*tl.x+Bt*tl.y);
              float cv=.6;if(bordoA(vP.xz)>1.)cv=mix(textureLod(tLuce,uvA(vP.xz+N.xz*1.6),0.).g,1.,clamp(y/30.,0.,1.));
              float fr=.075+.925*pow(1.-max(dot(V,Ng),0.),5.);vec3 ri=dintorni(reflect(-V,Ng),cv);vec3 inn;float gi=1.-uNotte;
              if(shop){vec3 r=vec3(dot(-V,Tg),dot(-V,Bt),max(dot(V,N),.05));vec3 st=VICINO&&px<.07?stanza(vec2(fx,fy),r,vec2(max(bw,2.4),h0-.1),sm+float(ib)*3.,px):vec3(.42,.34,.25);
                inn=st*mix(vec3(.13,.115,.095),tc*acc*.95,uLumi)*(1.+.9*uLumi*smoothstep(150.,900.,dist));}
              else{float te=h21(vec2(hs*13.,sm+3.));float ap=smoothstep(.10,.16,abs(t.x-.5)-.18*h11(hs*41.)),pie=.72+.28*sin(fx*62.+sin(fy*2.+hs*9.)*1.5);float cu=te<.5?ap:(te<.72?smoothstep(.55,.5,t.y):0.);
                vec3 lum_=uZen*.10+uOriz*.10+uSoleC*.022*gi;inn=mix(vec3(.030,.028,.025),lin(te<.3?vec3(.88,.86,.80):vec3(.80,.74,.62))*pie*.62,cu)*lum_*(cu>.0?1.5:1.);
                float tenda=.5+.5*smoothstep(.0,.8,1.-t.y)+.25*vn(vec2(fx*5.+hs*9.,fy));inn+=tc*acc*tenda*uLumi*.46*mix(1.,pie*1.1,cu)*(1.+.9*smoothstep(150.,900.,dist))*(.6+.8*h11(hs*77.));}
              a*=1.-gl;em+=(inn*(1.-fr)+ri*fr*(1.-.45*uLumi))*gl*mix(mk.b,1.,.5);sp*=1.-gl;}
            if(e==1&&uLumi>0.)em+=tc*acc*F.a*.010*uLumi*(1.4-mk.b);
            }
            // sotto il davanzale: colatura scura lasciata dalla pioggia
            float gi2=w.y<0.?exp(w.y*d.y*1.1)*smoothstep(.52,.40,abs(w.x-.5)):0.;a*=1.-gi2*(.10+.30*eta)*smoothstep(.25,.75,vn(vec2(fx*7.+sm,fy*.6)));
          }
          else if(w.y<0.&&w.x>0.&&w.x<1.&&f>0){float gi2=exp(w.y*d.y*1.1)*smoothstep(.52,.40,abs(w.x-.5));a*=1.-gi2*(.10+.30*eta)*smoothstep(.25,.75,vn(vec2(fx*7.+sm,fy*.6)));}
        }
      }
    }
    if(k==6){float c0=smoothstep(.2,0.,abs(fract(u.y/7.)-.5)*7.-.1);a=mix(a,ser*1.2,c0*.35);}
    }
  }else
#endif
  if(k==16||k==48){                                                          // coppi fotografati: ogni tetto ha eta', sole e licheni suoi
    float kk=.285,vv=h11(sm*1.3+float(vB.w)),v2=h11(sm*.7+float(vB.w)+3.);vec2 q=u*kk+vec2(sm*.37,sm*.11);vec4 m=M(3.,q,dx*kk,dy*kk);float big=vn(u*vec2(.9,.22)+sm),me=vn(vP.xz*.55+sm);
    a=lin(m.rgb);a=mix(a,vec3(dot(a,vec3(.3,.6,.1)))*vec3(1.18,1.,.84),.18+.34*v2);a*=mix(vec3(1.06,.95,.84),vec3(.92,1.,1.02),vv)*(k==48?vec3(1.02,.92,.86):vec3(1.))*1.02;
    a*=(.76+.40*vn(u*vec2(.35,.9)+sm*3.))*(.80+.36*g2)*(.84+.32*h11(float(vB.w)+3.))*(.88+.24*big);
    if(bordoA(vP.xz)>1.){vec3 o=aerea(texture(tOrto,uvA(vP.xz)).rgb);vec3 gx=a/vec3(.22,.125,.082);a=mix(a,o*vec3(.72,.70,.60)*mix(vec3(1.),gx,.62),.80);}                 // il colore vero di quel tetto, dalla foto aerea
    a=mix(a,lin(vec3(.50,.47,.38))*(.5+.6*m.g),smoothstep(.55,.92,me*.55+big*.30+g2*.25)*(.10+.25*v2));                       // licheni e polvere
    ru=.9;rn=1.;nt=Nm(3.,q,dx*kk,dy*kk);float lo=smoothstep(.05,.20,px);nt=normalize(mix(nt,vec3(0.,0.,1.),.45*lo));ao*=mix(1.,.86,lo);gCav=mix(gCav,1.,lo);
    if(px>.05){float ri=fract(u.x*2.4);a*=1.-.16*smoothstep(.30,.12,px)*smoothstep(.25,.5,abs(ri-.5));}
  }else if(k==17){a=mix(vec3(.30,.27,.235),vec3(.33,.20,.14),step(.55,h11(sm+4.)))*(.75+.35*g1+.2*g2);
  }else if(k==18){vec4 m=M(4.,u*.36,dx*.36,dy*.36);a=lin(m.rgb)*vec3(1.05,1.,.92)*(.8+.3*g1);ao=.9;
  }else if(k==19){                                                                 // gronda con travicelli
    vec3 le=lin(vec3(.36,.25,.17));float w=fract(u.x/.42);float t=smoothstep(.3,.24,abs(w-.5)-.02);float lf=smoothstep(.10,.3,px);a=mix(le*2.1,le*.75,mix(t,.45,lf));ao=mix(mix(1.,.6,1.-t),.8,lf);if(vC.x==1u){a=le*.9;ao=1.;}ao*=.8;
  }else if(k==20){a=lin(vec3(.45,.60,.52))*(.7+.5*g1);ru=.55;sp=.3;
  }else if(k==22){vec4 m=M(0.,u*.3,dx*.3,dy*.3);a=lin(vec3(.80,.74,.63))*m.r*1.75*(.8+.3*g1);ao=.75;em+=a*vec3(1.,.66,.36)*uLumi*.5;
#if TIPO==1
  }else{                                                                           // monumenti
    flood=float(vC.x)/255.;hf=max(float(vC.y)*.5,1.);float ti=float(vB.w)/255.;
    if(k==32||k==45){vec4 m=M(6.,u*.25,dx*.25,dy*.25);a=lin(vec3(.88,.85,.78))*pow(m.r*1.25,1.5)*(.84+.22*g1);a*=mix(vec3(1.),vec3(.70,.68,.64),smoothstep(.5,.9,vn(vec2(u.x*1.3,u.y*.2)))*.55);nt=Nm(6.,u*.25,dx*.25,dy*.25);ru=.55;sp=.16;if(k==45&&vB.w>0u){float ril=vn(u*vec2(7.,6.)+sm)*.6+vn(u*vec2(17.,13.))*.4;a=mix(lin(vec3(.15,.14,.12)),lin(vec3(.31,.29,.23)),smoothstep(.25,.75,ril));sp=.35;ru=.45;ao*=.6+.5*ril;}
      if(k==45&&vB.w==3u){vec3 Vw=normalize(uCam-vP);vec2 q=vP.xz*2.2;vec3 Nw=normalize(vec3((vn(q+uTempo*.7)-.5)*.10,1.,(vn(q.yx*1.3-uTempo*.6)-.5)*.10));a=vec3(.045,.075,.068);ao=1.;sp=1.;ru=.12;nt=vec3(0.,0.,1.);em+=dintorni(reflect(-Vw,Nw),1.)*(.04+.90*pow(1.-max(dot(Vw,Nw),0.),4.));}       // acqua delle fontane
      if(k==45&&vB.x>0u){float cv_=clamp(u.x,0.,1.),pi=smoothstep(.12,.80,cv_),ss=vn(vec2(vP.x*2.+vP.z*2.,vP.y*.7)*1.7),s2=vn(vP.xy*9.+vP.zx*5.);nt=vec3(0.,0.,1.);ao*=.35+.65*cv_;      // scansioni: le pieghe trattengono sporco o verderame, le parti esposte sono lavate dalla pioggia
        if(vB.w==0u){a=mix(lin(vec3(.40,.37,.32)),lin(vec3(.78,.75,.69)),pi)*(.86+.20*s2);a*=mix(1.,.72,smoothstep(.55,.9,ss)*(1.-.5*max(vN.y,0.)));ru=.5;sp=.14;}
        else if(vB.w==1u){vec3 br=mix(lin(vec3(.19,.17,.14)),lin(vec3(.30,.27,.21)),pi*s2);float ve=smoothstep(.45,.85,ss*.6+(1.-pi)*.35+max(vN.y,0.)*.25);a=mix(br,lin(vec3(.36,.50,.44)),ve*.75);sp=.45*(1.-ve*.7);ru=mix(.38,.7,ve);}
        else {a=mix(lin(vec3(.40,.37,.31)),lin(vec3(.72,.67,.56)),pi)*(.8+.3*s2);ru=.85;sp=.04;}}}
    else if(k==33){                                                                // marmi bianchi, verdi e rosa
      vec2 c=vec2(max(float(vA.z)/20.,.4),max(float(vA.w)/20.,.4));vec2 q=u/c;
      vec4 m=M(6.,u*.27,dx*.27,dy*.27);float la=h21(floor(q)+7.);
      {vec4 R=rPoli[int(h21(floor(q)+3.)*3.99)];vec2 fr=clamp(fract(q),.004,.996);a=lin(textureGrad(tMon,vec3(R.xy+fr*R.zw,LPOLI),dx/c*R.zw,dy/c*R.zw).rgb)*(.86+.22*la);}      // specchiature vere, dalla foto del Campanile
      if(VICINO&&px<.03){a*=mix(1.,clamp(m.r*1.25,.6,1.4),.5*smoothstep(.03,.008,px));nt=Nm(6.,u*.27,dx*.27,dy*.27);nt.xy*=.6;}
      a*=mix(vec3(1.),vec3(.66,.63,.58),smoothstep(.48,.88,vn(vec2(u.x*1.1+3.,u.y*.16)))*.50+.25*smoothstep(.5,.9,g2));ru=.5;sp=.20;}
    else if(k==34){vec4 m=M(9.,u*.3,dx*.3,dy*.3);a=lin(m.rgb)*vec3(1.02,1.,.96)*(.8+.3*g1);nt=Nm(9.,u*.3,dx*.3,dy*.3);a=mix(a,a*vec3(.7,.8,.55),smoothstep(.6,.9,g2)*.4);}
    else if(k==35&&vC.z==1u){vec2 q=u/vec2(5.4,6.5),s=1.-2.*mod(floor(q),2.),f=clamp(fract(q),.004,.996);f=mix(1.-f,f,step(0.,s));vec2 e=rMuro.zw/vec2(5.4,6.5);a=lin(textureGrad(tMon,vec3(rMuro.xy+f*rMuro.zw,LMURO),dx*e,dy*e).rgb)*(.86+.25*g1);if(VICINO&&px<.03){vec4 m=M(2.,u*.34,dx*.34,dy*.34);a*=mix(1.,clamp(m.r*1.6,.6,1.4),.4*smoothstep(.03,.008,px));nt=Nm(2.,u*.34,dx*.34,dy*.34);nt.xy*=.6;}ru=.85;}      // pietraforte vera, dal fronte sulla piazza
    else if(k==35){float L=vC.z==1u?2.:1.;float kk=vC.z==1u?.34:.42;vec4 m=M(L,u*kk,dx*kk,dy*kk);a=lin(m.rgb);a=mix(a,vec3(dot(a,vec3(.3,.6,.1))),.20)*vec3(1.02,.98,.90)*(.80+.30*g2)*(.88+.24*g1);a*=mix(vec3(1.),vec3(.62,.60,.57),smoothstep(.5,.92,vn(vec2(u.x*.7,u.y*.13)))*.5);nt=Nm(L,u*kk,dx*kk,dy*kk);}
    else if(k==36){vec4 m=M(13.,u*.3,dx*.3,dy*.3);a=lin(vec3(.555,.54,.505))*pow(m.r*1.85,.55)*(.84+.24*g1);nt=Nm(14.,u*.3,dx*.3,dy*.3);nt.xy*=.5;ru=.75;}
    else if(k==37){vec4 m=M(10.,u*.45,dx*.45,dy*.45);a=lin(m.rgb);a=mix(a,vec3(dot(a,vec3(.3,.6,.1)))*vec3(1.12,.98,.84),.38)*(.86+.3*g1);nt=Nm(10.,u*.45,dx*.45,dy*.45);}
    else if(k==38){a=lin(vec3(.66,.50,.27))*(.75+.4*vn(vP.xz*2.3+vP.y*3.));sp=1.;ru=.35;}
    else if(k==39){a=lin(vec3(.52,.56,.55))*(.8+.35*g1);sp=.35;ru=.5;}
    else if(k==40){vec2 L=vec2(vB.xy)/20.;float se=float(vC.w),h1=h11(se+1.),h2=h11(se+7.);bool gr=vB.z==1u;a=vec3(.03,.035,.045);sp=.5;ru=.15;
      if(L.x>.1){float nx=max(1.,floor(L.x/(gr?.75:.62)+.5)),ny=max(1.,floor(L.y/(gr?.9:.72)+.5));vec2 f=abs(fract(u/L*vec2(nx,ny))-.5)*L/vec2(nx,ny);vec2 b=L/vec2(nx,ny)*.5-f;float t=gr?.03:.045,w=px*.7+.004;float te=(1.-smoothstep(t-w,t+w,min(b.x,b.y)))*smoothstep(.30,.06,px);
        vec3 ld=gr?mix(vec3(1.,.50,.20),vec3(.45,.55,1.),step(.62,h21(floor(u/L*vec2(nx,ny))+se))*.55)*.15:vec3(1.,.53,.20)*(h1>.52?.22+.26*h2:.006);
        a=mix(a,lin(gr?vec3(.20,.20,.19):vec3(.42,.33,.24))*.8,te);em+=ld*uLumi*(1.-te*.9);}}
    else if(k==41){a=vec3(.035,.030,.026);ao=.7;}
    else if(k==42){vec4 m=M(0.,u*.3,dx*.3,dy*.3);a=lin(vB.w>=96u?TIN[int(vB.w)-96]:INT[int(vB.w)&15])*.9*mix(1.,m.r*m.r*4.,.6)*(.84+.2*g1);nt=Nm(0.,u*.3,dx*.3,dy*.3);a=mix(a,a*.72,smoothstep(1.6,0.,u.y)*.5);if(vB.w==104u){vec2 q=vec2(u.x/1.25+.5*mod(floor(u.y/.52),2.),u.y/.52),e=min(fract(q),1.-fract(q))*vec2(1.25,.52),fw=fwidth(u)+.006;float g=min(smoothstep(0.,fw.x*1.6,e.x),smoothstep(0.,fw.y*1.6,e.y));a*=mix(.62,1.,mix(g,1.,clamp(fw.y*6.-.1,0.,1.)))*(.86+.28*h11(dot(floor(q),vec2(7.13,3.71))));}}
    else if(k==43){vec4 m=M(11.,u*.6,dx*.6,dy*.6);a=lin(vec3(.40,.28,.19))*m.r*2.;nt=Nm(11.,u*.6,dx*.6,dy*.6);}
    else if(k==44){vec4 m=M(4.,u*.36,dx*.36,dy*.36);a=lin(m.rgb)*vec3(1.1,1.07,1.)*(.85+.25*g1);}
    else if(k==46){                                                                // vetrine degli orafi: velluto, cuscini, collane; qualcuna chiusa dalle madielle di legno
      float bo=floor(u.x/3.1+h11(sm)*3.),h1=h21(vec2(bo,sm));if(h1<.16){vec4 m=M(11.,u*.5,dx*.5,dy*.5);a=lin(vec3(.44,.29,.18))*m.r*2.;nt=Nm(11.,u*.5,dx*.5,dy*.5);rn=1.;float fe=smoothstep(.06,.045,abs(fract(u.y/.95)-.5)*.95);a=mix(a,vec3(.03),fe*.8);em+=a*uLumi*.10;}
      else{vec3 V=normalize(uCam-vP),r=vec3(dot(-V,Tg),dot(-V,Bt),max(dot(V,N),.12));vec2 q=u+r.xy/r.z*.32,g=q/vec2(.36,.46),i=floor(g),f=fract(g)-vec2(.5,.45);float r1=h21(i+bo*7.),w=px*3.+.02;
        vec3 ve=h1<.45?lin(vec3(.40,.10,.12)):(h1<.7?lin(vec3(.12,.20,.17)):lin(vec3(.72,.65,.53)));vec3 cu=lin(h1<.7?vec3(.85,.80,.70):vec3(.30,.12,.14)),au=vec3(.95,.66,.24)*(.6+1.1*pow(h21(floor(q*90.)),3.));vec3 c=ve*(.6+.5*vn(q*3.));
        float r2=h21(i*1.7+bo*3.),gr=.6+.55*r2;vec2 fo=(f-vec2((r2-.5)*.16,(gr-1.)*.30))/gr;cu=mix(cu,ve,.25+.5*h21(i+3.));
        if(r1>.22){float d=r1<.5?max(length((fo-vec2(0.,.10))*vec2(1.35,1.6))-.10,length((fo+vec2(0.,.16))*vec2(1.,1.15))-.02):(r1<.78?length(fo*vec2(1.,1.9)):max(abs(fo.x)*.9,abs(fo.y+.2)*2.4));c=mix(c,cu*(.70+.7*(f.y+.3)),smoothstep(.30,.30-w,d));      // busti, cuscini, vassoi
          float an=r1<.5?smoothstep(.026+w,.012,abs(length((fo-vec2(0.,.06))*vec2(1.,.75))-.17))*step(fo.y,.06):smoothstep(.34,.2,length(fract(fo*vec2(8.,11.))-.5))*step(.35,h21(floor(fo*vec2(8.,11.))+i))*step(d,.24);c=mix(c,au,an*smoothstep(.05,.01,px));}
        c=mix(c,vec3(.32,.30,.27),smoothstep(.02+w*.3,.01,abs(fract(g.y)-.02))*.6);c=mix(c,(ve+cu)*.5+vec3(.05,.03,.005),smoothstep(.03,.09,px));
        float fr=.06+.94*pow(1.-max(dot(V,N),0.),5.);a=vec3(.01);sp=.0;em+=c*mix(vec3(.62,.50,.36),vec3(1.05,.72,.38),uLumi)*(.75+.5*smoothstep(.0,1.,f.y+.5))*(1.-fr)+dintorni(reflect(-V,N),.35)*fr*(1.-.5*uLumi);}}
    else if(k==59){                                                                // botteghe degli orafi, dalle foto vere: u in metri dentro il riquadro, vB = larghezza, altezza e livello
      int lv=int(vB.z);bool dirt=vB.w==1u,pal=!dirt&&lv>=NBOT;vec2 D=dirt?dFac[lv]:(pal?dFac[NFAC+lv-NBOT]:vec2(vB.xy)/20.),t=vec2(u.x/D.x,1.-u.y/D.y);float E=float(lv)+(dirt?0.:float(NFAC));vec4 f=textureGrad(tFac,vec3(clamp(t,.002,.998),E),dx/D*vec2(1.,-1.),dy/D*vec2(1.,-1.));a=spegni(lin(f.rgb))*1.05;
      if(VICINO&&px<.05){vec2 n=textureGrad(tFacN,vec3(clamp(t,.002,.998),E),dx/D,dy/D).xy*2.-1.;nt=vec3(n,sqrt(max(1.-dot(n,n),.05)));vec4 m=M(0.,u*.6,dx*.6,dy*.6);a*=mix(1.,clamp(m.r*2.,.6,1.4),.3*smoothstep(.03,.006,px));}
      if(pal){vec2 ce=floor(vec2(u.x/3.1,u.y/3.4)+.2);float acc=step(h21(ce+floor(vP.zx/6.3)),.45);em+=mix(vec3(1.,.50,.17),vec3(1.,.70,.38),h21(ce+3.))*f.a*acc*.42*uLumi;a*=1.-.5*f.a;}else{em+=a*f.a*mix(.30,1.5,uLumi)*mix(vec3(1.),vec3(1.,.80,.55),uLumi);em+=a*uLumi*.10*vec3(1.,.75,.5);}ru=.6;sp=.10;}
    else if(k>=60){                                                                // fronti fotografati: la foto raddrizzata e' stesa sul modello, che le da' rilievo e ombre
      int j=k-60;const int NM=pMon.length();if(vP.y>qMon[j].z&&j+1<NM&&abs(qMon[min(j+1,NM-1)].y-qMon[j].z)<.01)j++;else if(vP.y<qMon[j].y&&j>0&&abs(qMon[max(j-1,0)].z-qMon[j].y)<.01)j--;vec4 P=pMon[j],Q=qMon[j];vec2 w=vec2(dot(vec2(vP.x,-vP.z)-P.xy,P.zw)/Q.x,1.-(vP.y-Q.y)/(Q.z-Q.y));vec4 f=texture(tMon,vec3(clamp(w,.001,.999),Q.w));a=lin(f.rgb);
      if(VICINO&&px<.03){vec4 m=M(6.,u*.5,dx*.5,dy*.5);a*=mix(1.,clamp(m.r*1.25,.6,1.4),.5*smoothstep(.03,.008,px));nt=Nm(6.,u*.5,dx*.5,dy*.5);nt.xy*=.6;}ru=.7;sp=.08;}
    else if(k==50){vec4 m=M(5.,u*.33,dx*.33,dy*.33);a=lin(m.rgb)*.8*(.85+.25*g1);}
    else if(k==47&&vB.w==1u){a=vec3(.80,.77,.70);ru=.35;sp=.3;em+=vec3(1.,.80,.52)*uLumi*1.25;}
    else if(k==47){float r=length(u);a=mix(vec3(.75,.72,.65),vec3(.05),smoothstep(.02,.0,abs(r-.9)-.05));em+=a*uLumi*.8;}
    else if(k==49){vec4 m=M(7.,vP.xz*.3,dFdx(vP.xz)*.3,dFdy(vP.xz)*.3);a=lin(m.rgb)*(vB.w>0u?.55:.72)*(.72+.5*g1)*mix(vec3(1.),vec3(1.25,1.05,.75),smoothstep(.45,.8,vn(vP.xz*.35))*.6);ru=1.;}
#endif
  }
  if(VICINO&&gPx<.12){float f=smoothstep(.12,.02,px)*rn;vec3 n=normalize(vec3(nt.xy*f,max(nt.z,.2)));N=normalize(Tg*n.x+Bt*n.y*(abs(vN.y)>.93?-1.:1.)+N*n.z);ao*=mix(1.,gCav,.75*smoothstep(.12,.03,px));}
  vec3 c=illumina(a,N,vP,ru,ao,sp)+em;
#if TIPO==0
  if(uLumi>0.&&bordoA(vP.xz)>1.){vec2 q=vP.xz;                                  // corpi delle chiese accesi per intero, come nelle foto notturne vere
    float z=zona(q,vec2(566.,512.),vec2(.880,.475),vec2(66.,24.))+zona(q,vec2(-167.,-196.),vec2(.976,-.216),vec2(48.,26.))*.7+zona(q,vec2(-603.,655.),vec2(.42,-.91),vec2(54.,28.))*.6;if(z>0.&&vP.y>54.){flood=z;hf=26.;}}
#endif
  if(flood>0.&&uLumi>0.&&k!=40&&k!=41){float hh=max(vP.y-(bordoA(vP.xz)>1.?textureLod(tAlt,uvA(vP.xz),0.).r+49.:vP.y),0.);float up=.55+.45*max(-vN.y,0.)+.25*(1.-abs(vN.y));
    c+=a*mix(vec3(1.,.70,.38),vec3(1.,.82,.60),step(.5,h11(sm+3.)))*flood*uLumi*(k==45?.46:1.0)*up*(.30+.80*exp(-hh/hf))*(.8+.4*vn(vec2(vP.x+vP.z,vP.y*.4)*.16))*ao;}
  o=vec4(tono(velo(c,vP)),1.);}`
