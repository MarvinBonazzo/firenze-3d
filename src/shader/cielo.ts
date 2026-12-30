export const VS = /* glsl */`in vec3 position;uniform float uZeta;uniform mat4 uInv;out vec3 vD;void main(){vec4 a=uInv*vec4(position.xy,.5,1.);vD=a.xyz/a.w-uCam;gl_Position=vec4(position.xy,uZeta,1.);}`
export const FS = /* glsl */`in vec3 vD;uniform sampler2D tNuv;
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+vec2(17.,9.);a*=.5;}return s;}
void main(){vec3 d=normalize(vD);vec3 c=cieloC(d);float gi=1.-uNotte;
  float s=dot(d,uSole);
  if(gi>.01){c+=uSoleC*gi*(smoothstep(.99985,.99996,s)*12.+pow(max(s,0.),900.)*.6);
  }
  if(d.y>.002){float az=atan(d.x,-d.z)-atan(uSole.x,-uSole.z)+uTempo*.00025;vec2 q=vec2(fract(.5+az/(2.*PI)),(1.-asin(clamp(d.y,0.,1.))/(.5*PI))*.9846);vec2 n=textureLod(tNuv,q,0.).rg;   // nuvole vere, fotografate
    float a=smoothstep(.10,.95,n.r)*.92*smoothstep(.0,.05,d.y);vec3 lu=mix(uOriz*.80+uZen*.15,uSoleC*.55+uOriz*.42,smoothstep(.12,.85,n.g));lu=mix(lu,cieloC(d),.45*pow(1.-d.y,12.));
    c=mix(c,lu,a*mix(1.,.10,uNotte));}
  if(uNotte>.01){vec3 q=d*170.;vec3 i=floor(q);float h=h21(i.xy+i.z*37.7);vec3 f=fract(q)-.5-(vec3(h11(h*91.),h11(h*57.),h11(h*13.))-.5)*.5;
    float st=step(.985,h)*smoothstep(.16,.0,length(f))*(.35+.65*h11(h*311.))*(.75+.25*sin(uTempo*(1.5+h*9.)+h*99.));
    c+=mix(vec3(1.,.86,.7),vec3(.75,.86,1.),h11(h*71.))*st*uNotte*smoothstep(.02,.25,d.y)*.9;
    // luna quasi piena
    float R=.0145;float a=acos(clamp(s,-1.,1.));if(a<R*1.02){vec3 t=normalize(cross(vec3(0.,1.,0.),uSole)),b=cross(uSole,t);vec2 u=vec2(dot(d,t),dot(d,b))/R;float z=sqrt(max(1.-dot(u,u),0.));
      float ma=fbm(u*2.1+4.);float il=smoothstep(-.12,.25,dot(vec3(u,z),normalize(vec3(-.55,.18,.82))));c=mix(c,vec3(.92,.90,.82)*(.55+.62*smoothstep(.62,.35,ma))*(.04+il),smoothstep(R*1.02,R*.96,a)*uNotte);}
    c+=vec3(.55,.6,.75)*uNotte*(exp(-a*22.)*.13+exp(-a*70.)*.2);}
  o=vec4(tono(c),1.);}`
