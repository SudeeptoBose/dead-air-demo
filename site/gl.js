// Shaders. Each scene is a stack of photographs of one room, one per lamp, added together in linear light.
export const VS=`#version 300 es
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}`;
const COMMON=`#version 300 es
precision highp float;precision highp sampler2DArray;
#define PI 3.14159265
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
`;
export const PANO=`
uniform vec2 HALF;
uniform sampler2DArray L,Fg;uniform sampler2D C,D,M;uniform vec3 W[24];uniform float E[24];uniform int N;uniform int band;uniform ivec2 own;
uniform vec4 fac;uniform vec3 fcam;uniform mat3 basis;uniform float fseed;uniform float fflick;
uniform float figI,figK;uniform vec4 figBox;uniform vec2 figE;uniform ivec2 figG;
vec2 uvOf(vec3 d){return vec2(atan(d.x,d.z)/HALF.x*.5+.5,.5-asin(clamp(d.y,-1.,1.))/HALF.y*.5);}
float depthAt(vec2 u){return .3*exp((1.-texture(D,u).r)*6.9077553);}
float unlog(float v,float e){return e*(exp(v*log(1.+8./e))-1.);}
// adds the lamps up. mine: how much of the screens' own glow to keep at this point
vec3 lights(vec2 u,vec3 dir,float mine){
  vec3 s=vec3(0);float cell=1.;
  if(band>0){ // the four blocks' own window grids, so rooms flicker one by one
    vec3 w=basis*dir;float z=depthAt(u),best=.16;vec2 id=vec2(-1);vec2 c=vec2(-18.4,7.6),cs=vec2(1,0);
    for(int k=0;k<4;k++){vec2 e=fcam.xy-c;e=vec2(e.x*cs.x+e.y*cs.y,-e.x*cs.y+e.y*cs.x)+c;vec2 v=vec2(w.x*cs.x+w.y*cs.y,-w.x*cs.y+w.y*cs.x);float up=fcam.z+(k==0?0.:k==1?2.6:k==2?5.3:3.6)*fac.w;
      for(int j=0;j<2;j++){float t=j==0?(fac.x+1.2-e.y)/v.y:(fac.y+1.2-e.x)/v.x;float err=abs(z/t-1.);if(t>0.&&err<best){vec2 q=vec2((j==0?e.x+v.x*t-fac.y:e.y+v.y*t-19.)/fac.z,(up+w.z*t)/fac.w);if(q.x>0.&&q.x<8.&&q.y>0.&&q.y<17.){best=err;id=floor(q)+vec2(float(k*2+j)*11.,0);}}}
      cs=vec2(-cs.y,cs.x);}
    if(id.x>=0.){float h=hash(id+fseed),k=hash(id*1.7+3.1);cell=mix(1.,mix(.06,1.9,smoothstep(.40,.62,h))*mix(.7,1.3,k),fflick*smoothstep(.16,.08,best));}}
  vec3 fg=vec3(0);float fk=0.;
  if(figI>=0.){vec2 p=(u-figBox.xy)/(figBox.zw-figBox.xy);if(p.x>0.&&p.y>0.&&p.x<1.&&p.y<1.){ // whoever that is, cut into the picture
    vec2 q=vec2(clamp(p.x,.003,.997)/3.,p.y);fg=vec3(texture(Fg,vec3(q,figI)).r,texture(Fg,vec3(q+vec2(1./3.,0),figI)).r,texture(Fg,vec3(q+vec2(2./3.,0),figI)).r);fg.z=smoothstep(.1,.9,fg.z);
    vec2 e=smoothstep(vec2(0),vec2(.06),p)*smoothstep(vec2(0),vec2(.06),1.-p);fk=e.x*e.y;}}
  for(int i=0;i<N;i++){vec3 w=W[i];if(w.x+w.y+w.z<.0004)continue;float l=unlog(texture(L,vec3(u,float(i))).r,E[i]);if(i<band)l*=cell;if(i>=own.x&&i<own.y)l*=mine;
    if(fk>0.){if(i==figG.x)l=mix(l,unlog(fg.x,figE.x)*mix(1.,figK,fg.z),fk);else if(i==figG.y)l=mix(l,unlog(fg.y,figE.y)*figK,fg.z);else l*=1.-fg.z*.99;}
    s+=w*l;}
  vec3 c=mix(texture(C,u).rgb,vec3(.60,.575,.55),fg.z);return s*c*c*3.;}
`;
export const SCENE=COMMON+PANO+`
uniform vec2 res;uniform vec2 tanF;uniform float yaw,pitch,wedge,roll,time,fish,yawIn;uniform vec3 off;
uniform int NS;uniform vec3 So[9],Sx[9],Sy[9];uniform vec4 Sk[9];uniform float Sp[9];uniform vec4 wall;uniform sampler2D prog,feeds,osd;uniform vec3 jamb;uniform float glitch;
out vec4 o;
vec3 tube(vec2 q,vec4 k,int i,vec3 n){ // a glass picture tube. k: what it shows, static, slipped hold, damage
  vec2 c=q-.5;q=.5+c*(1.+dot(c,c)*.10);vec2 q0=q;
  q.y=fract(q.y+k.z);q.x+=(noise(vec2(q.y*90.,time*40.))-.5)*(.004+.05*glitch*k.w)+glitch*k.w*.12*step(.82,noise(vec2(q.y*7.,floor(time*18.))));
  vec3 s;
  if(k.x>2.5){vec3 w=basis*n;vec2 a=vec2(atan(w.x,w.y),asin(clamp(w.z,-1.,1.)));q=(a-wall.xy)/wall.zw*.5+.5;q.x+=(q0.x-.5)*.01;s=texture(prog,clamp(q,0.,1.)).rgb*1.2;} // nine sets, one face
  else if(k.x<.5)s=vec3(texture(prog,q+vec2(.004,0)).r,texture(prog,q).g,texture(prog,q-vec2(.004,0)).b);
  else{vec2 g;float id=floor(fract(k.x)*20.+.5);g=vec2(mod(id,3.),floor(id/3.));vec2 f=(g+clamp(q,.01,.99))/3.;float m=texture(feeds,f).g;s=m*vec3(.62,1.,.80)+texture(osd,f).r*vec3(.8,1.,.9)*.8;}
  float sn=hash(floor(q0*vec2(320,240))+floor(time*30.));s=mix(s,vec3(sn)*.5,clamp(k.y,0.,1.));
  s*=.80+.20*sin(q0.y*240.*PI*2.);s*=.93+.07*sin(q0.y*9.-time*14.);
  vec2 e=min(q0,1.-q0);float v=smoothstep(-.012,.055,e.x)*smoothstep(-.012,.07,e.y);
  float r=1.-dot(c,c)*.9;return max(s,0.)*v*r+vec3(.006,.009,.008)*v;}
vec3 led(vec2 q){ // a billboard with dead panels
  vec2 g=vec2(192,108);vec2 id=(floor(q*g)+.5)/g;vec2 p=floor(q*vec2(12,7));float dead=hash(p+4.);float st=hash(p+floor(time*9.));
  vec2 u=id;if(dead>.80)u.x+=.03*(st-.5);if(st>.985-.25*glitch)u=vec2(hash(p+1.),u.y);
  vec3 s=texture(prog,u*vec2(1.,.86)+vec2(0,.07)).rgb;float d=length(fract(q*g)-.5);s*=mix(1.,smoothstep(.62,.28,d)*1.5,.75);
  if(dead<.075)s*=.02;else if(dead<.14)s*=vec3(1.6,.15,.1);
  float cr=abs(q.x-.62-(q.y-.5)*.35-(noise(vec2(q.y*14.,2.))-.5)*.10);s*=smoothstep(.001,.006,cr);s*=smoothstep(.0,.004,abs(q.y-.30-(q.x-.62)*.5*step(.62,q.x)-(noise(vec2(q.x*18.,7.))-.5)*.07)+step(q.x,.62));
  return s*1.15;}
void main(){
  vec2 p=(gl_FragCoord.xy/res*2.-1.)*tanF;float cr=cos(roll),sr=sin(roll);p=vec2(p.x*cr-p.y*sr,p.x*sr+p.y*cr);
  vec3 d=normalize(vec3(p,1.));float a=atan(d.x,d.z)+yaw;float r=length(d.xz);
  if(abs(a)>PI/3.+.0005)discard;
  d=vec3(sin(a)*r,d.y,cos(a)*r);float rim=1.;
  if(fish>0.){float th=acos(clamp(d.z,-1.,1.)),g=th<.733?1.2*tan(th):1.0805+.42*(1.-exp((.733-th)*5.17));d=vec3(d.xy/max(length(d.xy),1e-5)*sin(g),cos(g));rim=1.-.22*smoothstep(1.05,1.5,g); // the lens: evenly spaced angles, so straight lines bow
    float cy=cos(yawIn),sy=sin(yawIn);d=vec3(d.x*cy+d.z*sy,d.y,-d.x*sy+d.z*cy);}
  float cp=cos(pitch),sp=sin(pitch);d=vec3(d.x,d.y*cp+d.z*sp,-d.y*sp+d.z*cp);
  // step sideways through the depth picture: near things slide past far ones
  vec3 n=d;if(dot(off,off)>1e-7){float k0=1./max(1.,length(off)*9.),st=(k0-.0025)/18.,t0=1./k0,tl=t0,t1=t0;bool hit=false,front=true;
    for(int i=0;i<18;i++){t1=1./(k0-st*(float(i)+1.));vec3 p=off+d*t1;float r=length(p),z=depthAt(uvOf(p/r));
      if(r<=z){tl=t0=t1;front=true;}
      else if(1./z-1./r<st*1.6){hit=true;break;} // met a surface
      else{front=false;t0=t1;}}                  // slipped behind something thin: keep going
    if(hit&&front)for(int i=0;i<5;i++){float t=2./(1./t0+1./t1);vec3 p=off+d*t;float r=length(p);if(r>depthAt(uvOf(p/r)))t1=t;else t0=t;}
    n=normalize(off+d*(hit?t1:tl));}
  vec2 u=uvOf(n);
  float m=texture(M,u).r;m=smoothstep(.04,.96,m);
  vec3 s=lights(u,n,1.-m);  // on the glass: only what the room reflects in it
  if(m>.004){vec3 sc=vec3(0);float best=1e9;for(int i=0;i<NS;i++){vec3 X=Sx[i],Y=Sy[i];vec3 nn=cross(X,Y);float den=dot(n,nn);if(abs(den)<1e-5)continue;float t=dot(So[i],nn)/den;if(t<0.||t>best)continue;vec3 h=n*t-So[i];vec2 q=vec2(dot(h,X)/dot(X,X),dot(h,Y)/dot(Y,Y))+.5;
      if(q.x>-.06&&q.y>-.06&&q.x<1.06&&q.y<1.06){best=t;q=clamp(q,0.,1.);sc=(Sk[i].x>1.5&&Sk[i].x<2.5?led(q)*1.5:tube(q,Sk[i],i,n))*Sp[i];}}
    s+=sc*m;}
  float e=PI/3.-abs(a);if(e<.09){float k=smoothstep(.0,.09,e);float g=noise(vec2(a*260.,d.y*9.))*.5+noise(vec2(a*60.,d.y*50.))*.5;s=s*k*k+jamb*(.25+g)*(1.-k)*smoothstep(0.,.02,e)*.05;}
  s=min(max(s*rim,0.),vec3(60.));if(!(s.x+s.y+s.z<200.))s=vec3(0);o=vec4(s,1.);}`;
