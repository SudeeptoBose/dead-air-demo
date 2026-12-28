import {TRACKS,Audio} from './audio.js';
import {VS,LUNGE,SCENE,FEED,PROG,DOWN,UP,POST,PVS,PFS} from './gl.js';
const $=s=>document.querySelector(s),clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x,mix=(a,b,t)=>a+(b-a)*t,R=(a=1,b=0)=>b+Math.random()*(a-b),D2R=Math.PI/180,TURN=2*Math.PI/3;
const ORDER=['corridor','tower','booth'],TITLE={corridor:'Corridor',tower:'Tower',booth:'Booth'};
const store=(k,v)=>{try{if(v===undefined)return localStorage.getItem('deadair-'+k);localStorage.setItem('deadair-'+k,v)}catch{return null}};
const calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
const S={pos:0,scene:0,swing:null,drag:null,auto:true,soft:store('soft')?store('soft')=='1':calm,look:[0,0],aim:[0,0],vel:0,fade:1,time:0,lastSwing:0,lastCue:-1,started:false,scale:1};
const au=new Audio();

/* ---------- picture ---------- */
const cv=$('#view'),gl=cv.getContext('webgl2',{antialias:false,alpha:false,depth:false,powerPreference:'high-performance',preserveDrawingBuffer:location.hash=='#test'});
if(!gl){document.body.classList.add('nogl')}
const hdr=gl&&(gl.getExtension('EXT_color_buffer_float')||gl.getExtension('EXT_color_buffer_half_float'));gl&&gl.getExtension('OES_texture_float_linear');
function program(v,f){const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS)&&!gl.isContextLost())console.error(gl.getShaderInfoLog(h));gl.attachShader(p,h)}
  gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS)&&!gl.isContextLost())console.error(gl.getProgramInfoLog(p));const u={};for(let i=0,n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i<n;i++){const a=gl.getActiveUniform(p,i),k=a.name.replace('[0]','');u[k]=gl.getUniformLocation(p,a.name)}
  gl.useProgram(p);for(const[k,n]of Object.entries(UNIT))if(u[k])gl.uniform1i(u[k],n);return{p,u}}
const UNIT={Fg:12,L:0,C:1,D:2,M:3,prog:4,feeds:5,osd:6,prev:7,wave:8,card:9,T:10,B:11};
let P={},px1;
function tex(w,h,int,fmt,type,filter=gl.LINEAR){const t=gl.createTexture();gl.activeTexture(gl.TEXTURE15);gl.bindTexture(gl.TEXTURE_2D,t);if(w)gl.texImage2D(gl.TEXTURE_2D,0,int,w,h,0,fmt,type,null);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,filter);for(const k of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);return t}
function target(w,h,float){const t=float&&hdr?tex(w,h,gl.RGBA16F,gl.RGBA,gl.HALF_FLOAT):tex(w,h,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE);const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);gl.clearColor(0,0,0,1);gl.clear(gl.COLOR_BUFFER_BIT);return{t,f,w,h}}
const free=o=>{if(o){gl.deleteTexture(o.t);gl.deleteFramebuffer(o.f)}};
const bind=(u,t,k=gl.TEXTURE_2D)=>{gl.activeTexture(gl.TEXTURE0+u);gl.bindTexture(k,t)};
const into=o=>{gl.bindFramebuffer(gl.FRAMEBUFFER,o?o.f:null);gl.viewport(0,0,o?o.w:cv.width,o?o.h:cv.height)};
const tri=()=>{gl.bindVertexArray(null);gl.drawArrays(gl.TRIANGLES,0,3)};
let main_,chain=[],W=0,H=0,progA,progB,feeds,waveT,cardT,osdT,pvao,pbuf;
const PW=640,PH=480,FW=1152,FH=864;
function size(){const dpr=Math.min(devicePixelRatio||1,1.6),w=Math.max(2,Math.round(innerWidth*dpr*S.scale)),h=Math.max(2,Math.round(innerHeight*dpr*S.scale));if(w==W&&h==H)return;W=cv.width=w;H=cv.height=h;free(main_);chain.forEach(free);chain=[];main_=target(W,H,true);let a=W,b=H;for(let i=0;i<6&&Math.min(a,b)>16;i++){a=Math.max(1,a>>1);b=Math.max(1,b>>1);chain.push(target(a,b,true))}}
const G={};  // the three rooms
function room(name,meta){
  const B=meta.basis,dot=(v,k)=>v[0]*B[k]+v[1]*B[k+1]+v[2]*B[k+2],loc=v=>[dot(v,0),dot(v,3),dot(v,6)],at=v=>loc(v.map((x,i)=>x-meta.cam[i]));
  const gs=meta.groups.map(g=>g[0]),mine=gs.map((g,i)=>/^(m\d|crt|bill)$/.test(g)?i:-1).filter(i=>i>=0);
  const r=G[name]={name,meta,loc,at,groups:gs,own:[mine[0],mine[mine.length-1]+1],E:new Float32Array(24),W:new Float32Array(72),v:{},on:{},So:new Float32Array(27),Sx:new Float32Array(27),Sy:new Float32Array(27),Sk:new Float32Array(36),Sp:new Float32Array(9),NS:meta.screens.length,loaded:0,fig:-1};
  meta.groups.forEach((g,i)=>{r.E[i]=g[1];r.v[g[0]]=0});
  meta.screens.forEach(([x,y,z,a,b,g,w,h],i)=>{const[ca,sa,cb,sb,cg,sg]=[Math.cos(a),Math.sin(a),Math.cos(b),Math.sin(b),Math.cos(g),Math.sin(g)];
    const X=[cg*cb,sg*cb,-sb],Z=[cg*sb*ca+sg*sa,sg*sb*ca-cg*sa,cb*ca];r.So.set(loc([x-meta.cam[0],y-meta.cam[1],z-meta.cam[2]]),i*3);r.Sx.set(loc(X.map(v=>v*w)),i*3);r.Sy.set(loc(Z.map(v=>v*h)),i*3)});
  r.C=tex(1,1,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE);r.D=tex(1,1,gl.R8,gl.RED,gl.UNSIGNED_BYTE,gl.NEAREST);{let a=9,b=-9,c=9,d=-9;for(const[x,y,z]of meta.screens){const v=[x-meta.cam[0],y-meta.cam[1],z-meta.cam[2]],l=Math.atan2(v[0],v[1]),h=Math.asin(v[2]/Math.hypot(...v));a=Math.min(a,l);b=Math.max(b,l);c=Math.min(c,h);d=Math.max(d,h)}const w=(b-a)/2+.12;r.wall=[(a+b)/2,(c+d)/2,w,w*.75]}r.M=tex(1,1,gl.R8,gl.RED,gl.UNSIGNED_BYTE);return r}
