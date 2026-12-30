// Un solo materiale per tutta l'architettura: facciate fiorentine, tetti, gronde, monumenti.
export const VS = /* glsl */`
in vec3 position;in vec3 normal;in vec2 uv;in uvec4 aA,aB,aC;
out vec3 vP;out vec3 vN;out vec2 vU;flat out uvec4 vA,vB,vC;
void main(){vP=(modelMatrix*vec4(position,1.)).xyz;vN=normal;vU=uv*.01;vA=aA;vB=aB;vC=aC;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`
export const VS_OMBRA = /* glsl */`
in vec3 position;void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}`
export const FS = /* glsl */`
in vec3 vP;in vec3 vN;in vec2 vU;flat in uvec4 vA,vB,vC;
uniform sampler2DArray tMat,tNor,tFin,tFinM,tFinN;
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
// interno di un negozio visto dal vetro: una stanza finta con scaffali, pavimento e faretti
vec3 stanza(vec2 p,vec3 r,vec2 L,float se,float px){
  float D=2.6+2.2*h11(se);vec3 b=vec3(((r.x>0.?.5:-.5)*L.x-p.x)/(abs(r.x)<.001?.001:r.x),((r.y>0.?L.y:0.)-p.y)/(abs(r.y)<.001?.001:r.y),D/max(r.z,.05));float t=min(abs(b.x),min(abs(b.y),b.z));vec3 q=vec3(p,0.)+r*t;
  vec3 mu=mix(vec3(.62,.52,.38),mix(vec3(.55,.55,.52),vec3(.38,.22,.15),step(.6,h11(se+2.))),step(.4,h11(se+1.)));vec3 c;
  if(t==abs(b.y)){if(r.y>0.){vec2 f=fract(q.xz*vec2(1.1,.9))-.5;c=vec3(.58,.53,.45)+vec3(2.6,2.2,1.6)*smoothstep(.09,.05,length(f));}else c=vec3(.22,.16,.11)*(.8+.4*vn(q.xz*vec2(1.5,9.)));}
  else{vec2 w=(t==b.z?q.xy:q.zy)+vec2(9.,0.);vec2 g=w/vec2(.36+.3*h11(se+4.),.40),i=floor(g),f=fract(g);float r1=h21(i+se*17.),r2=h21(i*1.7+se*5.);c=mu*(.55+.25*(1.-q.y/L.y));
    float sc=smoothstep(.12,.03,px);if(q.y<L.y*.74){c=mix(c,mix(vec3(.62,.30,.18),mix(vec3(.75,.68,.50),mix(vec3(.18,.28,.34),vec3(.30,.36,.18),step(.75,r2)),step(.5,r2)),step(.25,r2))*(.5+.8*r1),sc*step(.22,r1)*step(abs(f.x-.5),.38)*step(f.y,.35+.5*r2)*step(.07,f.y));c*=mix(1.,.45,sc*step(f.y,.07));}}
  return c*(1.15-.55*q.z/D);}
void main(){
#ifdef RIFL
  taglia(vP);
#endif
  int k=int(vA.x);vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;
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
    vec3 col=lin(INT[co&15]);col*=vec3(1.)+(vec3(h11(sm+1.),h11(sm+2.),h11(sm+3.))-.5)*vec3(.18,.16,.13);col=mix(vec3(dot(col,vec3(.3,.6,.1))),col,.78);
    if(k==1)col=mix(col,lin(vec3(.88,.82,.70)),.55);if(k==4)col=mix(col,lin(vec3(.86,.83,.76)),.5);if(k==5)col=mix(col,lin(vec3(.78,.71,.59)),.45)*.93;if(corte)col=mix(col,lin(vec3(.87,.81,.70)),.4);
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
            vec4 mk=textureGrad(tFinM,vec3(t,E),tx,ty),F=textureGrad(tFin,vec3(clamp(t,.002,.998),E),tx,ty);vec3 fc=lin(F.rgb);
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
  }else
#endif
  if(k==16||k==48){                                                          // coppi fotografati: ogni tetto ha eta', sole e licheni suoi
    float kk=.285,vv=h11(sm*1.3+float(vB.w)),v2=h11(sm*.7+float(vB.w)+3.);vec2 q=u*kk+vec2(sm*.37,sm*.11);vec4 m=M(3.,q,dx*kk,dy*kk);float big=vn(u*vec2(.9,.22)+sm),me=vn(vP.xz*.55+sm);
    a=lin(m.rgb);a=mix(a,vec3(dot(a,vec3(.3,.6,.1)))*vec3(1.18,1.,.84),.18+.34*v2);a*=mix(vec3(1.06,.95,.84),vec3(.92,1.,1.02),vv)*(k==48?vec3(1.02,.92,.86):vec3(1.))*1.02;
    a*=(.76+.40*vn(u*vec2(.35,.9)+sm*3.))*(.80+.36*g2)*(.84+.32*h11(float(vB.w)+3.))*(.88+.24*big);
    a=mix(a,lin(vec3(.50,.47,.38))*(.5+.6*m.g),smoothstep(.55,.92,me*.55+big*.30+g2*.25)*(.25+.45*v2));                       // licheni e polvere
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
    if(k==32||k==45){vec4 m=M(6.,u*.25,dx*.25,dy*.25);a=lin(vec3(.88,.85,.78))*pow(m.r*1.25,1.5)*(.84+.22*g1);a*=mix(vec3(1.),vec3(.70,.68,.64),smoothstep(.5,.9,vn(vec2(u.x*1.3,u.y*.2)))*.55);nt=Nm(6.,u*.25,dx*.25,dy*.25);ru=.55;sp=.16;if(k==45&&vB.w>0u){a=lin(vec3(.27,.33,.27))*(.6+.6*g1);sp=.4;ru=.45;}}
    else if(k==33){                                                                // marmi bianchi, verdi e rosa
      vec2 c=vec2(max(float(vA.z)/20.,.4),max(float(vA.w)/20.,.4));vec2 q=u/c,f=abs(fract(q)-.5)*c;vec2 e=c*.5-f;float d=min(e.x,e.y),w=px*.8+.01;
      vec4 m=M(6.,u*.27,dx*.27,dy*.27),mv=M(6.,u.yx*.09+3.,dx.yx*.09,dy.yx*.09);float la=h21(floor(q)+7.);
      // bianco di Carrara ingiallito, verde di Prato, rosa di Maremma: ogni lastra un po' diversa
      vec3 bi=lin(mix(vec3(.90,.87,.80),vec3(.83,.79,.70),la*.7))*pow(m.r*1.25,1.6)*mix(1.,mv.r*1.25,.6),ve=lin(vec3(.23,.27,.245))*(.6+.9*m.r*mv.r)*(.8+.5*la),ro=lin(vec3(.74,.55,.47))*(.55+.55*m.r);
      float mi=min(c.x,c.y),gs=clamp(mi*.040,.018,.085);float b1=smoothstep(gs-w,gs+w,d),b2=smoothstep(gs*2.6-w,gs*2.6+w,d),b3=smoothstep(gs*3.15-w,gs*3.15+w,d);
      a=mix(ve,bi,b1);a=mix(a,(int(floor(q.y)+floor(q.x))&1)==1?ro:ve,b2*(1.-b3)*.85);
      float md=length(f)/mi;if(vC.z==1u)a=mix(a,ve,smoothstep(.02,.0,abs(md-.18)-.03)*smoothstep(.6,.2,px));
      if(VICINO&&px<.03){vec2 jt=abs(fract(u/vec2(1.35,.72)+vec2(floor(u.y/.72)*.5,0.))-.5)*vec2(1.35,.72);float gi=min(.675-jt.x,.36-jt.y);a*=1.-.30*smoothstep(.008+px*.5,.002,gi)*b3;                    // giunti fra le lastre
        nt=Nm(6.,u*.27,dx*.27,dy*.27);vec2 sg=sign(fract(q)-.5);float bo=smoothstep(.010,.0,abs(d-gs));nt.xy+=(e.x<e.y?vec2(sg.x,0.):vec2(0.,sg.y))*bo*.5;ao*=1.-.25*bo;}
      vec3 me=bi*.74+ve*.17+ro*.09;a=mix(a,me,smoothstep(mi*.16,mi*.6,px));
      a*=mix(vec3(1.),vec3(.66,.63,.58),smoothstep(.48,.88,vn(vec2(u.x*1.1+3.,u.y*.16)))*.50+.25*smoothstep(.5,.9,g2));ru=.5;sp=.20;}
    else if(k==34){vec4 m=M(9.,u*.3,dx*.3,dy*.3);a=lin(m.rgb)*vec3(1.02,1.,.96)*(.8+.3*g1);nt=Nm(9.,u*.3,dx*.3,dy*.3);a=mix(a,a*vec3(.7,.8,.55),smoothstep(.6,.9,g2)*.4);}
    else if(k==35){float L=vC.z==1u?2.:1.;float kk=vC.z==1u?.34:.42;vec4 m=M(L,u*kk,dx*kk,dy*kk);a=lin(m.rgb);a=mix(a,vec3(dot(a,vec3(.3,.6,.1))),.20)*vec3(1.02,.98,.90)*(.80+.30*g2)*(.88+.24*g1);a*=mix(vec3(1.),vec3(.62,.60,.57),smoothstep(.5,.92,vn(vec2(u.x*.7,u.y*.13)))*.5);nt=Nm(L,u*kk,dx*kk,dy*kk);}
    else if(k==36){vec4 m=M(13.,u*.3,dx*.3,dy*.3);a=lin(vec3(.58,.57,.53))*m.r*1.85*(.80+.32*g1);nt=Nm(14.,u*.3,dx*.3,dy*.3);nt.xy*=.5;ru=.75;}
    else if(k==37){vec4 m=M(10.,u*.45,dx*.45,dy*.45);a=lin(m.rgb)*vec3(1.05,.95,.85)*(.8+.3*g1);nt=Nm(10.,u*.45,dx*.45,dy*.45);}
    else if(k==38){a=lin(vec3(.66,.50,.27))*(.75+.4*vn(vP.xz*2.3+vP.y*3.));sp=1.;ru=.35;}
    else if(k==39){a=lin(vec3(.52,.56,.55))*(.8+.35*g1);sp=.35;ru=.5;}
    else if(k==40){vec2 L=vec2(vB.xy)/20.;float se=float(vC.w),h1=h11(se+1.),h2=h11(se+7.);bool gr=vB.z==1u;a=vec3(.03,.035,.045);sp=.5;ru=.15;
      if(L.x>.1){float nx=max(1.,floor(L.x/(gr?.75:.62)+.5)),ny=max(1.,floor(L.y/(gr?.9:.72)+.5));vec2 f=abs(fract(u/L*vec2(nx,ny))-.5)*L/vec2(nx,ny);vec2 b=L/vec2(nx,ny)*.5-f;float t=gr?.03:.045,w=px*.7+.004;float te=(1.-smoothstep(t-w,t+w,min(b.x,b.y)))*smoothstep(.30,.06,px);
        vec3 ld=gr?mix(vec3(1.,.50,.20),vec3(.45,.55,1.),step(.62,h21(floor(u/L*vec2(nx,ny))+se))*.55)*.15:vec3(1.,.53,.20)*(h1>.52?.22+.26*h2:.006);
        a=mix(a,lin(gr?vec3(.20,.20,.19):vec3(.42,.33,.24))*.8,te);em+=ld*uLumi*(1.-te*.9);}}
    else if(k==41){a=vec3(.035,.030,.026);ao=.7;}
    else if(k==42){vec4 m=M(0.,u*.3,dx*.3,dy*.3);a=lin(INT[int(vB.w)&15])*.9*mix(1.,m.r*m.r*4.,.6)*(.84+.2*g1);nt=Nm(0.,u*.3,dx*.3,dy*.3);a=mix(a,a*.72,smoothstep(1.6,0.,u.y)*.5);}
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
    else if(k==50){vec4 m=M(5.,u*.33,dx*.33,dy*.33);a=lin(m.rgb)*.8*(.85+.25*g1);}
    else if(k==47){float r=length(u);a=mix(vec3(.75,.72,.65),vec3(.05),smoothstep(.02,.0,abs(r-.9)-.05));em+=a*uLumi*.8;}
    else if(k==49){vec4 m=M(7.,vP.xz*.3,dFdx(vP.xz)*.3,dFdy(vP.xz)*.3);a=lin(m.rgb)*(.8+.4*g1);ru=1.;}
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