export const FEED=COMMON+PANO+`
uniform vec2 res;uniform vec4 view;uniform float time,exposure,noiseAmt;out vec4 o;
void main(){vec2 p=(gl_FragCoord.xy-view.xy*0.)/res;p=fract(p*3.);vec2 q=(p*2.-1.)*vec2(1.33,1.)*view.z;vec3 d=normalize(vec3(q,1.));float a=atan(d.x,d.z)+view.x,l=asin(d.y)+view.y;a=clamp(a,-1.03,1.03);l=clamp(l,-.72,.72);vec3 n=vec3(sin(a)*cos(l),sin(l),cos(a)*cos(l));
  vec3 s=lights(uvOf(n),n,1.);float g=dot(s,vec3(.3,.6,.1))*exposure;g=1.-exp(-g);g=smoothstep(.0,1.05,pow(g,.72));g+=(hash(gl_FragCoord.xy+fract(time)*91.)-.5)*(.10+noiseAmt);o=vec4(vec3(clamp(g,0.,1.)),1.);}`;
export const PROG=COMMON+`
uniform sampler2D prev,wave;uniform vec2 res;uniform float time,bass,mid,air,kick,snare,mode,jaw;uniform vec3 hue,hue2;uniform sampler2D card;out vec4 o;
float w(float x){return texture(wave,vec2(x,.5)).r*2.-1.;}
float el(vec2 p,vec2 r){float k=length(p/r);return (k-1.)*min(r.x,r.y);}
float bx(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float el3(vec3 p,vec3 r){float k=length(p/r);return k*(k-1.)/max(length(p/(r*r)),1e-4);}
float cap(vec3 p,vec3 a,vec3 b,float r){vec3 q=p-a,l=b-a;return length(q-l*clamp(dot(q,l)/dot(l,l),0.,1.))-r;}
float un(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float cut(float a,float b,float k){return -un(-a,b,k);}
float teeth(vec3 p,float y,float h){vec3 q=p-vec3(0,y,.10);float a=atan(q.x,q.z);float n=.235;float c=clamp(floor(a/n)+.5,-4.5,4.5)*n;float R=.215+.02*cos(c);vec3 t=vec3(sin(c)*R*.86,0,cos(c)*R);q-=t;q.xz=mat2(cos(c),sin(c),-sin(c),cos(c))*q.xz;return el3(q,vec3(.024,h,.022));}
float skull(vec3 p){ // bone, with a jaw on a hinge
  vec3 m=vec3(abs(p.x),p.yz);
  float d=el3(p-vec3(0,.23,-.12),vec3(.40,.39,.50));d=un(d,el3(p-vec3(0,.20,.16),vec3(.30,.24,.20)),.16);d=un(d,el3(p-vec3(0,-.12,.17),vec3(.23,.27,.20)),.12);
  d=un(d,cap(m,vec3(.06,.105,.375),vec3(.24,.085,.30),.030),.07);
  d=un(d,cap(m,vec3(.20,-.13,.30),vec3(.29,-.10,.20),.045),.08);d=un(d,cap(m,vec3(.30,-.10,.18),vec3(.36,-.05,-.12),.026),.05);d=un(d,el3(p-vec3(0,-.30,.21),vec3(.17,.10,.135)),.07);
  d=cut(d,el3(m-vec3(.43,.06,.14),vec3(.10,.17,.17)),.10);
  vec3 e=m-vec3(.147,-.005,.36);e.xy=mat2(.97,-.24,.24,.97)*e.xy;d=cut(d,el3(e,vec3(.108,.088,.17)),.045);
  d=cut(d,el3(m-vec3(.028,-.165,.37),vec3(.038,.078,.13)),.02);d=cut(d,el3(p-vec3(0,-.115,.38),vec3(.026,.06,.10)),.02);
  d=min(d,teeth(p,-.405,.052));
  float a=jaw*.42;vec3 q=p-vec3(0,-.10,-.08);q.yz=mat2(cos(a),-sin(a),sin(a),cos(a))*q.yz;q+=vec3(0,-.10,-.08);vec3 k=vec3(abs(q.x),q.yz);
  float j=cap(k,vec3(.31,-.12,-.08),vec3(.265,-.49,-.01),.036);j=un(j,cap(k,vec3(.265,-.49,-.01),vec3(.12,-.605,.27),.042),.07);j=un(j,cap(k,vec3(0,-.61,.30),vec3(.12,-.605,.27),.052),.06);j=un(j,cap(k,vec3(0,-.55,.285),vec3(.13,-.535,.22),.035),.05);j=min(j,teeth(q,-.485,.045));
  d=min(d,j);return d+.006*(noise(p.xy*11.+p.z*5.)-.5)+.004*smoothstep(.02,.0,abs(p.x-.10-.05*noise(vec2(p.y*16.,1.))-(p.y-.3)*.4))*step(.18,p.y);}
void main(){vec2 q=gl_FragCoord.xy/res;vec2 p=(q-.5)*vec2(res.x/res.y,1.);
  float an=.012*sin(time*.31)+.03*kick*sign(sin(time*.8));vec2 z=p*(1.-.018-.05*bass*bass);z=mat2(cos(an),-sin(an),sin(an),cos(an))*z;z+=.004*vec2(noise(p*5.+time)-.5,noise(p*5.-time)-.5)*(1.+4.*mid);
  vec3 c=texture(prev,z/vec2(res.x/res.y,1.)+.5).rgb;c=c*(mode<.5||mode>2.5?.70:.90)-.006;c=mix(c,c.gbr,.02);
  float r=length(p),th=atan(p.y,p.x);vec3 add=vec3(0);
  if(mode<.5||mode>2.5){ // the skull keeps time with its jaw
    float yw=.42*sin(time*.37)+.10*snare*sign(sin(time*5.)),nod=.10*kick-.05+.06*sin(time*.6);float D=2.55-.22*kick;vec3 ro=vec3(0,-.10,D),rd=normalize(vec3(p*vec2(1.02,1.02),-1.72));
    mat3 M=mat3(cos(yw),0,sin(yw),0,1,0,-sin(yw),0,cos(yw))*mat3(1,0,0,0,cos(nod),-sin(nod),0,sin(nod),cos(nod));ro=(ro-vec3(0,-.13,0))*M+vec3(0,-.03,0);rd=rd*M;
    float t=D-1.05,h=1.;for(int i=0;i<54;i++){h=skull(ro+rd*t);if(h<.0015||t>D+1.)break;t+=h*.85;}
    if(h<.012){vec3 x=ro+rd*t;vec2 e=vec2(.004,0);vec3 n=normalize(vec3(skull(x+e.xyy)-skull(x-e.xyy),skull(x+e.yxy)-skull(x-e.yxy),skull(x+e.yyx)-skull(x-e.yyx)));
      float ao=clamp(.25+skull(x+n*.05)*7.+skull(x+n*.13)*3.,0.,1.);vec3 K=normalize(vec3(-.55,.75,.75))*M,F=normalize(vec3(.95,-.1,-.25))*M;
      float kd=max(dot(n,K),0.),rim=pow(max(dot(n,F),0.),1.3);float sh=1.;float tt=.04;for(int i=0;i<10;i++){float r=skull(x+K*tt+n*.01);sh=min(sh,.5+9.*r/tt);tt+=clamp(r,.03,.14);if(tt>.9)break;}sh=clamp(sh,0.,1.);
      vec3 bone=mix(vec3(1),hue,.62)*(.75+.35*noise(x.xy*9.+x.z*7.));add+=bone*ao*(kd*sh*(.75+.65*bass)+.05)+hue2*rim*ao*(.55+1.2*snare)+hue2*.25*pow(1.-max(dot(n,-rd),0.),3.);
      vec3 E=vec3(abs(x.x),x.yz)-vec3(.147,-.005,.22);add+=hue2*exp(-dot(E,E)*150.)*(.25+2.2*kick);c*=0.;}
    else c*=.96;
  }
  if(mode>.5&&mode<1.5||mode>2.5){float R=.30+.10*bass;float v=w(fract(th/6.2831853+.5));float dd=abs(r-R-v*.22);add+=mix(hue,hue2,.5+.5*sin(th*3.+time))*smoothstep(.012,.0,dd)*(1.1+kick);
    float ry=pow(abs(sin(th*9.+time*.6)),40.)*smoothstep(.45,.9,r+air*.5)*air;add+=hue2*ry*.8;}
  if(mode>.5&&mode<1.5){float y=abs(p.y-w(q.x)*.30);add+=hue*smoothstep(.008,.0,y)*.6;}
  if(mode>1.5&&mode<2.5){vec2 g=q;g.x+=.02*snare*(hash(vec2(floor(q.y*30.),floor(time*20.)))-.5)*4.;vec4 t=texture(card,vec2(g.x,1.-g.y));c=mix(c*.4,t.rgb*mix(vec3(1),hue*1.4,.25),.8)*(.7+.5*bass);}
  o=vec4(clamp(c+add,0.,1.),1.);}`;