const small=()=>Math.min(screen.width,screen.height)<700||(navigator.deviceMemory||8)<4||gl.getParameter(gl.MAX_TEXTURE_SIZE)<4096||(location.hash=='#test'&&!location.search);
async function picture(dir,n){const r=await fetch(`${dir}/${n}.webp`);if(!r.ok)throw Error(n);return createImageBitmap(await r.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none'})}
async function loadRoom(r,dir){
  const flat=async(k,n,int,fmt)=>{const b=await picture(dir,`${r.name}_${n}`);gl.activeTexture(gl.TEXTURE15);gl.bindTexture(gl.TEXTURE_2D,r[k]);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texImage2D(gl.TEXTURE_2D,0,int,fmt,gl.UNSIGNED_BYTE,b);b.close()};
  await Promise.all([flat('C','color',gl.RGBA8,gl.RGBA),flat('D','depth',gl.R8,gl.RED),flat('M','mask',gl.R8,gl.RED)]);
  const q=r.groups.map((g,i)=>i);
  const lamp=async()=>{while(q.length){const i=q.shift(),b=await picture(dir,`${r.name}_${r.groups[i]}`);
    if(!r.L){r.L=gl.createTexture();gl.activeTexture(gl.TEXTURE14);gl.bindTexture(gl.TEXTURE_2D_ARRAY,r.L);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,1,gl.R8,b.width,b.height,r.groups.length);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D_ARRAY,k,gl.LINEAR);for(const k of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D_ARRAY,k,gl.CLAMP_TO_EDGE)}
    gl.activeTexture(gl.TEXTURE14);gl.bindTexture(gl.TEXTURE_2D_ARRAY,r.L);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,i,b.width,b.height,1,gl.RED,gl.UNSIGNED_BYTE,b);b.close();r.on[r.groups[i]]=S.time+.001;r.loaded++}};
  await Promise.all([lamp(),lamp(),lamp()]);
  const F=r.meta.fig;if(F){const f=F.e.map((_,i)=>i),one=async()=>{while(f.length){const i=f.shift(),b=await picture(dir,(r.name=='booth'?'bfig_':'fig_')+String(i).padStart(2,'0'));
    if(!r.F){r.F=gl.createTexture();gl.activeTexture(gl.TEXTURE13);gl.bindTexture(gl.TEXTURE_2D_ARRAY,r.F);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,1,gl.R8,b.width,b.height,F.e.length);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D_ARRAY,k,gl.LINEAR);for(const k of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D_ARRAY,k,gl.CLAMP_TO_EDGE)}
    gl.activeTexture(gl.TEXTURE13);gl.bindTexture(gl.TEXTURE_2D_ARRAY,r.F);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,i,b.width,b.height,1,gl.RED,gl.UNSIGNED_BYTE,b);b.close()}};await Promise.all([one(),one()]);r.figs=true}}

/* ---------- lamps: what each one does with the music ---------- */
const TINT={t:[.80,1,.86],crt:[.55,1,.72],exit:[1,.07,.03],moon:[.42,.60,1],back:[1,.92,.78],f:[1,.05,.03],bill:[1,1,1],street:[.70,.86,1],mint:[.16,.86,.58],pale:[.68,.80,.88],sky:[.42,.56,.86],a:[1,.06,.04],neon:[1,.07,.17],end:[1,.10,.05],desk:[1,.14,.05],m:[.55,1,.75]};
// the side rooms: a cold, sick green on the left, a colder white on the right
const ROOM=[[.62,1,.72],[.66,.90,1]];
const HUES=[[[1,.14,.10],[1,.80,.42]],[[.12,.75,1],[1,.42,.12]],[[.55,1,.25],[1,.12,.35]],[[.9,.9,1],[1,.3,.15]]];
let hue=HUES[0];const pulses=[],ev={bolt:-9,back:-9,at:0,step:0,bar:-9,cut:null,slam:-9,came:0,where:null,fin:null,peek:-9,snare:-9,flashes:0,seed:1,spark:0,pose:0,stage:0},hold={};
const flick=(t,s,rate=1)=>{if(S.soft)return 1;const x=Math.sin(t*13.1*rate+s*7)*Math.sin(t*7.3*rate+s*3.1)*Math.sin(t*3.7*rate+s);return x>.12?0:1};
/* The song is pulled apart into signals, and every lamp listens to one of them. k: kick, s: snare, h: hat; k0 is every other
   kick, k1 the ones between. b, m, a follow how loud the bass, the middle and the top are. */
const sig={k:0,k0:0,k1:0,s:0,s0:0,s1:0,h:0,h0:0,h1:0,h2:0,b:0,m:0,a:0},FALL={k:.16,k0:.26,k1:.26,s:.15,s0:.30,s1:.30,h:.06,h0:.12,h1:.12,h2:.20};
function listen(dt){for(const k in FALL)sig[k]*=Math.exp(-dt/FALL[k]);const up=(k,v)=>{sig[k]=Math.max(sig[k],v)};
  if(au.kick){up('k',au.kick);up('k'+au.kicks%2,au.kick)}if(au.snare){up('s',au.snare);up('s'+au.snares%2,au.snare)}if(au.hat){up('h',au.hat);up('h'+au.hats%3,au.hat)}sig.b=au.env[0];sig.m=au.env[2];sig.a=au.env[4]}
