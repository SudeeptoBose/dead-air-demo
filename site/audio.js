// Playback and listening: bands, hits and phrases, from a track, a dropped file, the microphone or nothing at all.
const clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x;
// cues: the bars on which the room should have finished swinging round, chosen to be the drops and the breaks
export const TRACKS=[
  {name:'Dead man dancing',kind:'Cold piano, 88',src:'m/dead-man-dancing.mp3',bpm:88,cues:[8,14,18]},
  {name:'Forty floors',kind:'The fast one, 104',src:'m/forty-floors.mp3',bpm:104,cues:[8,14,18]},
  {name:'Nine screens',kind:'The heavy one, 84',src:'m/nine-screens.mp3',bpm:84,cues:[6,12,16]}];
export class Audio{
  constructor(){this.ctx=null;this.buf={};this.track=null;this.playing=false;this.pos=0;this.t0=0;this.bands=[0,0,0,0,0];this.env=[0,0,0,0,0];this.hi=[.12,.12,.12,.12,.12];this.prev=null;
    this.kick=this.snare=this.hat=0;this.kicks=0;this.snares=0;this.hats=0;this.level=0;this.quiet=0;this.wave=new Uint8Array(512).fill(128);this.flux=[0,0,0];this.avg=[.02,.02,.02];this.last=[0,0,0];this.top=[0,0,0];this.hits=null;this.live=false;this.still=false;this.gap=0;this.onend=()=>{}}
  init(){if(this.ctx)return;const c=this.ctx=new (window.AudioContext||window.webkitAudioContext)();
    this.an=c.createAnalyser();this.an.fftSize=2048;this.an.smoothingTimeConstant=0;this.freq=new Float32Array(1024);this.time=new Uint8Array(2048);
    this.lp=c.createBiquadFilter();this.lp.type='lowpass';this.lp.frequency.value=20000;this.lp.Q.value=.5;this.out=c.createGain();this.lp.connect(this.out);this.out.connect(c.destination);
    this.bus=c.createGain();this.bus.connect(this.an);this.bus.connect(this.lp);this.fx=c.createGain();this.fx.gain.value=.5;this.fx.connect(c.destination);
    for(const k of['swing','land','scare'])this.load('m/'+k+'.mp3').catch(()=>{});
    this.room=c.createGain();this.room.gain.value=0;this.room.connect(c.destination);this.load('m/quiet.mp3').then(b=>{const s=c.createBufferSource();s.buffer=b;s.loop=true;s.loopStart=.5;s.loopEnd=26.5;s.connect(this.room);s.start(0,.5)}).catch(()=>{})}
  // the building itself, heard only when nothing else plays
  hush(on){if(!this.ctx||this.hushed===on)return;this.hushed=on;const g=this.room.gain,t=this.ctx.currentTime;g.cancelScheduledValues(t);g.setTargetAtTime(on?.55:0,t,on?.7:.25)}
  async load(src){if(this.buf[src])return this.buf[src];const r=await fetch(src);if(!r.ok)throw Error('Could not load '+src);return this.buf[src]=await this.ctx.decodeAudioData(await r.arrayBuffer())}
  // our own tracks come with the exact moment of every kick, snare and hat
  async score(t){const k=t.src.replace('mp3','json');try{return this.buf[k]||(this.buf[k]=await(await fetch(k)).json())}catch{return null}}
  sfx(k,g=1,rate=1){const b=this.buf['m/'+k+'.mp3'];if(!b)return;const s=this.ctx.createBufferSource(),v=this.ctx.createGain();s.buffer=b;s.playbackRate.value=rate;v.gain.value=g;s.connect(v);v.connect(this.fx);s.start()}
  async file(f){this.init();const b=await this.ctx.decodeAudioData(await f.arrayBuffer());const src='file:'+f.name;this.buf[src]=b;return{name:f.name.replace(/\.[^.]+$/,''),kind:'Your song',src}}
  async play(track,at=0){this.init();await this.ctx.resume();const want=this.want=track;const[b,h]=await Promise.all([this.load(track.src),track.bpm?this.score(track):null]);if(this.want!==want)return;this.stopSrc();this.unmic();
    this.gap=0;this.bus.gain.cancelScheduledValues(0);this.bus.gain.setValueAtTime(1,this.ctx.currentTime);const s=this.src=this.ctx.createBufferSource();s.buffer=b;s.connect(this.bus);this.t0=this.ctx.currentTime-at;s.start(0,at);s.onended=()=>{if(this.src===s){this.src=null;this.playing=false;this.onend()}};this.track=track;this.hits=h;if(h)for(const k in h)h[k].i=h[k].findIndex(e=>e[0]>=at);this.dur=b.duration;this.playing=true}
  stopSrc(){if(this.wind){try{this.wind.stop()}catch{}this.wind=null}if(this.src){const s=this.src;this.src=null;s.onended=null;try{s.stop()}catch{}}}
  pause(){if(!this.playing)return;this.pos=this.now();this.stopSrc();this.playing=false}
  resume(){if(this.track)return this.play(this.track,this.pos||0)}
  now(){return this.playing&&!this.live?this.ctx.currentTime-this.t0:this.pos}
  async mic(){this.init();const st=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:false,noiseSuppression:false,autoGainControl:false}});await this.ctx.resume();this.stopSrc();this.unmic();this.stream=st;this.ms=this.ctx.createMediaStreamSource(st);this.ms.connect(this.an);this.live=this.playing=true;this.hits=null;this.track={name:'Microphone',kind:'Whatever is playing in the room',src:null}}
  unmic(){if(this.ms){this.ms.disconnect();this.stream.getTracks().forEach(t=>t.stop());this.ms=null}this.live=false}
  muffle(on,sec){if(!this.ctx)return;const t=this.ctx.currentTime,f=this.lp.frequency;f.cancelScheduledValues(t);f.setValueAtTime(Math.max(300,f.value),t);f.exponentialRampToValueAtTime(on?520:20000,t+sec)}
  // somebody puts a hand on the record: the song slows down to nothing, and comes back at full speed at that second of the song
  drop(at){const c=this.ctx,g=this.bus.gain,t=c.currentTime,z=this.t0+at-.006,n=z-t;this.gap=z;g.cancelScheduledValues(t);g.setValueAtTime(1,t);g.linearRampToValueAtTime(0,t+.012);g.setValueAtTime(0,z);g.linearRampToValueAtTime(1,z+.004);
    if(n<.2||!this.src)return;const s=this.wind=c.createBufferSource(),v=c.createGain(),e=t+Math.min(n-.03,.62);s.buffer=this.src.buffer;s.playbackRate.setValueAtTime(1,t);s.playbackRate.linearRampToValueAtTime(.04,e);v.gain.setValueAtTime(0,t);v.gain.linearRampToValueAtTime(1,t+.012);v.gain.setValueAtTime(1,t+(e-t)*.6);v.gain.linearRampToValueAtTime(0,e);s.connect(v);v.connect(this.lp);s.start(t,this.now());s.stop(e+.01)}
  // two thumps, low, with a little body for small speakers
  heart(g=1){const c=this.ctx,t=c.currentTime;for(const[d,a,f]of[[0,1,92],[.21,.7,74]])for(const[k,m]of[[1,1],[2.6,.22]]){const o=c.createOscillator(),v=c.createGain(),x=t+d;o.frequency.setValueAtTime(f*k,x);o.frequency.exponentialRampToValueAtTime(f*k*.45,x+.13);v.gain.setValueAtTime(0,x);v.gain.linearRampToValueAtTime(a*m*g,x+.012);v.gain.exponentialRampToValueAtTime(.001,x+.24);o.connect(v);v.connect(c.destination);o.start(x);o.stop(x+.26)}}
  // beat position for our own tracks: 0..1 inside a beat, and the bar number
  bar(){const b=this.track&&this.track.bpm;if(!b||!this.playing)return null;const x=this.now()*b/60;return{beat:x,bar:Math.floor(x/4),in:x/4%1,sec:60/b*4}}
  tick(dt,t){
    this.hush(!this.playing&&!this.still);
    let B=[0,0,0,0,0],fl=[0,0,0];
    if(this.playing&&this.an){
      this.an.getFloatFrequencyData(this.freq);this.an.getByteTimeDomainData(this.time);for(let i=0;i<512;i++)this.wave[i]=this.time[i*2+1];
      const hz=this.ctx.sampleRate/2048,E=[30,110,400,2000,6000,14000],m=this.mag||(this.mag=new Float32Array(1024)),p=this.prev||(this.prev=new Float32Array(1024));
      for(let i=1;i<1024;i++){const db=this.freq[i],v=db>-95?Math.pow(10,db/20)*Math.sqrt(1+i*.12):0;m[i]=v}
      for(let b=0;b<5;b++){const a=Math.max(1,Math.floor(E[b]/hz)),z=Math.ceil(E[b+1]/hz);let s=0;for(let i=a;i<z;i++)s+=m[i]*m[i];B[b]=Math.sqrt(s)}
      const F=[[30,120],[1200,5000],[7000,14000]];
      F.forEach(([lo,h],k)=>{let s=0;for(let i=Math.max(1,Math.floor(lo/hz));i<h/hz;i++){const d=m[i]-p[i];if(d>0)s+=d}fl[k]=s});let hs=0;for(let i=Math.floor(5000/hz);i<9000/hz;i++){const d=m[i]-p[i];if(d>0)hs+=d}fl[1]=Math.sqrt(fl[1]*hs);
      p.set(m)
    }else this.wave.fill(128);
    this.kick=this.snare=this.hat=0;
    for(let b=0;b<5;b++){this.hi[b]=Math.max(this.hi[b]*Math.exp(-dt/9),B[b],.004);const v=clamp(B[b]/this.hi[b]);this.bands[b]=v;const e=this.env[b];this.env[b]=v>e?e+(v-e)*(1-Math.exp(-dt/.012)):e+(v-e)*(1-Math.exp(-dt/[.16,.2,.18,.12,.09][b]))}
    if(this.hits&&this.playing&&!this.live){const now=this.now()+.012-Math.min(.12,this.ctx.outputLatency||0);
      for(const[k,n]of[['kick','kicks'],['snare','snares'],['hat','hats']]){const h=this.hits[k];if(h.i<0)continue;let s=0;while(h.i<h.length&&h[h.i][0]<=now)s=Math.max(s,h[h.i++][1]);if(s){this[k]=s;this[n]++}}}
    else{const gap=[.19,.32,.08],th=[1.9,2,1.8],top=[.5,.55,.4];  // any other song: a jump in loudness that is big for this song
      for(let k=0;k<3;k++){this.top[k]=Math.max(this.top[k]*Math.exp(-dt/6),fl[k]);const hit=fl[k]>this.avg[k]*th[k]&&fl[k]>this.top[k]*top[k]&&fl[k]>.0015&&t-this.last[k]>gap[k];this.avg[k]+=(fl[k]-this.avg[k])*(1-Math.exp(-dt/.45));this.avg[k]=Math.max(this.avg[k],1e-5);
        if(hit){this.last[k]=t;const s=clamp(fl[k]/this.top[k],.35,1);if(k==0){this.kick=s;this.kicks++}else if(k==1){this.snare=s;this.snares++}else{this.hat=s;this.hats++}}}}
    if(this.gap&&this.ctx.currentTime<this.gap-.02)this.kick=this.snare=this.hat=0;
    const L=this.env[0]*.4+this.env[1]*.25+this.env[2]*.2+this.env[3]*.15;this.level+=(L-this.level)*(1-Math.exp(-dt/.09));
    this.quiet=this.playing&&this.level<.12?this.quiet+dt:0}
}