export const DOWN=`#version 300 es
precision highp float;uniform sampler2D T;uniform vec2 px;uniform float first;out vec4 o;
void main(){vec2 u=gl_FragCoord.xy*px*2.;vec2 t=px;vec3 s=texture(T,u).rgb*4.;s+=texture(T,u+t*vec2(1,1)).rgb+texture(T,u+t*vec2(-1,1)).rgb+texture(T,u+t*vec2(1,-1)).rgb+texture(T,u+t*vec2(-1,-1)).rgb;s/=8.;if(first>.5){float l=max(s.r,max(s.g,s.b));s*=smoothstep(.15,2.2,l)*.85+.15;s=min(s,vec3(18.));}o=vec4(s,1);}`;
export const UP=`#version 300 es
precision highp float;uniform sampler2D T;uniform vec2 px;uniform float gain;out vec4 o;
void main(){vec2 u=gl_FragCoord.xy*px;vec2 t=px;vec3 s=vec3(0);s+=texture(T,u+t*vec2(-1,0)).rgb+texture(T,u+t*vec2(1,0)).rgb+texture(T,u+t*vec2(0,1)).rgb+texture(T,u+t*vec2(0,-1)).rgb;s*=2.;s+=texture(T,u+t*vec2(.5,.5)).rgb+texture(T,u+t*vec2(-.5,.5)).rgb+texture(T,u+t*vec2(.5,-.5)).rgb+texture(T,u+t*vec2(-.5,-.5)).rgb;o=vec4(s/12.*gain,1);}`;
export const POST=COMMON+`
uniform sampler2D T,B;uniform vec2 res;uniform float time,smear,bloom,ca,exposure,grain,fade;out vec4 o;
vec3 film(vec3 x){x*=.78;return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 u=gl_FragCoord.xy/res;vec2 c=u-.5;vec3 s=vec3(0);
  if(abs(smear)>.0008){float j=hash(gl_FragCoord.xy+time);for(int i=0;i<14;i++){float k=(float(i)+j)/14.-.5;s+=texture(T,vec2(clamp(u.x+smear*k,0.,1.),u.y)).rgb;}s/=14.;}
  else{vec2 k=c*dot(c,c)*ca;s=vec3(texture(T,u+k).r,texture(T,u).g,texture(T,u-k).b);}
  s+=texture(B,u).rgb*bloom;s*=exposure;s*=1.-dot(c,c)*.95;
  s=film(s);s=pow(s,vec3(1./2.2));float l=dot(s,vec3(.3,.6,.1));s=mix(vec3(l),s,1.08);
  float g=hash(gl_FragCoord.xy+fract(time*7.3)*417.)+hash(gl_FragCoord.xy*1.3+fract(time*3.1)*231.)-1.;s+=g*grain*(1.-l*.7);
  o=vec4(s*fade,1);}`;