const RG=[1.35,1.9,2.4,3.4,4.,5.4,6.,6.6],TG=[1.1,2.6,1.6,3.],TOW=.88;
let life=0; // 0: nothing plays and the building is dark. 1: it is awake
function lamps(dt,t){
  const mid=au.env[2],soft=S.soft,on=au.playing;life+=((on?1:0)-life)*(1-Math.exp(-dt/(on?.12:.55)));const F=ev.fin,li0=F?F.lit:life,off=F?0:1-life;listen(dt);
  if(au.kick)pulses.push([t,au.kick,au.kicks]);while(pulses.length&&t-pulses[0][0]>1.6)pulses.shift();
  const set=(r,n,x,up=.010,dn=.07)=>{const g=G[r];if(!(n in g.v))return;if(soft){up=.075;dn=.30;x=x*.7}if(ev.cut){x*=soft?.25:n=='exit'?.2:0;dn=Math.max(dn,.13)}else if(F&&F.e<HEART[0])dn=.2;const e=g.v[n];g.v[n]=e+(x-e)*(1-Math.exp(-dt/(x>e?up:dn)))};
  // now and then, in the silence, one thing twitches
  const beat=Math.floor(t/7),q=t/7-beat,odd=(beat*7919)%5,tw=q<.05&&flick(t,beat,2.6)?1:0;
  if(au.snare){ev.snare=t;ev.flashes++;if(ev.flashes%8==0)ev.seed=(ev.seed*1.7+3.1)%97;if(ev.flashes%8==4)ev.bolt=t}
  // the slam: what the lamps do in the second after a drop
  const bk=t-ev.slam,fl=F?F.lit:bk>2||bk<0?0:soft?.4*Math.exp(-bk/.5):bk>.07&&bk<.12?.15:Math.exp(-Math.max(0,bk-.12)/.42);

  /* One idea for every room: it stays dark, and each hit of the drums lights one place. Kick here, snare there, nothing else jumps. */
  /* corridor: left rooms on one kick, right rooms on the next, each light running down its own side */
  const pk=pulses[pulses.length-1];for(let i=0;i<8;i++){let v=0;if(pk&&pk[2]%2==i%2){const x=t-pk[0]-(i>>1)*.085;if(x>=0)v=pk[1]*Math.exp(-x/.17)}v=v*li0+off*(odd==2&&i==2?tw*.35:0);set('corridor','r'+i,v*RG[i],.008,.05)}
  // the ceiling tubes: one of the near three on every snare, all of them in a slam
  const n3=au.snares%3,TS=[(n3==0?.42:0)*sig.s+.30*fl,(n3==1?.50:0)*sig.s+.30*fl,(n3==2?.55:0)*sig.s+.35*fl,.12+.9*fl];for(let i=0;i<4;i++){let v=TS[i]*li0+(i==1?off*(.07+.30*(odd==0?tw:0)):0);set('corridor','t'+i,v*TG[i],.006,.045)}
  set('corridor','crt',G.corridor.lit||0,.03,.05);set('corridor','exit',(F?.24*F.lit:.24)+.35*sig.s*li0);set('corridor','moon',.32*li0+.75*off);
  set('corridor','back',(li0*((.75+.85*sig.s)*(1+.7*ev.at)+4.5*fl)+off*(odd==4?tw*1.4:.05)),.006,.09);

  /* tower: somebody is home. Even storeys on the kick, odd storeys on the snare, an ember left in both */
  for(let i=0;i<12;i++)set('tower','f'+i,((i%2?sig.s:sig.k0>sig.k1==(i%4==0)?sig.k:.25*sig.k)*TOW+.05*TOW+.05*TOW*sig.b)*li0+off*(i==6?.10*TOW*flick(t,8,.7):i==1&&odd==1?tw*.1*TOW:.003*TOW),.010,.06);
  const bo=t-ev.bolt,li=bo<.05?1:bo<.10?.2:bo<.17?.85:Math.exp(-(bo-.17)/.28)*.8;
  set('tower','sky',.06*li0+.12*off+(soft?.12:.45)*li*li0,.006,.04);set('tower','moon',.18*li0+.50*off);
  set('tower','mint',(.36+.45*sig.k1)*li0+.01*off);set('tower','pale',(.34+.42*sig.s1)*li0+.01*off);
  set('tower','street',li0*(.42-.30*sig.s)+off*(.30*flick(t,2,1.2)+.05),.02,.04);
  set('tower','bill',G.tower.lit||0,.02,.05);

  /* booth: the atrium goes red with the drums, left lamps then right lamps, and the heart beats with the kick */
  for(let i=0;i<6;i++)set('booth','a'+i,((i%2==au.kicks%2?.62*sig.k:0)+.06)*(1+.22*i)*li0+.75*fl*li0+off*(i==3?.35*(odd==3?tw:0):.015),.008,.05);
  set('booth','moon',.28*li0+.5*off);set('booth','neon',(.14+.75*Math.max(sig.k,fl))*li0+off*(odd==1?tw*.8:.015),.008,.07);set('booth','end',(.10+.60*sig.s+1.3*fl)*li0+.012*off,.006,.05);set('booth','desk',.55*li0,.02,.03);
  for(let i=0;i<9;i++)set('booth','m'+i,sets[i].lit,.012,.04);
  for(const r of Object.values(G))r.groups.forEach((g,i)=>{const o=r.on[g];let k=0;if(o){const x=S.time-o;k=x>.7?1:x<.08?.8:x<.2?.1:x<.32?.9:x<.4?.3:mix(.3,1,(x-.4)/.3)}
    const id=+g.slice(1);let c=TINT[g]||TINT[g.replace(/\d+$/,'')]||[1,1,1];if(/^r\d/.test(g))c=ROOM[id%2];else if(g=='bill'||g=='crt'||(/^m\d/.test(g)&&sets[id].hue))c=[.35+.65*hue[0][0],.35+.65*hue[0][1],.35+.65*hue[0][2]];
    const v=(r.v[g]||0)*k*(GAIN[g]??1);r.W[i*3]=c[0]*v;r.W[i*3+1]=c[1]*v;r.W[i*3+2]=c[2]*v})}
const GAIN={crt:.42,bill:.5,m0:.46,m1:.46,m2:.46,m3:.46,m4:.46,m5:.46,m6:.46,m7:.46,m8:.46},EXPO={corridor:1.8,tower:1.8,booth:2};

/* ---------- the one at the end of the corridor ---------- */
// One figure, no fidgeting. It stays far away for most of the song and is only close on the last visit
const FAR=[0,4,8,14,12],WALK=[0,4,1,3,2,4]; // its places in the corridor, 18 metres off to 3; the places of the one outside the booth
/* It only ever moves in a drop: the music winds down like a record somebody stopped, every lamp goes out, and when both slam back
   in on the first beat of the bar it is somewhere else. In the tower the slam shows it bent over you, for a blink. Drops happen only
   in the room you are looking at. A song without a known tempo keeps playing: there the lamps go on a snare and return on the next kick. */
function drops(t){
  if(!au.playing){ev.cut=null;ev.at=0;ev.where=null;return}
  const b=au.bar(),now=au.now(),d=au.live?0:au.dur,here=S.swing||S.drag?null:ORDER[near(Math.round(S.pos))],count=b?b.bar:Math.floor(au.snares/2);
  if(count<ev.bar-1){ev.bar=-9;ev.at=0;ev.came=count}
  if(here!=ev.where){ev.where=here;ev.came=count;ev.bar=-9}
  const next=count+1,p=d?now/d:0,stage=(next>=2)+(next>=5)+(p>.60)+(p>.84);
  if(ev.cut){const c=ev.cut;
    if(c.at!=null?now>=c.at-.012:(au.kick&&t-c.t>.30)||t-c.t>.95){ev.cut=null;ev.slam=t;ev.bar=next;
      if(c.r=='corridor')ev.at++;else if(c.r=='tower')ev.peek=t;else ev.step=(ev.step+1)%WALK.length;
      if(!calm&&au.src){au.sfx('land',S.soft?.5:1.2);if(!S.soft)au.sfx('scare',.42,.72)}}
    return}
  // out of sight it needs no show
  if(here!='corridor'&&!S.swing)ev.at=Math.max(ev.at,Math.min(3,(count>=2)+(count>=5)+(p>.60)));
  if(here!='booth'&&!S.swing&&WALK[ev.step]==4)ev.step=(ev.step+1)%WALK.length;
  if(!here||(d&&d-now<4))return;
  const due=here=='corridor'?stage>ev.at&&next-ev.came>=1:here=='tower'?next-ev.came>=2&&next-ev.bar>=6:next%2==0&&next-ev.came>=2&&next-ev.bar>=4;
  if(!due||(S.auto&&au.track.cues&&au.track.cues.includes(next)))return;
  if(b){if(b.in>=.75&&b.in<.88){ev.cut={r:here,at:next*b.sec,t};au.drop(next*b.sec)}}else if(au.snare)ev.cut={r:here,at:null,t}}
/* The end is always the same, in every room. The song plays out to its last note, everything goes black, a heart beats three times,
   and then it runs at you out of the dark. After that the next song starts one room further on. e is the time since the song ended. */
