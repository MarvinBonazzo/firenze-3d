// Un solo materiale per tutta l'architettura: facciate fiorentine, tetti, gronde, monumenti.
export const VS = /* glsl */`
in vec3 position;in vec3 normal;in vec2 uv;in uvec4 aA,aB,aC;
out vec3 vP;out vec3 vN;out vec2 vU;flat out uvec4 vA,vB,vC;
void main(){vP=(modelMatrix*vec4(position,1.)).xyz;vN=normal;vU=uv*.01;vA=aA;vB=aB;vC=aC;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`
export const VS_OMBRA = /* glsl */`
in vec3 position;void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}`
export const FS = /* glsl */`
in vec3 vP;in vec3 vN;in vec2 vU;flat in uvec4 vA,vB,vC;
uniform sampler2DArray tMat,tNor,tFin,tFinM;
const vec3 INT[16]=vec3[16](vec3(.86,.74,.52),vec3(.88,.78,.58),vec3(.80,.64,.40),vec3(.90,.83,.68),vec3(.84,.70,.50),vec3(.78,.60,.40),vec3(.91,.86,.75),vec3(.82,.76,.66),vec3(.87,.71,.48),vec3(.76,.71,.63),vec3(.88,.75,.60),vec3(.83,.66,.47),vec3(.92,.88,.80),vec3(.80,.55,.40),vec3(.85,.80,.71),vec3(.89,.72,.44));
vec4 M(float l,vec2 u,vec2 dx,vec2 dy){return textureGrad(tMat,vec3(u,l),dx,dy);}
vec3 Nm(float l,vec2 u,vec2 dx,vec2 dy){vec3 n=textureGrad(tNor,vec3(u,l),dx,dy).xyz*2.-1.;return n;}
float zona(vec2 p,vec2 c,vec2 a,vec2 r){p-=c;vec2 q=abs(vec2(dot(p,a),dot(p,vec2(-a.y,a.x)))/r);return step(max(q.x,q.y),1.);}
void main(){
  taglia(vP);
  int k=int(vA.x);vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;
  vec2 u=vU,dx=dFdx(u),dy=dFdy(u);float px=max(length(dx),length(dy)),sm=float(vA.y),dist=length(uCam-vP);
  vec3 a=vec3(.5),em=vec3(0.),nt=vec3(0.,0.,1.);float ru=.92,ao=1.,sp=0.,flood=0.,hf=20.;
  float g1=vn(vP.xz*.35+vP.y*.21),g2=vn(vP.xz*.07+vP.y*.05+11.);
  // base tangente
  vec3 Tg=abs(N.y)>.93?vec3(1.,0.,0.):normalize(vec3(N.z,0.,-N.x));vec3 Bt=cross(N,Tg);if(abs(N.y)<=.93&&Bt.y<0.)Bt=-Bt;
  if(k<=6){
    float bw=max(float(vA.z)/20.,.5),hp=max(float(vA.w)/40.,1.),h0=float(vB.z)/30.;int nb=int(vB.x),nf=int(vB.y),co=int(vB.w),fl=int(vC.w);bool corte=(fl&1)==1;
    float s=u.x,y=u.y;vec3 col=lin(INT[co&15]);col*=vec3(1.)+(vec3(h11(sm+1.),h11(sm+2.),h11(sm+3.))-.5)*vec3(.16,.14,.12);
    if(k==1)col=mix(col,lin(vec3(.88,.81,.68)),.55);if(k==4)col=mix(col,lin(vec3(.86,.82,.74)),.5);
    if(k==5)col=mix(col,lin(vec3(.80,.71,.57)),.45)*.93;
    if(corte)col=mix(col,lin(vec3(.87,.80,.68)),.4);
    // intonaco: macchie larghe, colature, zoccolo umido
    vec4 m=M(0.,u*.3,dx*.3,dy*.3);float col1=vn(vec2(s*1.9+sm,y*.22)),col2=vn(vec2(s*.33+sm*3.,y*.4+sm));
    a=col*.80*mix(1.,m.r*2.,.5);a*=.88+.16*col2+.08*g1;a*=1.-.16*smoothstep(.55,.95,col1)*smoothstep(0.,6.,y);
    a=mix(a,a*vec3(.72,.69,.66),smoothstep(1.5+col1*1.2,.0,y)*.75);
    if(px<.02)nt=mix(nt,Nm(0.,u*.3,dx*.3,dy*.3),.7);
    bool pietra=k==2||(k==6);
    if(k==2){float kk=y<h0?.25:.3;float L=y<h0?2.:1.;m=M(L,u*kk,dx*kk,dy*kk);a=lin(m.rgb);a=mix(a,vec3(dot(a,vec3(.3,.6,.1))),.38)*mix(vec3(1.),vec3(1.1,1.02,.9),h11(sm))*(.85+.25*g2);nt=Nm(L,u*kk,dx*kk,dy*kk);}
    if(k==6){m=M(9.,u*.32,dx*.32,dy*.32);a=lin(m.rgb)*vec3(1.12,1.02,.86)*(.85+.25*g2);nt=Nm(9.,u*.32,dx*.32,dy*.32);}
    vec3 ser=lin(vec3(.52,.51,.48))*(.86+.25*g1);                                   // pietra serena
    if((k==1||k==3)&&!corte){
      float yb=y<h0?h0-y:fract((y-h0)/hp)*hp;if(y>h0)yb=min(yb,hp-yb);float w=.13+px*.4;
      if(nf>1&&y<h0+hp*float(nf-1)+.3)a=mix(a,ser*(k==3?1.55:1.),smoothstep(w,w-.05-px*.4,abs(yb-.05))*(k==3?.55:.8));
      if(k==1&&y<1.&&y>-.2)a=mix(a,ser*1.05,.8*smoothstep(1.,.9,y));}
    if(k==0&&!corte&&y<.75&&h11(sm+9.)<.55)a=mix(a,ser*1.1,.65);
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
          vec2 w=vec2(fx/d.x+.5,(fy-ss)/d.y),wx=vec2(dx.x/d.x,dx.y/d.y),wy=vec2(dy.x/d.x,dy.y/d.y);
          if(w.x>0.&&w.x<1.&&w.y>0.&&w.y<1.){
            vec2 t=vec2(w.x,1.-w.y);vec2 tx=wx*vec2(1.,-1.),ty=wy*vec2(1.,-1.);
            vec4 mk=textureGrad(tFinM,vec3(t,float(e)),tx,ty);float rec=1.;
            if(mk.r>.3&&px<.05){                                                    // vetro incassato: parallasse e ombra della spalletta
              vec3 V=normalize(uCam-vP);vec2 of=vec2(dot(V,Tg),dot(V,Bt))/max(dot(V,N),.22)*(shop?.32:.17);vec2 t2=t-vec2(of.x/d.x,-of.y/d.y);
              vec4 m2=textureGrad(tFinM,vec3(clamp(t2,.002,.998),float(e)),tx,ty);
              if(m2.r>.3){t=t2;mk=m2;}else{rec=.42;mk.r=0.;}
              vec2 os=vec2(dot(uSole,Tg),dot(uSole,Bt))/max(dot(uSole,N),.2)*.17;vec4 m3=textureGrad(tFinM,vec3(clamp(t+vec2(os.x/d.x,-os.y/d.y),.002,.998),float(e)),tx,ty);if(m3.r<.3)ao*=.55;
            }
            vec4 F=textureGrad(tFin,vec3(clamp(t,.002,.998),float(e)),tx,ty);vec3 fc=lin(F.rgb);
            int sc=int(h11(sm+31.)*8.);vec3 ts=sc<4?lin(vec3(.16,.27,.19)):(sc<6?lin(vec3(.33,.22,.14)):(sc==6?lin(vec3(.36,.37,.33)):lin(vec3(.22,.31,.27))));
            fc=mix(fc,ts*fc*2.6,mk.g);if(porta)fc*=mix(vec3(1.),vec3(.75,.95,.8),step(.6,h11(sm+40.)));
            a=mix(a,fc,F.a)*mix(1.,rec,F.a);ao*=mix(1.,mk.b,.7);
            // luce accesa
            float me=h11(sm+50.)*.32+.18;float acc=step(hs*.999,shop?.86:(porta?0.:me));float sf=smoothstep(.35,1.1,px/bw);acc=mix(acc,shop?.86:me,sf);
            vec3 tc=mix(vec3(1.,.60,.27),vec3(1.,.80,.55),h21(vec2(hs*97.,sm)));if(h21(vec2(sm,hs*31.))<.06)tc=vec3(.65,.80,1.);
            float gl=mk.r;vec3 V=normalize(uCam-vP);
            if(gl>.02){
              float fr=.06+.94*pow(1.-max(dot(V,N),0.),4.);vec3 R=reflect(-V,N);vec3 ri=cieloC(normalize(vec3(R.x,abs(R.y)+.08,R.z)))*(R.y>0.?1.:.5);
              vec3 inn=shop?mix(vec3(.10,.075,.05),vec3(.32,.25,.17),vn(vec2(fx*3.5+sm,fy*2.6))*smoothstep(.1,.9,1.-t.y))*.5:vec3(.018,.02,.022);
              a=mix(a,inn,gl);em+=ri*fr*gl*(1.-.72*uLumi)*.62;
              float tenda=shop?(.45+.85*vn(vec2(fx*4.+sm*3.,fy*3.))*smoothstep(0.,.35,1.-t.y)):(.5+.5*smoothstep(.0,.8,1.-t.y)+.25*vn(vec2(fx*5.+hs*9.,fy)));
              em+=tc*acc*gl*tenda*uLumi*(shop?.62:.46)*(1.+.9*smoothstep(150.,900.,dist))*(.6+.8*h11(hs*77.));
            }
            if(e==1&&uLumi>0.)em+=tc*acc*F.a*.05*uLumi;
          }
          // davanzale: ombra sotto la finestra
          else if(w.x>.04&&w.x<.96&&w.y<=0.&&w.y>-.09&&f>0)ao*=.72+.28*smoothstep(0.,-.09,w.y);
        }
      }
    }
    if(k==6){float c0=smoothstep(.2,0.,abs(fract(u.y/7.)-.5)*7.-.1);a=mix(a,ser*1.2,c0*.35);}
  }else if(k==16){                                                                 // coppi
    float kk=.4;vec4 m=M(3.,u*kk,dx*kk,dy*kk);float vv=h11(sm*1.3+float(vB.w));
    vec3 t0=mix(vec3(1.02,.92,.80),vec3(.90,.98,.98),vv);a=lin(m.rgb)*t0*.80*(.78+.34*g1)*(.80+.40*g2)*(.88+.26*h11(float(vB.w)+3.));
    a=mix(a,vec3(.15,.145,.10)*(.7+.6*g1),smoothstep(.62,.95,vn(vP.xz*.55+sm)*.6+g2*.5)*.45);ru=.9;if(px<.06)nt=Nm(3.,u*kk,dx*kk,dy*kk);else nt=normalize(mix(Nm(3.,u*kk,dx*kk,dy*kk),vec3(0.,0.,1.),.4));
  }else if(k==17){a=mix(vec3(.30,.27,.235),vec3(.33,.20,.14),step(.55,h11(sm+4.)))*(.75+.35*g1+.2*g2);
  }else if(k==18){vec4 m=M(4.,u*.36,dx*.36,dy*.36);a=lin(m.rgb)*vec3(1.05,1.,.92)*(.8+.3*g1);ao=.9;
  }else if(k==19){                                                                 // gronda con travicelli
    vec3 le=lin(vec3(.36,.25,.17));float w=fract(u.x/.42);float t=smoothstep(.3,.24,abs(w-.5)-.02);float lf=smoothstep(.10,.3,px);a=mix(le*2.1,le*.75,mix(t,.45,lf));ao=mix(mix(1.,.6,1.-t),.8,lf);if(vC.x==1u){a=le*.9;ao=1.;}ao*=.8;
  }else if(k==20){a=lin(vec3(.45,.60,.52))*(.7+.5*g1);ru=.55;sp=.3;
  }else if(k==22){vec4 m=M(0.,u*.3,dx*.3,dy*.3);a=lin(vec3(.80,.73,.61))*m.r*1.7*(.8+.3*g1);ao=.75;em+=a*vec3(1.,.66,.36)*uLumi*.5;
  }else{                                                                           // monumenti
    flood=float(vC.x)/255.;hf=max(float(vC.y)*.5,1.);float ti=float(vB.w)/255.;
    if(k==32||k==45){vec4 m=M(6.,u*.25,dx*.25,dy*.25);a=lin(vec3(.93,.89,.81))*mix(1.,m.r*1.5,.45)*(.82+.24*g1);a*=1.-.22*smoothstep(.5,.9,vn(vec2(u.x*1.3,u.y*.2)));ru=.6;sp=.12;if(k==45&&vB.w>0u){a=lin(vec3(.27,.33,.27))*(.6+.6*g1);sp=.4;ru=.45;}}
    else if(k==33){                                                                // marmi bianchi, verdi e rosa
      vec2 c=vec2(max(float(vA.z)/20.,.4),max(float(vA.w)/20.,.4));vec2 q=u/c,f=abs(fract(q)-.5)*c;vec2 e=c*.5-f;float d=min(e.x,e.y),w=px*.8+.01;
      vec3 bi=lin(vec3(.92,.88,.80)),ve=lin(vec3(.20,.33,.27)),ro=lin(vec3(.78,.50,.42));
      float gs=min(min(c.x,c.y)*.052,.12)+.045;float b1=smoothstep(gs-w,gs+w,d),b2=smoothstep(gs*2.1-w,gs*2.1+w,d),b3=smoothstep(gs*3.1-w,gs*3.1+w,d);
      a=mix(ve,bi,b1);a=mix(a,(int(floor(q.y)+floor(q.x))&1)==1?ro:ve,b2*(1.-b3)*.9);a=mix(a,bi*(.96+.08*h21(floor(q))),b3);
      float md=length(f)/min(c.x,c.y);if(vC.z==1u)a=mix(a,ve,smoothstep(.02,.0,abs(md-.18)-.03)*smoothstep(.6,.2,px));
      vec3 me=bi*.70+ve*.20+ro*.10;a=mix(a,me,smoothstep(c.x*.35,c.x*.9,px));
      vec4 m=M(6.,u*.25,dx*.25,dy*.25);a*=mix(1.,m.r*1.5,.35)*(.84+.22*g1);ru=.55;sp=.12;}
    else if(k==34){vec4 m=M(9.,u*.3,dx*.3,dy*.3);a=lin(m.rgb)*vec3(1.18,1.08,.92)*(.8+.3*g1);nt=Nm(9.,u*.3,dx*.3,dy*.3);a=mix(a,a*vec3(.7,.8,.55),smoothstep(.6,.9,g2)*.4);}
    else if(k==35){float L=vC.z==1u?2.:1.;float kk=vC.z==1u?.34:.42;vec4 m=M(L,u*kk,dx*kk,dy*kk);a=lin(m.rgb);a=mix(a,vec3(dot(a,vec3(.3,.6,.1))),.42)*vec3(1.05,.97,.84)*(.80+.30*g2)*(.9+.2*g1);nt=Nm(L,u*kk,dx*kk,dy*kk);}
    else if(k==36){vec4 m=M(13.,u*.3,dx*.3,dy*.3);a=lin(vec3(.56,.55,.51))*m.r*1.75*(.85+.25*g1);ru=.8;}
    else if(k==37){vec4 m=M(10.,u*.45,dx*.45,dy*.45);a=lin(m.rgb)*vec3(1.05,.95,.85)*(.8+.3*g1);nt=Nm(10.,u*.45,dx*.45,dy*.45);}
    else if(k==38){a=lin(vec3(.66,.50,.27))*(.75+.4*vn(vP.xz*2.3+vP.y*3.));sp=1.;ru=.35;}
    else if(k==39){a=lin(vec3(.52,.56,.55))*(.8+.35*g1);sp=.35;ru=.5;}
    else if(k==40){vec2 L=vec2(vB.xy)/20.;float se=float(vC.w),h1=h11(se+1.),h2=h11(se+7.);bool gr=vB.z==1u;a=vec3(.03,.035,.045);sp=.5;ru=.15;
      if(L.x>.1){float nx=max(1.,floor(L.x/(gr?.75:.62)+.5)),ny=max(1.,floor(L.y/(gr?.9:.72)+.5));vec2 f=abs(fract(u/L*vec2(nx,ny))-.5)*L/vec2(nx,ny);vec2 b=L/vec2(nx,ny)*.5-f;float t=gr?.03:.045,w=px*.7+.004;float te=(1.-smoothstep(t-w,t+w,min(b.x,b.y)))*smoothstep(.30,.06,px);
        vec3 ld=gr?mix(vec3(1.,.50,.20),vec3(.45,.55,1.),step(.62,h21(floor(u/L*vec2(nx,ny))+se))*.55)*.15:vec3(1.,.66,.33)*(h1>.52?.34+.36*h2:.006);
        a=mix(a,lin(gr?vec3(.20,.20,.19):vec3(.42,.33,.24))*.8,te);em+=ld*uLumi*(1.-te*.9);}}
    else if(k==41){a=vec3(.035,.030,.026);ao=.7;}
    else if(k==42){vec4 m=M(0.,u*.3,dx*.3,dy*.3);a=lin(INT[int(vB.w)&15])*mix(1.,m.r*2.,.5)*(.84+.2*g1);a=mix(a,a*.72,smoothstep(1.6,0.,u.y)*.5);}
    else if(k==43){a=lin(vec3(.30,.20,.13))*(.7+.5*vn(vec2(u.x*9.,u.y*.8)));}
    else if(k==44){vec4 m=M(4.,u*.36,dx*.36,dy*.36);a=lin(m.rgb)*vec3(1.1,1.07,1.)*(.85+.25*g1);}
    else if(k==46){vec2 z=u*vec2(6.5,7.5),f=fract(z)-.5;float r=h21(floor(z)+sm),e=smoothstep(.34,.2,length(f*vec2(1.,1.2)));a=mix(vec3(.13,.085,.05),mix(vec3(.62,.42,.14),vec3(.45,.42,.38),step(.6,r)),e*step(.45,r)*.55*smoothstep(.12,.02,px));sp=.5;ru=.2;em+=a*vec3(1.,.82,.6)*.35*(1.-uLumi)+vec3(1.,.62,.29)*uLumi*(.045+.62*r*e+.05*h21(floor(u)));}
    else if(k==50){vec4 m=M(5.,u*.33,dx*.33,dy*.33);a=lin(m.rgb)*.8*(.85+.25*g1);}
    else if(k==47){float r=length(u);a=mix(vec3(.75,.72,.65),vec3(.05),smoothstep(.02,.0,abs(r-.9)-.05));em+=a*uLumi*.8;}
    else if(k==48){float kk=.4;vec4 m=M(3.,u*kk,dx*kk,dy*kk);a=lin(m.rgb)*vec3(1.05,.90,.80)*(.86+.24*g1)*(.86+.24*g2);if(px<.06)nt=Nm(3.,u*kk,dx*kk,dy*kk);}
    else if(k==49){vec4 m=M(7.,vP.xz*.3,dFdx(vP.xz)*.3,dFdy(vP.xz)*.3);a=lin(m.rgb)*(.8+.4*g1);ru=1.;}
  }
  if(px<.09){float f=smoothstep(.09,.02,px)*(k==16||k==48?1.:.8);vec3 n=normalize(vec3(nt.xy*f,max(nt.z,.3)));N=normalize(Tg*n.x+Bt*n.y*(abs(vN.y)>.93?-1.:1.)+N*n.z);}
  vec3 c=illumina(a,N,vP,ru,ao,sp)+em;
  if(uLumi>0.&&k<32&&bordoA(vP.xz)>1.){vec2 q=vP.xz;                                  // corpi delle chiese accesi per intero, come nelle foto notturne vere
    float z=zona(q,vec2(566.,512.),vec2(.880,.475),vec2(66.,24.))+zona(q,vec2(-167.,-196.),vec2(.976,-.216),vec2(48.,26.))*.7+zona(q,vec2(-603.,655.),vec2(.42,-.91),vec2(54.,28.))*.6;if(z>0.&&vP.y>54.){flood=z;hf=26.;}}
  if(flood>0.&&uLumi>0.&&k!=40&&k!=41){float hh=max(vP.y-(bordoA(vP.xz)>1.?textureLod(tAlt,uvA(vP.xz),0.).r+49.:vP.y),0.);float up=.55+.45*max(-vN.y,0.)+.25*(1.-abs(vN.y));
    c+=a*mix(vec3(1.,.70,.38),vec3(1.,.82,.60),step(.5,h11(sm+3.)))*flood*uLumi*(k==45?.42:.80)*up*(.30+.80*exp(-hh/hf))*(.8+.4*vn(vec2(vP.x+vP.z,vP.y*.4)*.16))*ao;}
  o=vec4(tono(velo(c,vP)),1.);}`