// motes, rain and sparks, placed in the room and hidden behind what stands in front of them
// it runs at you: one picture of the run over the whole view, lit by whatever room you are in
export const LUNGE=COMMON+`
uniform sampler2DArray Fg;uniform vec2 res,tanF,off;uniform float i,zoom,roll;uniform vec3 K[3];out vec4 o;
void main(){vec2 p=(gl_FragCoord.xy/res*2.-1.)*tanF+off;float c=cos(roll),s=sin(roll);p=vec2(p.x*c-p.y*s,p.x*s+p.y*c)/zoom;
  vec2 q=p/1.19175*.5+.5;q.y=1.-q.y;if(q.x<0.||q.y<0.||q.x>1.||q.y>1.){o=vec4(0);return;}
  vec4 t=texture(Fg,vec3(q,i));vec3 l=pow(t.rgb,vec3(2.2));l*=l/(l+.10)*1.25;o=vec4(K[0]*l.r+K[1]*l.g+K[2]*l.b,t.a);}`;
export const PVS=`#version 300 es
precision highp float;layout(location=0)in vec4 a;layout(location=1)in vec4 b;uniform sampler2D D;uniform vec2 tanF;uniform float yaw,pitch,size,streak;uniform vec3 off;out vec4 v;
uniform vec2 HALF;uniform float fish,yawIn;
void main(){vec3 p=a.xyz+b.xyz*streak*(a.w<0.?1.:0.);vec3 q=p-off;float r=length(p);vec3 d=p/r;vec2 u=vec2(atan(d.x,d.z)/HALF.x*.5+.5,.5-asin(clamp(d.y,-1.,1.))/HALF.y*.5);
  float z=.3*exp((1.-textureLod(D,u,0.).r)*6.9077553);float vis=r<z*1.03&&abs(u.x-.5)<.5?1.:0.;
  float cp=cos(pitch),sp=sin(pitch);q=vec3(q.x,q.y*cp-q.z*sp,q.y*sp+q.z*cp);float cy,sy;
  if(fish>0.){cy=cos(yawIn);sy=sin(yawIn);q=vec3(q.x*cy-q.z*sy,q.y,q.x*sy+q.z*cy);float R=length(q),g=acos(clamp(q.z/R,-1.,1.)),th=g<1.0805?atan(g/1.2):.733-log(max(1.-(g-1.0805)/.42,.01))/5.17;q=vec3(q.xy/max(length(q.xy),1e-5)*sin(th),cos(th))*R;}
  cy=cos(yaw);sy=sin(yaw);q=vec3(q.x*cy-q.z*sy,q.y,q.x*sy+q.z*cy);
  gl_Position=vec4(q.x/tanF.x,q.y/tanF.y,0.,q.z);if(q.z<.05)gl_Position=vec4(2,2,2,1);gl_PointSize=clamp(size*abs(a.w)/max(q.z,.1),1.,size*.5);v=vec4(vec3(1),b.w*vis);}`;
export const PFS=`#version 300 es
precision highp float;in vec4 v;uniform vec3 col;uniform float round_;out vec4 o;void main(){float k=1.;if(round_>.5){vec2 c=gl_PointCoord-.5;k=smoothstep(.5,.0,length(c));k*=k;}o=vec4(col*v.a*k,1.);}`;