const HEART=[.40,1.12,1.70],RUN=2.15,FACE=.46,HOLD=1.0,AFTER=1.5;
au.onend=()=>{if(document.hidden)return next();S.drag=null;ev.fin={e:0,lit:0,i:-1,u:0,n:0,q:0,run:!(S.soft||calm)&&!!lungeT,say:0};au.still=true};
function next(){const F=ev.fin,i=TRACKS.indexOf(au.track);ev.fin=null;au.still=false;if(F&&S.auto&&!S.swing){S.pos=S.scene=near(Math.round(S.pos)+1);mark(S.pos)}start(i<0?au.track:TRACKS[(i+1)%TRACKS.length])}
addEventListener('visibilitychange',()=>{if(document.hidden&&ev.fin)next()});
function finale(dt){const F=ev.fin;if(!F)return;F.e+=dt;F.lit=0;F.i=-1;
  if(!F.run){if(F.e>1.8)next();return}
  while(F.n<3&&F.e>=HEART[F.n])au.heart(.48+.12*F.n++);
  const x=F.e-RUN;if(x<0)return;
  if(F.q==0){F.q=1;au.sfx('land',1.3)}if(F.q==1&&x>=FACE-.29){F.q=2;au.sfx('scare',2.1)}
  if(x<FACE+HOLD){F.u=clamp(x/FACE);F.i=Math.min(13,Math.floor(F.u*13.99));F.h=Math.max(0,x-FACE);F.lit=x<.10?1:x<.16?.12:F.u<1?.85:.95-.25*F.h+.12*Math.sin(F.h*31)*Math.sin(F.h*17)}
  else if(x>FACE+HOLD+AFTER)next()}
function company(t){
  const r=G.corridor,B=G.booth,on=au.playing;r.fig=-1;B.fig=ev.fin||!B.figs?-1:on?WALK[ev.step]:Math.floor(t/14)%2;if(!r.figs||ev.fin)return;
  if(on)r.fig=FAR[ev.at];else if(Math.floor(t/7)*7919%5==4&&t/7%1<.05)r.fig=0}
// the frames of the run, with the light from above, from below and from behind in red, green and blue
let lungeT=null;const LK={corridor:[[.50,.58,.47],[.19,.24,.18],[.95,.95,.85]],tower:[[.42,.50,.62],[.20,.09,.09],[.8,.08,.05]],booth:[[.27,.12,.12],[.42,.50,.46],[1.2,.09,.06]]};
async function loadLunge(dir){let T=null;const f=Array.from({length:14},(_,i)=>i),one=async()=>{while(f.length){const i=f.shift(),b=await picture(dir,'lunge_'+String(i).padStart(2,'0'));gl.activeTexture(gl.TEXTURE13);
    if(!T){T=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D_ARRAY,T);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,1,gl.RGBA8,b.width,b.height,14);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D_ARRAY,k,gl.LINEAR);for(const k of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D_ARRAY,k,gl.CLAMP_TO_EDGE)}
    gl.bindTexture(gl.TEXTURE_2D_ARRAY,T);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,i,b.width,b.height,1,gl.RGBA,gl.UNSIGNED_BYTE,b);b.close()}};
  await Promise.all([one(),one()]);lungeT=T}
function drawLunge(tanF,t){
  const F=ev.fin,room=ORDER[near(Math.round(S.pos))],pk=t-ev.peek;let i=-1,lit=0,zoom=1,sh=0,u=1;
  if(F&&F.i>=0){i=F.i;u=F.u;lit=F.lit;const h=F.h;zoom=.98+.14*(1-Math.exp(-h/.30))+.10*h;sh=u<1?.012:.030*Math.exp(-h/.35)+.010}
  else if(!F&&room=='tower'&&!S.soft&&!calm&&!S.swing&&(pk>=0&&pk<.10||pk>.17&&pk<.30)){i=pk<.10?8:9;lit=.75;zoom=1.25;u=.35}
  if(i<0||!lungeT||lit<.004)return;
  const g=P.lunge,U=g.u;gl.useProgram(g.p);bind(12,lungeT,gl.TEXTURE_2D_ARRAY);gl.uniform2f(U.res,W,H);gl.uniform2fv(U.tanF,tanF);gl.uniform1f(U.i,i);gl.uniform1f(U.zoom,zoom);gl.uniform1f(U.roll,(room=='tower'?-.42:room=='booth'?.10:-.05)+sh*2*Math.sin(t*53));const lo=F?.15*u*u*u:0,rl=room=='tower'?-.42:0;gl.uniform2f(U.off,sh*Math.sin(t*71)-lo*Math.sin(rl)*-1,sh*Math.sin(t*89+1)-lo*Math.cos(rl));
  const K=LK[room],a=mix(.10,1,u*u*u)*lit*LIT,c=mix(1.3,.8,u)*lit*LIT;gl.uniform3fv(U.K,[...K[0].map(v=>v*a),...K[1].map(v=>v*a),...K[2].map(v=>v*c)]);
  gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);tri();gl.disable(gl.BLEND)}
const LIT=2.3;

/* ---------- the nine sets in the booth ---------- */
const sets=Array.from({length:9},(_,i)=>({p:0,lit:0,hue:false,view:1+(i*5)%8,st:0,roll:0,hit:0}));
const HEAR=['k','s','k','s','k','s','k','s','k'],ROUND=[3,1,0,2,4,8,7,5,6].map((v,i,a)=>a.indexOf(i));let show='feeds';
function programme(dt,t){
  const on=au.playing,b=au.bar(),bar=b?b.bar:Math.floor(t/2.4),r=G.booth,L=['feeds','round','feeds','wall','split','feeds','faces','wall'];
  show=on?L[Math.floor(bar/2)%8]:'off';const cut=on&&b&&bar%4==3&&b.in>.86; // everything drops out just before the phrase turns
  for(let i=0;i<9;i++){const s=sets[i],x=sig[HEAR[i]];let p=0,kind=1,st=.04;s.hue=false;
    if(x>.8&&s.hit<=.8&&on){s.view=s.view%8+1;s.st=.9}s.hit=x;s.st*=Math.exp(-dt/.07);
    if(show=='feeds')p=.22+.60*x;
    if(show=='round'){const n=au.hats%9,k=(ROUND[i]-n+9)%9;p=k==0?.95:k==8?.4:.08;kind=(i+Math.floor(bar))%3==0?0:1}
    if(show=='split'){const m=(i+au.snares)%2;p=m?.60+.25*sig.k:.04;kind=m&&i%3==0?0:1}
    if(show=='faces'){kind=0;p=.20+.65*(i%2?sig.k:sig.s)}
    if(show=='wall'){kind=3;p=.45+.40*sig.k}
    if(i==0&&show!='wall'&&show!='split'){kind=0;p=.42+.40*sig.k}
    if((cut||ev.cut)&&!S.soft)p=0;if(ev.fin){kind=1;st=.85;p=.7*ev.fin.lit}else if(!on){kind=1;st=i==6?.97:.6;p=i==6?.10+.05*flick(t,3,2):0}
    if(S.soft)p=p*.65+(on?.12:0);s.p+=(p-s.p)*(1-Math.exp(-dt/(S.soft?(p>s.p?.08:.28):p>s.p?.012:.04)));s.hue=kind!=1;s.lit=s.p*(kind==1?.62:.9);
    if(!s.roll&&on&&Math.random()<dt*.05)s.roll=.001;if(s.roll&&(s.roll+=dt*1.9)>=1)s.roll=0;
    r.Sk.set([kind==1?1+s.view/20:kind,Math.min(1,st+(S.soft?0:s.st)),kind==3?0:s.roll,i%4==1?1:.5],i*4);r.Sp[i]=s.p*(kind==1?.78:1.05)}
  const c=G.corridor;let cp=on?.38+.42*sig.k:.10+.05*flick(t,1,2);if(ev.fin)cp=.9*ev.fin.lit;if(ev.cut&&!S.soft)cp=0;c.p=(c.p||0)+(cp-(c.p||0))*(1-Math.exp(-dt/.03));c.Sp[0]=c.p;c.lit=c.p*(on?.9:.5);c.Sk.set([0,on?.04+(S.soft?0:.45*sig.s):.96,vroll,.5]);
  const w=G.tower;let wp=on?.16+.36*sig.k:.008;if(ev.fin)wp=.4*ev.fin.lit;if(ev.cut&&!S.soft)wp=0;w.p=(w.p||0)+(wp-(w.p||0))*(1-Math.exp(-dt/.05));w.Sp[0]=w.p;w.lit=w.p;w.Sk.set([2,0,0,1])}

