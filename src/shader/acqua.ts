export const VS = /* glsl */`in vec3 position;out vec3 vP;out vec4 vR;uniform mat4 uRiM;void main(){vP=position;vR=uRiM*vec4(position,1.);gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`
export const FS = /* glsl */`in vec3 vP;in vec4 vR;uniform sampler2D tRif;uniform float uRifOn;
void main(){vec3 V=uCam-vP;float l=length(V);V/=l;vec2 p=vP.xz;float px=length(fwidth(p));
  if(bordoA(p)>0.&&textureLod(tAlt,uvA(p),0.).r+49.>vP.y+.12)discard;
  vec2 f=vec2(.93,-.36)*uTempo;vec4 a=texture(tRum,(p+f*.55)/9.),b=texture(tRum,(p.yx*1.07-f.yx*.35)/23.+.3),c=texture(tRum,(p-f*.2)/71.);vec4 d=texture(tRum,(p+f*.9)/2.7);
  vec2 n=(vec2(a.r,a.g)-.5)*.62+(vec2(b.g,b.r)-.5)*.5+(vec2(c.r,c.b)-.5)*.35+(vec2(d.g,d.r)-.5)*.42*smoothstep(.08,.01,px);
  float calma=mix(.35,1.,smoothstep(.35,.65,c.b));n*=.16*calma/(1.+l*.0011);
  vec3 N=normalize(vec3(n.x,1.,n.y));float F=.025+.975*pow(1.-max(dot(V,N),0.),5.);
  vec3 R=reflect(-V,N);R.y=abs(R.y)+.01;R=normalize(R);vec3 r=pow(tono(cieloC(R)),vec3(2.2));
  if(uRifOn>.5){vec2 q=vR.xy/vR.w*.5+.5;vec2 s=n*vec2(.30,1.0)*min(1.,30./l+.10);float al=(.012+.05*length(n))*min(1.,40./l+.15);vec3 z=vec3(0.);      // cinque letture: l'acqua mossa allunga e ammorbidisce i riflessi
    for(int i=0;i<5;i++){float h=float(i)-2.;z+=pow(texture(tRif,clamp(q+s*(1.+h*.22)+vec2(0.,h*al),.002,.998)).rgb,vec3(2.2))*(i==2?.28:(i==1||i==3?.22:.14));}r=z;}
  float om=ombraS(vP+vec3(0.,.1,0.),vec3(0.,1.,0.));
  vec3 fondo=mix(vec3(.048,.070,.045),vec3(.085,.098,.062),c.r)*(uSoleC*.24*mix(.45,1.,om)+uZen*.55);
  float e=mix(220.,900.,clamp(1.-l/900.,0.,1.));vec3 H=normalize(V+uSole);float g=pow(max(dot(N,H),0.),e)*(e+8.)*.04;
  vec3 k=fondo+uSoleC*g*om*F*(1.-.5*uNotte)*1.6;
  float b1=bordoA(p);if(b1>1.&&uLumi>.0){vec4 t=texture(tLuce,uvA(p+n*40.));float L=-log(max(1.-t.b,.004));k+=vec3(1.,.6,.28)*L*uLumi*.05;}
  vec3 z=mix(pow(tono(velo(k,vP)),vec3(2.2)),r,clamp(F*1.05,0.,1.));o=vec4(pow(z,vec3(1./2.2)),1.);}`
