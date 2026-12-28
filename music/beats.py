# Three beats sequenced from sounds rendered by Earshot (github.com/Leonxlnx/earshot).
# run: <earshot venv>/bin/python beats.py <outdir>
import sys,os,hashlib,numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt,resample_poly
from earshot.make import make
SR=48000; OUT=sys.argv[1]; C=os.path.join(OUT,'takes'); os.makedirs(C,exist_ok=True); rng=np.random.default_rng(4)
def snd(name,pitch=None,dur=None,seed=0,**ax):
    k=os.path.join(C,hashlib.md5(repr((name,pitch,dur,seed,sorted(ax.items()))).encode()).hexdigest()[:12]+'.wav')
    if not os.path.exists(k): make(sound=name,out=k,pitch=pitch,dur=dur,seed=seed,**ax)
    x,_=sf.read(k,always_2d=True); x=np.repeat(x,2,1) if x.shape[1]==1 else x[:,:2]
    th=np.abs(x).max(1); i=np.argmax(th>.02*th.max()); x=x[max(0,i-24):]; return x/max(1e-9,np.abs(x).max())
NN={n:i for i,n in enumerate('C C# D D# E F F# G G# A A# B'.split())}
midi=lambda s:NN[s[:-1]]+12*(int(s[-1])+1); hz=lambda m:440*2**((m-69)/12)
def f(kind,fc,x,o=2): return sosfilt(butter(o,fc,kind,fs=SR,output='sos'),x,axis=0)
def note(name,m,dur=None,**ax):  # play at midi m
    return snd(name,'%s%d'%('C C# D D# E F F# G G# A A# B'.split()[m%12],m//12-1),dur,**ax)
def b808(m,sec,drive=2.2,glide=None,dec=1.1):
    """Long 808: Earshot's own kick on the front, its sub tone carried on under it so it can glide."""
    n=int(sec*SR); t=np.arange(n)/SR; fr=np.full(n,hz(m)); 
    if glide is not None: a=int(n*.55); b=min(n,a+int(.09*SR)); fr[a:b]=np.geomspace(hz(m),hz(glide),b-a); fr[b:]=hz(glide)
    fr=fr*(1+1.6*np.exp(-t/.018)); ph=np.cumsum(fr)/SR*2*np.pi
    y=np.tanh(drive*np.sin(ph)*np.exp(-t/dec))/np.tanh(drive); y*=np.minimum(1,(n-np.arange(n))/(.012*SR)); y=y[:,None]*[1,1]
    k=snd('note/kick_808','E1'); k=f('high',90,k)[:n]; y[:len(k)]+=.35*k; return y
class T:
    def __init__(s,bpm,bars): s.st=60/bpm/4; s.n=int((bars*16*s.st+.6)*SR); s.b={}; s.duck=np.zeros(s.n); s.log=[]
    def put(s,bus,x,step,g=1.,pan=0.,cut=None):
        i=int(step*s.st*SR); s.log.append((bus,step,g))
        if cut: m=int(cut*s.st*SR); x=x[:m].copy(); r=min(len(x),int(.006*SR)); x[len(x)-r:]*=np.linspace(1,0,r)[:,None]
        b=s.b.setdefault(bus,np.zeros((s.n,2))); x=x[:max(0,s.n-i)]; b[i:i+len(x)]+=x*g*np.array([min(1,1-pan),min(1,1+pan)])
        if bus=='kick': m=int(.24*SR); e=np.exp(-np.arange(m)/(.075*SR))[:max(0,s.n-i)]; s.duck[i:i+len(e)]=np.maximum(s.duck[i:i+len(e)],e*min(1,g))
def verb(x,sec=1.1,dark=3500):
    n=int(sec*SR); ir=rng.standard_normal((n,2))*np.exp(-np.arange(n)/(sec*.22*SR))[:,None]; ir=f('low',dark,f('high',250,ir)); L=len(x)+n; q=1<<int(np.ceil(np.log2(L)))
    y=np.fft.irfft(np.fft.rfft(x,q,axis=0)*np.fft.rfft(ir,q,axis=0),q,axis=0)[:len(x)]; return y/ (np.abs(y).max()+1e-9)*np.abs(x).max()
def delay(x,sec,fb=.4,n=4):
    y=np.zeros_like(x); d=int(sec*SR)
    for k in range(1,n+1): z=x[:len(x)-d*k]; y[d*k:]+=(z if k%2 else z[:,::-1])*fb**k
    return y
def master(t,name,ducks,gains,bars):
    m=np.zeros((t.n,2))
    for k,b in t.b.items():
        y=b*gains.get(k,1.)
        if k in ducks: y=y*(1-ducks[k]*t.duck)[:,None]
        m+=y
    m=f('high',26,m); m=m-.22*f('low',95,m)+.55*f('high',500,m)+.75*f('high',2600,m)   # bring the middle and top forward
    m=m/np.percentile(np.abs(m),99.7)*.98; m=np.tanh(m*1.1)/np.tanh(1.1)*.93   # loud, rounded peaks
    e=int(bars*16*t.st*SR); m=m[:min(t.n,e+int(.45*SR))]; r=int(.4*SR); m[-r:]*=np.linspace(1,0,r)[:,None]**1.5
    p=os.path.join(OUT,name+'.wav'); sf.write(p,m,SR,subtype='PCM_16'); print(name,round(len(m)/SR,1),'s rms',round(20*np.log10(np.sqrt((m**2).mean())),1))
def pat(s): return [(i,{'x':1.,'o':.6,'.':0,'-':.35}[c]) for i,c in enumerate(s.replace(' ','')) if c!='.']
def lane(t,bus,x,p,bar,g=1.,pan=0.,sw=0.,hum=.0,**k):
    for i,v in pat(p): t.put(bus,x if not callable(x) else x(i),bar*16+i+(sw if i%2 else 0)+rng.normal(0,hum),g*v,pan,**k)

def dead_man_dancing():
    B=28; t=T(118,B); kick=snd('kick/electro'); kp=snd('kick/punch'); clap=snd('clap/electro'); cg=snd('clap/group'); sn=snd('snare/electro'); hh=[snd('hat/electro',seed=i) for i in range(3)]; oh=snd('hat/open'); tam=snd('tambourine/hit'); scr=[snd('record/scratch',seed=i) for i in range(2)]; ck,bk=snd('conga/open'),snd('bongo/high')
    root=[midi('E1'),midi('E1'),midi('G1'),midi('A1')]
    riff=[(0,0,2),(3,0,1),(4,12,1),(6,10,1),(7,12,1),(10,0,2),(12,3,1),(13,5,1),(14,7,2)]
    riff2=[(0,0,2),(3,12,1),(5,12,1),(6,10,1),(8,7,1),(10,5,1),(11,3,1),(12,0,1),(14,-2,2)]
    hook=[(0,76,2),(2,79,1),(3,76,2),(6,74,1),(7,76,3),(12,71,1),(13,74,1),(14,76,2)]; hook2=[(0,79,2),(2,81,1),(3,79,2),(6,76,1),(7,74,2),(10,71,2),(12,74,1),(13,71,1),(14,69,2)]
    for b in range(B):
        sec='intro' if b<2 else 'hook' if b<10 else 'verse' if b<17 else 'build' if b<18 else 'hook2' if b<26 else 'out'
        r=root[(b//2)%4] if sec!='intro' else root[0]; full=sec in('hook','hook2')
        if sec=='build':
            for i in range(16): t.put('snare',sn,b*16+i,.25+.045*i,cut=1)
            t.put('fx',snd('riser/build'),b*16+.1,.6); continue
        k=('x..x..x...x..x..','x..x..x...x..xo.')[b%2] if sec!='verse' else ('x.....x...x.....','x..x..x.......x.')[b%2]
        lane(t,'kick',kick,k,b,1.,cut=5); lane(t,'kick',kp,k,b,.5)
        lane(t,'clap',clap,'....x.......x...' if b%4!=3 else '....x.......x.oo',b,.9); lane(t,'clap',cg,'....x.......x...',b,.5)
        lane(t,'hat',lambda i:hh[i%3],'x-o-x-ox-ox-x-o-' if full else 'x.o.x.o.x.o.x.o.',b,.45,.15,.10)
        if full: lane(t,'hat',oh,'..x...x...x...x.',b,.22,-.2,cut=1.5); lane(t,'perc',tam,'..o.x..o..o.x..o',b,.28,.4); lane(t,'perc',lambda i:snd('note/cowbell','G5' if i%3 else 'E5'),'x..x..x.x..x.x..',b,.34,-.3,cut=1.6)
        else: lane(t,'perc',ck,'...o..x....o..x.',b,.4,-.35); lane(t,'perc',bk,'..x....o..x.....',b,.35,.35)
        for s,iv,l in (riff if b%2==0 else riff2):
            m=r+12+iv; t.put('bass',note('note/pluck_bass',m),b*16+s,.62,cut=l*.95); t.put('bass',note('note/round_bass',m),b*16+s,.62,cut=l*.95)
            if s in(0,10): t.put('sub',b808(r+ (12 if r<30 else 0),l*t.st*1.8,1.5),b*16+s,.8)
        ch=[r+36,r+39,r+43,r+46]
        for s in ((2,6,10,14) if full else (6,14)):
            for j,m in enumerate(ch): t.put('stab',note('note/saw_lead',m),b*16+s,.15,(j-1.5)*.3,cut=.8)
        if full or sec=='out':
            for s,m,l in (hook if b%2==0 else hook2): t.put('lead',note('note/square_lead',m),b*16+s,.30,cut=l*.96); t.put('lead',note('note/fm_bell',m+12),b*16+s,.12)
        if sec=='verse' and b%2: 
            for i,m in enumerate((64,67,71,74,71,67)): t.put('lead',note('note/muted_guitar',m),b*16+4+i*1.5,.4,.3)
        if b%8==1 or b==17: t.put('fx',scr[b//8%2],b*16+12,.55)
        if b in(2,10,18): t.put('fx',snd('crash/bright'),b*16,.5); t.put('fx',snd('boom/heavy'),b*16,.5)
        if b==9: t.put('fx',snd('stop/tape'),b*16+10,.45)
    t.b['stab']=t.b['stab']+.35*verb(t.b['stab'],.7); t.b['lead']=t.b['lead']+.35*delay(t.b['lead'],3*t.st)+.18*verb(t.b['lead']); t.b['clap']=t.b['clap']+.22*verb(t.b['clap'],.5)
    x=t.b['bass']; t.b['bass']=np.tanh(1.8*f('low',2600,x))*.75
    a=int(32*t.st*SR); w=np.linspace(0,1,a)[:,None]
    for k in('bass','stab','hat'): lo=f('low',420,t.b[k][:a]); t.b[k][:a]=lo*(1-w)+t.b[k][:a]*w
    master(t,'dead-man-dancing',{'bass':.55,'sub':.7,'stab':.45,'lead':.2},{'kick':1.05,'clap':.62,'bass':.72,'sub':.62,'hat':.7,'lead':.7,'stab':.9,'fx':.6},B)

def forty_floors():
    B=34; t=T(140,B); kick=snd('kick/punch'); kd=snd('kick/electro'); sn=snd('snare/fat'); cl=snd('clap/electro'); sf_=snd('snap/finger'); hh=[snd('hat/closed',seed=i) for i in range(3)]; he=snd('hat/electro'); oh=snd('hat/open'); rim=snd('rim/click')
    prog=[(midi('F#1'),[54,57,61,64,68]),(midi('D1'),[50,54,57,61,66]),(midi('A1'),[52,57,61,64,68]),(midi('E1')+0,[52,56,59,62,66])]
    lick=[(2,69,2),(4,73,1),(5,71,1),(6,69,2),(9,66,1),(10,68,1),(11,69,3)]; lick2=[(0,76,2),(3,73,1),(4,71,2),(7,69,1),(8,68,2),(11,64,1),(12,66,4)]
    for b in range(B):
        sec='intro' if b<2 else 'A' if b<10 else 'V' if b<18 else 'B' if b<32 else 'out'; r,ch=prog[(b//2)%4]; h=b%2
        if b%2==0:
            for j,m in enumerate(ch): t.put('keys',note('note/electric_piano',m),b*16+j*.12,.30,(j-2)*.22,cut=30); t.put('keys',note('note/warm_keys',m+12,dur=3.0),b*16,.10,(2-j)*.3,cut=30)
            t.put('pad',note('pad/air',ch[0]+12,dur=3.4),b*16,.35)
        if sec in('intro','out'):
            lane(t,'hat',he,'..x...x...x...x.',b,.3); 
            if sec=='out': t.put('sub',b808(r+12,1.6),b*16,.9)
            continue
        dl=('x.....x.........','..x...x...x.....') if sec!='V' else ('x...............','......x...x.....')
        gl={0:None,1:r+12+(7 if (b//2)%2 else -2)}[h]
        for s,_v in pat(dl[h]):
            L=6 if s<8 else 5; t.put('sub',b808(r+12,L*t.st*1.35,2.6,gl if s>=6 else None),b*16+s,1.); t.put('kick',kick,b*16+s,.8); t.put('kick',kd,b*16+s,.45,cut=1.5)
        t.put('snare',sn,b*16+8,1.); t.put('snare',cl,b*16+8,.7); 
        if b%4==3: t.put('snare',sf_,b*16+14,.6); t.put('snare',rim,b*16+11,.5)
        hp='x.o.x.o.x.o.x.o.' if sec=='V' else 'x.oox.o.xoo.x.o.'
        lane(t,'hat',lambda i:hh[i%3],hp,b,.5,.12)
        if b%4 in(1,3):
            n=6 if b%4==1 else 8
            for i in range(n): t.put('hat',he,b*16+(12 if n==8 else 4)+i*(4/n),.18+.32*i/n,-.3+.6*i/n)
        if sec=='B': lane(t,'hat',oh,'..............x.',b,.35,cut=1.8)
        if sec=='A' or sec=='B':
            for s,m,l in (lick if h==0 else lick2): t.put('lead',note('note/nylon_guitar' if sec=='A' else 'note/kalimba',m),b*16+s,.55); 
            if sec=='B':
                for s,m,l in (lick if h==0 else lick2): t.put('lead',note('note/square_lead',m+12),b*16+s,.10,cut=l)
        if sec=='V' and h: 
            for i,m in enumerate((61,64,66,64)): t.put('bassg',note('note/upright_bass',m-24),b*16+8+i*2,.6)
        if b in(2,18): t.put('fx',snd('crash/dark'),b*16,.5); t.put('fx',snd('boom/wide'),b*16,.4)
        if b==17: t.put('fx',snd('cymbal/reverse'),b*16+1,.5)
    t.b['lead']=t.b['lead']+.5*delay(t.b['lead'],3*t.st,.5)+.4*verb(t.b['lead'],1.6); t.b['keys']=f('low',2600,t.b['keys']); t.b['keys']+=.4*verb(t.b['keys'],1.8); t.b['snare']=t.b['snare']+.25*verb(t.b['snare'],.9)
    v=np.tile(snd('crackle/vinyl'),(8,1))[:t.n]; t.b['vinyl']=v
    lfo=1+.06*np.sin(2*np.pi*.7*np.arange(t.n)/SR); t.b['keys']*=lfo[:,None]
    master(t,'forty-floors',{'keys':.5,'pad':.5,'lead':.2,'vinyl':.4,'sub':.25},{'kick':.85,'snare':.80,'sub':.92,'hat':.55,'keys':.85,'lead':.55,'pad':.5,'fx':.5,'vinyl':.045},B)

def nine_screens():
    B=36; t=T(150,B); kick=snd('kick/electro'); kp=snd('kick/punch'); cl=snd('clap/electro'); sn=snd('snare/electro'); hh=[snd('hat/electro',seed=i) for i in range(3)]; oh=snd('hat/open')
    D=midi('D#1'); rt=[0,0,-4,-2]
    mel=[(0,75,1.5),(1.5,75,1.5),(3,78,1),(4,75,1),(6,73,1),(7,75,2),(10,70,1),(11,73,1),(12,75,1.5),(14,78,2)]; mel2=[(0,82,1.5),(1.5,80,1.5),(3,78,1),(4,80,1),(6,78,1),(7,75,2),(10,73,1),(11,70,1),(12,73,2),(14,66,2)]
    arp=[0,12,7,12,3,12,7,15]
    for b in range(B):
        sec='intro' if b<4 else 'drop' if b<16 else 'brk' if b<20 else 'drop2' if b<34 else 'out'; r=D+rt[(b//2)%4]; dr=sec.startswith('drop')
        for s,m,l in (mel if b%2==0 else mel2):
            if sec=='brk' and b%2: continue
            t.put('bell',note('note/cowbell',m-12+(rt[(b//2)%4] if 0 else 0)),b*16+s,.8,cut=l*1.1); 
        if dr:
            k=('x..x..x...x.x...','x..x..x.x..x..x.')[b%2]; lane(t,'kick',kick,k,b,1.,cut=2.5); lane(t,'kick',kp,k,b,.7)
            for s,_v in pat('x..x..x...x.....' if b%2==0 else 'x.....x...x...x.'): t.put('sub',b808(r+12,3.1*t.st*1.2,6.,r+24 if s==14 else None),b*16+s,1.)
            lane(t,'clap',cl,'....x.......x...' if b%4!=3 else '....x.......x.xx',b,1.); lane(t,'clap',sn,'....x.......x...',b,.6)
            lane(t,'hat',lambda i:hh[i%3],'xoxoxoxoxoxoxoxo',b,.4,.1); lane(t,'hat',oh,'..x...x...x...x.',b,.4,-.15,cut=1.6)
            if sec=='drop2' or b>=8:
                for i in range(16): m=r+36+arp[i%8]; t.put('rage',note('note/saw_lead',m),b*16+i,.32,.35*(-1)**i,cut=.85); t.put('rage',note('note/saw_lead',m+7),b*16+i,.14,cut=.85)
        elif sec=='brk':
            t.put('sub',b808(r+12,3.),b*16,.9); lane(t,'hat',lambda i:hh[i%3],'x...x...x...x...',b,.35)
            for i in range(0,16,2): t.put('rage',note('note/saw_lead',r+36+arp[i//2%8]),b*16+i,.14,cut=1.5)
        elif sec=='intro' and b>=2:
            lane(t,'clap',cl,'x...x...x...x...' if b==2 else 'x.x.x.x.xxxxxxxx',b,.5); lane(t,'kick',kp,'x...x...x...x...',b,.6)
        if b in(4,20): t.put('fx',snd('braam/hit'),b*16,.8); t.put('fx',snd('crash/dark'),b*16,.6)
        if b in(2,18): t.put('fx',snd('riser/tension'),b*16+2,.6)
        if b%8==7: t.put('fx',snd('glitch/stutter'),b*16+8,.45)
        if b in(11,27): t.put('fx',snd('siren/police') if 0 else snd('record/scratch'),b*16+12,.6)
    x=t.b['bell']; x=f('high',300,np.tanh(3.2*x))*.5; t.b['bell']=x+.35*verb(x,1.4)+.25*delay(x,3*t.st,.4)
    x=t.b['rage']; t.b['rage']=f('high',220,np.tanh(2.2*x)); t.b['rage']+=.25*verb(t.b['rage'],.8); t.b['sub']=np.tanh(1.7*t.b['sub'])*.85; t.b['clap']=t.b['clap']+.2*verb(t.b['clap'],.5)
    master(t,'nine-screens',{'sub':.45,'bell':.35,'rage':.6,'hat':.2},{'kick':1.0,'sub':.82,'clap':.72,'hat':.5,'bell':.55,'rage':.40,'fx':.6},B)
if __name__=='__main__':
  for fn in (dead_man_dancing,forty_floors,nine_screens):
      if len(sys.argv)<3 or sys.argv[2] in fn.__name__: fn()