/* ---------- things in the air ---------- */
const NP=2600,pd=new Float32Array(NP*8*2);const air={corridor:[],tower:[],booth:[]},sparks=[];
for(const r of['corridor','booth'])for(let i=0;i<240;i++){const z=r=='booth'?R(5,.5):R(16,.6);air[r].push([R(1.3,-1.3)*(r=='booth'?1.6:1),R(1.3,-1.3),z,R(1),R(6.28)])}
for(let i=0;i<1200;i++)air.tower.push([R(15,-15),R(15,-15),R(26),R(1)]); // you lie under it, so it falls all round you
function put(o,x,y,z,w,vx,vy,vz,b){pd[o]=x;pd[o+1]=y;pd[o+2]=z;pd[o+3]=w;pd[o+4]=vx;pd[o+5]=vy;pd[o+6]=vz;pd[o+7]=b}
function drawAir(r,cam,tanF,dt,t){
  const g=P.dust,u=g.u;gl.useProgram(g.p);gl.bindVertexArray(pvao);bind(2,r.D);gl.uniform2fv(u.tanF,tanF);gl.uniform1f(u.yaw,-cam.yaw);gl.uniform2fv(u.HALF,HALF[r.name]);gl.uniform1f(u.fish,cam.fish);gl.uniform1f(u.yawIn,-cam.yawIn);gl.uniform1f(u.pitch,cam.pitch);gl.uniform3fv(u.off,cam.off);gl.uniform1f(u.size,H*.012);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);gl.bindBuffer(gl.ARRAY_BUFFER,pbuf);
  let n=0;const flush=(mode,col,round,streak)=>{if(!n)return;gl.bufferSubData(gl.ARRAY_BUFFER,0,pd.subarray(0,n*8));gl.uniform3fv(u.col,col);gl.uniform1f(u.round_,round);gl.uniform1f(u.streak,streak);gl.drawArrays(mode,0,n);n=0};
  if(r.name!='tower'){const c=r.name=='corridor';for(const p of air[r.name]){p[0]+=Math.sin(t*.4+p[4])*.02*dt;p[1]+=(Math.sin(t*.3+p[4]*2)*.02-.012)*dt;if(p[1]<-1.35)p[1]=1.25;const v=c?(p[2]<2?r.v.t0*.8:r.v['r'+Math.min(7,Math.max(0,Math.floor((p[2]-2.8)/3.1)))]*.16+r.v.back*.03):r.v.a0*.3+r.v.m0*.35+r.v.desk*.2;put(n++*8,p[0],p[1],p[2],.25+p[3]*.5,0,0,0,(.02+v*.38)*(.3+p[3]))}flush(gl.POINTS,c?[.85,1,.9]:[.9,.95,1],1,0)}
  else{const lit=.10+r.v.sky*.9+r.v.bill*.25;for(const p of air.tower){p[2]-=11*dt;if(p[2]<-1.4){p[2]=26;p[0]=R(15,-15);p[1]=R(15,-15)}const a=r.loc([p[0],p[1],p[2]]),v=r.loc([.6,0,-11]);if(n+2>NP)break;const b=lit*(.25+p[3]*.5);put(n++*8,...a,1,...v,b);put(n++*8,...a,-1,...v,b*.2)}flush(gl.LINES,[.55,.68,.9],0,.026)}
  if(sparks.length){for(const p of sparks){if(p.r!=r.name||n+2>NP)continue;const b=p.l*p.l*5;put(n++*8,...p.x,1,...p.v,b);put(n++*8,...p.x,-1,...p.v,b*.3)}flush(gl.LINES,[1,.62,.26],0,-.022)}
  gl.disable(gl.BLEND)}
function moveSparks(dt,now){
  if(au.snare&&!S.soft&&au.playing&&now-ev.spark>2.2){ev.spark=now;const r=ORDER[S.scene],g=G[r];if(r=='booth'){const x=[R(1.4,-1.4),R(4,2.4),2.4];for(let i=0;i<34;i++){const a=R(6.28),v=R(2.4,.3);sparks.push({r,g,x:g.at(x),v:g.loc([Math.cos(a)*v,Math.sin(a)*v*.7,R(1.2,-1)]),l:R(1,.5)})}}}
  for(let i=sparks.length;i--;){const p=sparks[i],k=p.g.loc([0,0,-9.8*dt]);for(let j=0;j<3;j++){p.v[j]=p.v[j]*(1-.6*dt)+k[j];p.x[j]+=p.v[j]*dt}if((p.l-=dt*1.1)<=0)sparks.splice(i,1)}}

/* ---------- what the screens show ---------- */
const card=document.createElement('canvas');card.width=640;card.height=480;const osd=document.createElement('canvas');osd.width=FW;osd.height=FH;
const FONT='"Sofia Sans Extra Condensed",Impact,sans-serif';
const VIEWS=[null,['corridor',0,-.02,.62],['tower',0,.0,.78],['corridor',-.36,-.12,.42],['tower',-.12,-.38,.5],['corridor',0,.02,.24],['tower',.30,.20,.4],['booth',.05,.05,.7],['corridor',-.5,.0,.5]];
let cardFor='';
function drawCard(){const n=au.track?au.track.name:'Dead air';if(n==cardFor)return;cardFor=n;const x=card.getContext('2d');x.fillStyle='#000';x.fillRect(0,0,640,480);x.fillStyle='#fff';x.textAlign='center';let L=n.toUpperCase().split(/\s+/),rows=[];for(const w of L){const l=rows[rows.length-1];if(l&&(l+' '+w).length<11)rows[rows.length-1]=l+' '+w;else rows.push(w)}rows=rows.slice(0,3);const fs=Math.min(430/rows.length*1.02,230);x.textBaseline='middle';rows.forEach((l,i)=>{let f=fs;x.font=`900 ${f}px ${FONT}`;const w=x.measureText(l).width;if(w>590){f*=590/w;x.font=`900 ${f}px ${FONT}`}x.fillText(l,320,240+(i-(rows.length-1)/2)*fs*.86+f*.03)});bind(9,cardT);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,card)}
let osdAt=-9;function drawOsd(t){if(t-osdAt<1)return;osdAt=t;const x=osd.getContext('2d'),w=FW/3,h=FH/3,d=new Date();x.clearRect(0,0,FW,FH);x.fillStyle='#000';x.fillRect(0,0,FW,FH);x.fillStyle='#fff';x.font=`700 30px ${FONT}`;x.textBaseline='top';const tm=d.toTimeString().slice(0,8);
  VIEWS.forEach((v,i)=>{if(!v)return;const c=i%3*w,r=(2-Math.floor(i/3))*h;x.fillText('CAM 0'+i,c+26,r+20);x.fillText(tm,c+w-108,r+20);x.fillText(['','WARD B','STREET','WARD B DOOR','STREET LOW','WARD B END','NORTH FACE','BOOTH','WARD B WALL'][i],c+26,r+h-54);if(d.getSeconds()%2){x.beginPath();x.arc(c+w-124,r+35,6,0,7);x.fill()}});
  bind(6,osdT);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,osd);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false)}
let feedN=1,mode=0,jaw=0,vroll=0,vrollV=0;
const HALF={corridor:[Math.PI/3,42*D2R],tower:[Math.PI/3,42*D2R],booth:[Math.PI/2,60*D2R]}; // how much of the room each picture covers
function useRoom(u,r){gl.uniform2fv(u.HALF,HALF[r.name]);bind(0,r.L||px1,gl.TEXTURE_2D_ARRAY);bind(12,r.F||px1,gl.TEXTURE_2D_ARRAY);bind(1,r.C);bind(2,r.D);bind(3,r.M);gl.uniform3fv(u.W,r.W);gl.uniform1fv(u.E,r.E);gl.uniform1i(u.N,r.L?r.groups.length:0);gl.uniform2iv(u.own,r.own);gl.uniformMatrix3fv(u.basis,false,r.meta.basis);
  const f=r.meta.facade;gl.uniform1i(u.band,f?12:0);if(f){gl.uniform4f(u.fac,f.y,f.x0,f.bw,f.fh);gl.uniform3fv(u.fcam,r.meta.cam);gl.uniform1f(u.fseed,Math.floor(ev.seed*3));gl.uniform1f(u.fflick,.75)}
  const F=r.meta.fig,i=F?r.fig:-1;gl.uniform1f(u.figI,i);gl.uniform1f(u.figK,r.name=='corridor'&&i<12?.45:1);if(i>=0){gl.uniform4fv(u.figBox,F.box);gl.uniform2fv(u.figE,F.e[i]);gl.uniform2i(u.figG,...(r.name=='booth'?['end','neon']:['back','t0']).map(g=>r.groups.indexOf(g)))}}
function screens(dt,t){
  const b=au.bar(),beat=b?b.bar:Math.floor(t/2);mode=[0,0,3,1,0,3,2,1][Math.floor(beat/2)%8];if(show=='wall')mode=3;else if(show=='faces')mode=0;jaw+=((au.playing?au.env[1]*.9+au.kick:.12+.1*Math.sin(t*1.3))-jaw)*(1-Math.exp(-dt/.04));
  drawCard();drawOsd(t);bind(8,waveT);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,512,1,gl.RED,gl.UNSIGNED_BYTE,au.wave);
  [progA,progB]=[progB,progA];into(progA);const g=P.prog,u=g.u;gl.useProgram(g.p);bind(7,progB.t);gl.uniform2f(u.res,PW,PH);gl.uniform1f(u.time,t%900);gl.uniform1f(u.bass,au.env[0]);gl.uniform1f(u.mid,au.env[2]);gl.uniform1f(u.air,au.env[4]);gl.uniform1f(u.kick,kick);gl.uniform1f(u.snare,snare);gl.uniform1f(u.mode,mode);gl.uniform1f(u.jaw,jaw);gl.uniform3fv(u.hue,hue[0]);gl.uniform3fv(u.hue2,hue[1]);tri();
  const vis=Math.abs(near(S.pos)-2)<1||Math.abs(near(S.pos)-2)>2;
  if(vis){const g=P.feed,u=g.u;gl.useProgram(g.p);gl.bindFramebuffer(gl.FRAMEBUFFER,feeds.f);const n=S.swing?8:3;for(let i=0;i<n;i++){feedN=feedN%8+1;const v=VIEWS[feedN],r=G[v[0]];gl.viewport(feedN%3*FW/3,Math.floor(feedN/3)*FH/3,FW/3,FH/3);useRoom(u,r);gl.uniform2f(u.res,FW,FH);gl.uniform4f(u.view,v[1]+.10*Math.sin(t*.23+feedN*2),v[2],v[3],0);gl.uniform1f(u.time,t%97);gl.uniform1f(u.exposure,3.4);gl.uniform1f(u.noiseAmt,.06+.25*snare);tri()}}}
const near=p=>((p%3)+3)%3;
let kick=0,snare=0;

/* ---------- one frame ---------- */
const view={};
function lens(){const a=W/H;let hf=84*D2R,vf=2*Math.atan(Math.tan(hf/2)/a);const V=74*D2R;if(a<1.05||vf>V){vf=V;hf=2*Math.atan(Math.tan(vf/2)*a)}if(a>2){hf=96*D2R;vf=2*Math.atan(Math.tan(hf/2)/a)}return[Math.tan(hf/2),Math.tan(vf/2),hf]}
function draw(dt,t){
  if(!P.scene)return;screens(dt,t);
  const[tx,ty,hf]=lens(),z=1-(S.soft?.008:.035)*kick,tanF=[tx*z,ty*z],still=calm?0:1;
  const sway=[Math.sin(t*.31)*.012*still+S.look[0],Math.sin(t*.23+1)*.007*still+S.look[1]];
  into(main_);gl.clearColor(0,0,0,1);gl.clear(gl.COLOR_BUFFER_BIT);let ex=0,ws=0;
  const roll=clamp(S.vel*.010,-.03,.03)+(S.soft?0:.004*kick*(au.kicks%2?1:-1)),jamb=[.6,.7,.62].map(x=>x*(.3+.7*au.env[0]));
  for(let k=Math.round(S.pos)-1;k<=Math.round(S.pos)+1;k++){
    const r=G[ORDER[near(k)]],i=ORDER.indexOf(r.name),fish=r.name=='booth'?1:0,yawIn=fish?sway[0]*clamp(1-Math.abs(k-S.pos)*5):0,yaw=(k-S.pos)*TURN+sway[0]-yawIn;if(Math.abs(yaw)>TURN/2+hf/2+.03)continue;
    const m=r.name=='tower'?0:1,off=[(S.look[0]*.9+Math.sin(t*.31)*.018*still)*m,(-S.look[1]*.5+Math.sin(t*.27)*.010*still)*m,(-.02+.03*kick*still)*m];
    const w=clamp(1-Math.abs(k-S.pos));ex+=EXPO[r.name]*w;ws+=w;
    const g=P.scene,u=g.u;gl.useProgram(g.p);useRoom(u,r);bind(4,progA.t);bind(5,feeds.t);bind(6,osdT);gl.uniform2f(u.res,W,H);gl.uniform2fv(u.tanF,tanF);gl.uniform1f(u.yaw,yaw);gl.uniform1f(u.pitch,-sway[1]);gl.uniform1f(u.fish,fish);gl.uniform1f(u.yawIn,yawIn);gl.uniform1f(u.roll,roll);gl.uniform1f(u.time,t%500);gl.uniform3fv(u.off,off);
    gl.uniform1i(u.NS,r.NS);gl.uniform3fv(u.So,r.So);gl.uniform3fv(u.Sx,r.Sx);gl.uniform3fv(u.Sy,r.Sy);gl.uniform4fv(u.Sk,r.Sk);gl.uniform1fv(u.Sp,r.Sp);gl.uniform4fv(u.wall,r.wall);gl.uniform3fv(u.jamb,jamb);gl.uniform1f(u.glitch,(S.soft?.15:1)*clamp(snare*.8+.6*Math.abs(S.vel)*.2+(Math.sin(t*.9)*Math.sin(t*2.3)>.86?.5:0)));tri();
    drawAir(r,{yaw,pitch:sway[1],off,fish,yawIn},tanF,dt,t)}
  drawLunge(tanF,t);
  // glow
  gl.useProgram(P.down.p);gl.uniform1f(P.down.u.first,1);let src=main_;chain.forEach((c,i)=>{into(c);bind(10,src.t);gl.uniform2f(P.down.u.px,1/src.w,1/src.h);if(i==1)gl.uniform1f(P.down.u.first,0);tri();src=c});
  gl.useProgram(P.up.p);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);for(let i=chain.length-1;i>0;i--){const c=chain[i-1];into(c);bind(10,chain[i].t);gl.uniform2f(P.up.u.px,1/c.w,1/c.h);gl.uniform1f(P.up.u.gain,.85);tri()}gl.disable(gl.BLEND);
  into(null);const g=P.post,u=g.u;gl.useProgram(g.p);bind(10,main_.t);bind(11,chain[0].t);gl.uniform2f(u.res,W,H);gl.uniform1f(u.time,t%60);gl.uniform1f(u.smear,calm?0:clamp(S.vel*TURN*.012/hf,-.2,.2));gl.uniform1f(u.bloom,.085);gl.uniform1f(u.ca,.012+(S.soft?0:.03*snare));gl.uniform1f(u.exposure,ex/Math.max(ws,.001));gl.uniform1f(u.grain,.045);gl.uniform1f(u.fade,S.fade);tri()}

/* ---------- the rotator ---------- */
const DUR=1.3,HIT=.70;
const curve=x=>{const a=.15,y0=-.022;if(x<a)return y0*Math.sin(Math.PI/2*x/a)**2;if(x<HIT){const u=(x-a)/(HIT-a);return y0+(1-y0)*(u*u*(3-2*u)+.4*(u*u*u-u*u))}const v=(1-y0)*.4/(HIT-a),w=27;return 1+v/w*Math.exp(-(x-HIT)*10)*Math.sin(w*(x-HIT))};
function swing(to,from=S.pos){if(ev.fin)return;if(S.swing&&S.swing.free!==true)return;const whole=Math.abs(from-Math.round(from))<.001;S.swing={from,to,t:0,whole,dur:calm?1:whole?DUR*(Math.abs(to-from)>1.5?1.35:1):.62,hit:false};S.lastSwing=S.time;if(au.ctx&&!calm){if(whole)au.sfx('swing',au.playing?.55:.9,DUR/S.swing.dur);au.muffle(true,.12)}mark(near(Math.round(to)))}
const go=d=>{S.lastCue=-1;swing(Math.round(S.pos)+d)};
function goTo(i){const c=near(Math.round(S.pos));let d=i-c;if(d==2)d=-1;if(d==-2)d=1;if(d)swing(Math.round(S.pos)+d)}
function turn(dt){
  const p0=S.pos,w=S.swing;if(w){w.t+=dt/w.dur;const x=Math.min(1,w.t);
    if(calm){S.fade=Math.abs(x*2-1);if(x>.5)S.pos=w.to}
    else S.pos=w.whole?w.from+(w.to-w.from)*curve(x):w.from+(w.to-w.from)*(1+2.2*(x-1)**3+1.2*(x-1)**2);
    if(!w.hit&&x>(w.whole?HIT:.55)){w.hit=true;S.scene=near(Math.round(w.to));if(au.ctx&&!calm){if(w.whole)au.sfx('land',au.playing?.5:.8);au.muffle(false,.10)}}
    if(x>=1){S.pos=near(Math.round(w.to));S.swing=null;S.fade=1;S.scene=S.pos}}
  if(S.drag){S.pos=S.drag.p+S.drag.dx/innerWidth*.85}
  const v=(S.pos-p0)/Math.max(dt,.001);S.vel=Math.abs(v)>12||calm?0:v;
  if(S.auto&&au.playing&&!S.swing&&!S.drag){const b=au.bar(),c=au.track.cues,left=au.live?99:au.dur-au.now();
    if(left<7)return; // stay for the end
    if(b&&c){const now=au.now();for(const q of c)if(S.lastCue!=q&&now>=q*b.sec-DUR*HIT&&now<q*b.sec-.3){S.lastCue=q;swing(Math.round(S.pos)+1)}}
    else{const s=S.time-S.lastSwing;if(s>14&&(au.kick>.5||s>22))swing(Math.round(S.pos)+1)}}}

function tick(dt,t){S.time=t;au.tick(dt,t);kick=Math.max(kick*Math.exp(-dt/.11),au.kick);snare=Math.max(snare*Math.exp(-dt/.10),au.snare);turn(dt);finale(dt);
  const e=1-Math.exp(-dt/.35);for(const i of[0,1])S.look[i]+=(S.aim[i]*(calm?.4:1)-S.look[i])*e;
  if(!vrollV&&R(1)<dt*.12)vrollV=1;if(vrollV&&(vroll+=dt*2.6)>=1)vroll=vrollV=0;
  if(P.scene){drops(t);lamps(dt,t);company(t);programme(dt,t);moveSparks(dt,t)}if(!S.blind)draw(dt,t)}
let last=0;const pace={sum:0,n:0,was:0,from:1,done:false};
function loop(ms){requestAnimationFrame(loop);const t=ms/1000,raw=t-last;last=t;if(document.hidden)return;tick(Math.min(raw,.05),t);ui();
  // trade sharpness for smoothness when the graphics card can't keep up, and take it back if that did not help
  if(S.started&&raw<.2&&!pace.done){pace.sum+=raw;if(++pace.n>=90){const a=pace.sum/pace.n;pace.sum=pace.n=0;
    if(pace.was&&a>pace.was*.88){S.scale=pace.from;pace.done=true;size()}
    else if(a>1/45&&S.scale>.5){pace.was=a;pace.from=S.scale;S.scale=Math.max(.5,S.scale-.15);size()}else pace.was=0}}}

/* ---------- buttons ---------- */
const bPlay=$('#play'),list=$('#tracks'),rooms=[...document.querySelectorAll('[data-room]')];let own=null;
function mark(i){rooms.forEach((b,k)=>b.setAttribute('aria-pressed',k==i))}
function say(m){const n=$('#note');n.textContent=m;n.classList.add('on');clearTimeout(say.t);say.t=setTimeout(()=>n.classList.remove('on'),4200)}
function names(){const n=au.track;document.querySelectorAll('#tracks button').forEach(b=>b.setAttribute('aria-pressed',!!n&&b.dataset.n==n.name));$('#now').textContent=n?n.name:'';hue=HUES[Math.max(0,TRACKS.indexOf(n))]||HUES[3];if(n&&!TRACKS.includes(n))hue=HUES[3]}
async function start(tr){try{ev.fin=null;au.still=false;S.started=true;document.body.classList.add('go');S.lastCue=-1;$('#menu').open=false;await au.play(tr);names()}catch(e){console.error(e);say('That song would not play. Try an MP3 or WAV file.')}}
function toggle(){if(ev.fin)return next();if(!au.track)return start(TRACKS[0]);if(au.live){au.unmic();au.playing=false;au.track=TRACKS[0];au.pos=0;names();return}au.playing?au.pause():au.resume()}
let shown=null;function ui(){const go=au.playing||!!ev.fin;if(shown!==go){shown=go;bPlay.setAttribute('aria-label',shown?'Pause':'Play');bPlay.classList.toggle('on',shown)}const p=au.playing&&au.dur&&!au.live?au.now()/au.dur:0;$('#bar').style.transform=`scaleX(${clamp(p)})`}
TRACKS.forEach(t=>{const b=document.createElement('button');b.dataset.n=t.name;b.innerHTML='<b></b><i></i>';b.firstChild.textContent=t.name;b.lastChild.textContent=t.kind;b.onclick=()=>start(t);list.append(b)});
$('#begin').onclick=()=>start(TRACKS[0]);bPlay.onclick=toggle;
rooms.forEach((b,i)=>b.onclick=()=>goTo(i));
function soft(v){S.soft=v;store('soft',v?1:0);document.querySelectorAll('[data-soft]').forEach(b=>b.setAttribute('aria-pressed',v))}
document.querySelectorAll('[data-soft]').forEach(b=>b.onclick=()=>soft(!S.soft));soft(S.soft);
$('#auto').onclick=e=>{S.auto=!S.auto;e.currentTarget.setAttribute('aria-pressed',S.auto)};
const full=()=>{const d=document;d.fullscreenElement?d.exitFullscreen():d.documentElement.requestFullscreen?.().catch(()=>say('Full screen is blocked here.'))};$('#full').onclick=full;if(!document.fullscreenEnabled)$('#full').hidden=true;
$('#file').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(f)take(f)};
async function take(f){try{say('Reading your song');start(await au.file(f))}catch{say('That file would not open. Try an MP3 or WAV file.')}}
$('#mic').onclick=async()=>{try{await au.mic();S.started=true;document.body.classList.add('go');names();$('#menu').open=false;say('Listening to the room')}catch{say('The microphone is blocked here.')}};
if(!navigator.mediaDevices||(document.featurePolicy&&!document.featurePolicy.allowsFeature('microphone')))$('#mic').hidden=true;
addEventListener('dragover',e=>{e.preventDefault()});addEventListener('drop',e=>{e.preventDefault();const f=e.dataTransfer.files[0];if(f)take(f)});
addEventListener('keydown',e=>{if(e.target.closest('input')||e.metaKey||e.ctrlKey||e.altKey)return;const k=e.key.toLowerCase();if(k==' '){if(e.target.closest('button,summary'))return;e.preventDefault();S.started?toggle():start(TRACKS[0])}else if(k=='arrowright')go(1);else if(k=='arrowleft')go(-1);else if(k=='f')full();else if(k=='h')document.body.classList.toggle('bare');else if('123'.includes(k))start(TRACKS[k-1])});
let idleT;const wake=()=>{document.body.classList.remove('idle');clearTimeout(idleT);idleT=setTimeout(()=>{if(au.playing&&!document.querySelector('#ui :focus-visible')&&!$('#menu').open)document.body.classList.add('idle')},3200)};
for(const k of['pointermove','pointerdown','keydown'])addEventListener(k,wake);
addEventListener('pointermove',e=>{if(S.drag){S.drag.dx=e.clientX-S.drag.x;S.drag.v=S.drag.v*.6+.4*(e.clientX-S.drag.lx)/Math.max(1,e.timeStamp-S.drag.lt);S.drag.lx=e.clientX;S.drag.lt=e.timeStamp}else if(e.pointerType=='mouse')S.aim=[(e.clientX/innerWidth-.5)*.16,(.5-e.clientY/innerHeight)*.09]});
cv.addEventListener('pointerdown',e=>{if(S.swing||calm||ev.fin)return;$('#menu').open=false;cv.setPointerCapture(e.pointerId);S.drag={x:e.clientX,dx:0,p:S.pos,v:0,lx:e.clientX,lt:e.timeStamp}});
let touchX=0;if(calm){cv.addEventListener('pointerdown',e=>touchX=e.clientX);cv.addEventListener('pointerup',e=>{const d=e.clientX-touchX;if(Math.abs(d)>50)go(Math.sign(d))})}
const drop=()=>{const d=S.drag;if(!d)return;S.drag=null;const x=S.pos-d.p;if(Math.abs(d.dx)<4){S.pos=d.p;return}const to=d.p+(Math.abs(x)>.22||Math.abs(d.v)>.45?Math.sign(x||d.v):0);swing(to,S.pos)};
cv.addEventListener('pointerup',drop);cv.addEventListener('pointercancel',drop);
addEventListener('resize',()=>gl&&size());

/* ---------- begin ---------- */
async function boot(){
  if(!gl)return;P.scene=program(VS,SCENE);P.lunge=program(VS,LUNGE);P.feed=program(VS,FEED);P.prog=program(VS,PROG);P.down=program(VS,DOWN);P.up=program(VS,UP);P.post=program(VS,POST);P.dust=program(PVS,PFS);
  progA=target(PW,PH);progB=target(PW,PH);feeds=target(FW,FH);waveT=tex(512,1,gl.R8,gl.RED,gl.UNSIGNED_BYTE);cardT=tex(1,1,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE);osdT=tex(1,1,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE);
  px1=gl.createTexture();gl.activeTexture(gl.TEXTURE14);gl.bindTexture(gl.TEXTURE_2D_ARRAY,px1);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,1,gl.R8,1,1,1);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  pvao=gl.createVertexArray();gl.bindVertexArray(pvao);pbuf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,pbuf);gl.bufferData(gl.ARRAY_BUFFER,pd.byteLength,gl.DYNAMIC_DRAW);for(const i of[0,1]){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,4,gl.FLOAT,false,32,i*16)}gl.bindVertexArray(null);
  const meta=await(await fetch('scenes.json')).json();for(const n of ORDER)room(n,meta[n]);size();mark(0);document.fonts?.load(`900 40px ${FONT}`).then(()=>cardFor='').catch(()=>{});
  if(location.hash!='#test')requestAnimationFrame(loop);const dir=small()?'s':'p';
  try{await loadRoom(G.corridor,dir);document.body.classList.add('ready');await loadRoom(G.tower,dir);await loadRoom(G.booth,dir);await loadLunge(dir)}catch(e){console.error(e);say('Part of the picture did not load. Reload the page to try again.')}
  S.all=true}
cv.addEventListener('webglcontextlost',e=>{e.preventDefault();say('The graphics card stopped. Reload the page.')});
if(location.hash=='#test')window.__da={S,G,au,ev,next,tick,swing,GAIN,EXPO,size,setHue:i=>hue=HUES[i]};
boot();
