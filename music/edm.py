# Three EDM tracks: bass house, dubstep, drum and bass. Drums, hits, keys and effects are Earshot's sounds;
# the big saw chords and the wobbling basses are synthesised below, because Earshot has no sound that long or that filthy.
# run: <earshot venv>/bin/python edm.py <outdir> [dead|forty|nine]
import sys,os,json,numpy as np
from beats import *
def osc(m,sec,det=(0,),kind='saw',width=.7,seed=1):
    n=int(sec*SR); t=np.arange(n)/SR; r=np.random.default_rng(seed); y=np.zeros((n,2))
    for i,c in enumerate(det):
        fr=hz(m+c/100); H=min(60,int(15000/fr)); x=np.zeros(n); ph=2*np.pi*(fr*t+r.random())
        for h in range(1,H+1):
            if kind=='sq' and h%2==0: continue
            x+=np.sin(h*ph)/h
        p=width*(2*i/max(1,len(det)-1)-1) if len(det)>1 else 0; y+=x[:,None]*[1-max(0,p),1+min(0,p)]
    return y/np.sqrt(len(det))
FC=np.geomspace(90,11000,13); BANK={}
def sweep(key,x,pos,res=.9):
    """Low-pass whose cutoff follows pos (0..1), by blending thirteen fixed filters with a peak at each cutoff."""
    if key not in BANK or len(BANK[key][0])<len(x):
        L=[]
        for fc in FC: y=f('low',fc,x,4); L.append(y+res*f('band',[fc*.75,fc*1.2],x,1))
        BANK[key]=L
    L=BANK[key]; p=np.clip(pos,0,1)*(len(FC)-1.001); i=p.astype(int); w=(p-i)[:,None]; o=np.zeros_like(x)
    for k in range(len(FC)-1):
        a=i==k
        if a.any(): o[a]=L[k][:len(x)][a]*(1-w[a])+L[k+1][:len(x)][a]*w[a]
    return o
SRC={}
def src(m,kind):
    if (m,kind) not in SRC:
        S=1.8
        if kind=='saw': y=osc(m,S,(-9,0,8),width=.25)
        if kind=='sq': y=osc(m,S,(0,),'sq')+.5*osc(m+12,S,(6,))
        if kind=='fm':
            t=np.arange(int(S*SR))/SR; fr=hz(m); y=np.sin(2*np.pi*fr*t+3.2*np.sin(2*np.pi*fr*2*t+1.5*np.sin(2*np.pi*fr*3.01*t)))[:,None]*[1.,1.]*1.4
        if kind=='reese': y=osc(m,S,(-22,-7,9,21),width=.5)
        SRC[(m,kind)]=y
    return SRC[(m,kind)]
def wob(m,sec,rate,kind='saw',lo=.12,hi=.8,shape='sin',drive=3.,phase=0.,vow=0.):
    """A bass note whose filter opens and shuts `rate` times a second."""
    n=int(sec*SR); t=np.arange(n)/SR; u=(t*rate+phase)%1
    l={'sin':.5-.5*np.cos(2*np.pi*u),'down':(1-u)**1.6,'up':u**1.6,'gate':(u<.55)*1.}[shape]
    x=sweep((m,kind),src(m,kind)[:n],lo+(hi-lo)*l)
    if vow: x=x+vow*(f('band',[500,900],x,1)*l[:,None]+f('band',[1500,2600],x,1)*(1-l)[:,None])*2
    y=np.tanh(drive*x); y=f('high',95,y); y*=(.35+.65*l)[:,None]; e=np.minimum(1,np.minimum(np.arange(n)/(.003*SR),(n-np.arange(n))/(.008*SR))); return y*e[:,None]*.8
def sub(m,sec): n=int(sec*SR); t=np.arange(n)/SR; e=np.minimum(1,np.minimum(t/.004,(sec-t)/.012)); return (np.tanh(1.3*np.sin(2*np.pi*hz(m)*t))*e)[:,None]*[1.,1.]
CH={}
def chord(ms,sec,bright=1.,seed=3):
    k=(tuple(ms),round(sec,4)); 
    if k not in CH: CH[k]=sum(osc(m,sec,(-17,-10,-4,0,5,11,18),width=.9,seed=seed+m) for m in ms)/len(ms)**.5
    n=len(CH[k]); a=np.arange(n)/SR; e=np.minimum(1,np.minimum(a/.004,(sec-a)/.02))[:,None]; x=CH[k]*e*.5; return x if bright>=1 else f('low',300*30**bright,x)
def ekick():
    """Club kick: Earshot's punchy hit on the front, a tuned falling sine for the body."""
    n=int(.30*SR); t=np.arange(n)/SR; fr=47+190*np.exp(-t/.022)+500*np.exp(-t/.004); y=np.tanh(2.*np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-t/.14))*np.minimum(1,(.30-t)/.02)
    y=y[:,None]*[1.,1.]; k=f('high',400,snd('kick/punch'))[:n]; y[:len(k)]+=.55*k; return y/np.abs(y).max()
def sweepbus(x,t,b0,b1,p0,p1):
    """Open a whole bus up from bar b0 to bar b1."""
    i,j=int(b0*16*t.st*SR),int(b1*16*t.st*SR); BANK.pop('bus',None); x[i:j]=sweep('bus',x[i:j].copy(),np.linspace(p0,p1,j-i),.3); BANK.pop('bus',None)
def roll(t,b0,bars,sn,cl):
    """Snare roll that doubles in speed up to the drop, with the last beat left empty."""
    N=bars*16
    for i in range(N-4):
        q=i/N; d=4 if q<.5 else 2 if q<.75 else 1
        if i%d==0: t.put('snare',sn,b0*16+i,.22+.5*q,cut=3); t.put('snare',cl,b0*16+i,.12+.3*q,cut=3)
def hit(t,b,g=.6): t.put('fx',snd('crash/bright'),b*16,g); t.put('fx',snd('impact/punch'),b*16,g*.8,cut=16); t.put('fx',snd('crash/dark'),b*16,g*.6)
def kit(): return dict(k=ekick(),cl=snd('clap/electro'),cg=snd('clap/group'),sn=snd('snare/electro'),sf=snd('snare/fat'),st=snd('snare/tight'),hh=[snd('hat/electro',seed=i) for i in range(3)],hc=[snd('hat/closed',seed=i) for i in range(3)],oh=snd('hat/open'),rd=snd('ride/ping'),sh=snd('shaker/tick'),tm=snd('tom/floor'))
def note_hits(t,name,quiet):
    """Write down when every kick, snare and hat lands, so the lights in the picture hit exactly with them."""
    out={}
    for k,buses,g0 in (('kick',('kick',),.5),('snare',('snare','clap'),.5),('hat',('hat',),.3)):
        m={}
        for b,s,g in t.log:
            if b in buses and g>=g0 and not any(q-4<=s<q for q in quiet): m[round(s*t.st,3)]=max(g,m.get(round(s*t.st,3),0))
        L=[]
        for x in sorted(m):
            if not L or x-L[-1][0]>.03: L.append([x,round(min(1,m[x]),2)])
        out[k]=L
    json.dump(out,open(os.path.join(OUT,name+'.json'),'w'),separators=(',',':'))
def quieter(t,b0,b1,g0,g1):
    i,j=int(b0*16*t.st*SR),int(b1*16*t.st*SR); w=np.linspace(g0,g1,j-i)[:,None]
    for k,b in t.b.items():
        if k!='fx': b[i:j]*=w
def silence(t,step,n,keep=('fx',)):
    i,j=int(step*t.st*SR),int((step+n)*t.st*SR); r=int(.004*SR)
    for k,b in t.b.items():
        if k not in keep: b[i-r:i]*=np.linspace(1,0,r)[:,None]; b[i:j]=0

def dead_man_dancing():   # bass house, 126
    B=30; t=T(126,B); K=kit(); q=t.st
    prog=[(29,[53,56,60,63]),(25,[53,56,61,65]),(32,[51,56,60,63]),(27,[51,55,58,65])]   # Fm Db Ab Eb
    rif=[(0,0,1.5,3,'saw'),(2,0,1,0,'sq'),(3,12,1,0,'fm'),(5,0,1.5,4,'saw'),(7,3,1,0,'sq'),(8,0,1,0,'fm'),(10,0,2,6,'saw'),(12.5,-2,1.3,0,'sq'),(14,3,1.6,8,'saw')]
    rif2=[(0,0,1.5,3,'saw'),(2,0,1,0,'fm'),(3,0,1,0,'sq'),(4.5,15,1,0,'fm'),(6,0,2,8,'saw'),(9,12,1,0,'sq'),(10,10,1,0,'sq'),(11,7,1,0,'sq'),(12,3,3.6,12,'saw')]
    hook=[(0,72,2),(3,72,2),(6,75,2),(9,72,1.5),(11,70,1.5),(13,68,2)]; hook2=[(0,72,2),(3,72,2),(6,77,2),(9,75,1.5),(11,72,1.5),(13,70,2)]
    for b in range(B):
        sec='intro' if b<4 else 'build' if b<6 else 'drop' if b<14 else 'brk' if b<18 else 'build2' if b<20 else 'drop2' if b<28 else 'out'
        rt,ch=prog[b%4]; dr=sec.startswith('drop'); g=1
        if dr or sec=='intro' or sec=='out':
            for s in (0,4,8,12): t.put('kick',K['k'],b*16+s,1.)
        elif sec=='build':
            for s in (0,4,8,12): t.put('kick',K['k'],b*16+s,.7) if b==4 else None
        if dr or (sec=='intro' and b>=2) or sec=='out':
            for s in (4,12): t.put('clap',K['cl'],b*16+s,.9); t.put('clap',K['cg'],b*16+s,.5); t.put('clap',K['sf'],b*16+s,.35)
            for s in (2,6,10,14): t.put('hat',K['oh'],b*16+s,.5,cut=1.7)
        lane(t,'hat',lambda i:K['hh'][i%3],'x.oxx.oxx.oxx.ox' if dr else 'x.x.x.x.x.x.x.x.',b,.34,.12)
        if dr:
            lane(t,'hat',K['sh'],'.x.x.x.x.x.x.x.x',b,.3,-.3)
            for s,iv,l,w,kd in (rif if b%2==0 else rif2):
                m=29+iv+(12 if iv<5 else 0)
                if w: x=wob(m,l*q*1.02,w/(4*q)*1.0,kd,.15,.86,'sin',3.4,.5,.5)
                else: x=wob(m,l*q*.95,1/(l*q),kd,.2,.9,'down',3.,0,.3)
                t.put('bass',x,b*16+s,.8); t.put('sub',sub(29+(iv if abs(iv)<5 else 0),min(l,2)*q),b*16+s,.8)
            if sec=='drop2' or b>=10:
                for s in (2,6,9,14): t.put('stab',chord(ch,1.1*q),b*16+s,.42)
        if sec in('intro','brk','build','build2'):
            for s,l in ((0,2.4),(3,2.4),(6,2.4),(9,1.5),(11,1.5),(13,2.6)):
                t.put('keys',chord([m+0 for m in ch],l*q),b*16+s,.4)
                for m in ch: t.put('keys',note('note/grand_piano',m+12),b*16+s,.22,cut=l*1.3)
        if sec in('brk','build2') or (sec=='drop2'):
            for s,m,l in (hook if b%2==0 else hook2):
                t.put('lead',note('note/square_lead',m),b*16+s,.35,cut=l); t.put('lead',note('note/saw_lead',m+12),b*16+s,.22,cut=l); t.put('lead',note('note/fm_bell',m+12),b*16+s,.15)
        if sec=='brk': t.put('sub',sub(rt+12,15*q),b*16,.45)
        if sec.startswith('drop') and b%8 in(5,3) : t.put('fx',snd('glitch/stutter'),b*16+12,.35)
    roll(t,4,2,K['sn'],K['cl']); roll(t,18,2,K['sn'],K['cl'])
    for b in(6,20): hit(t,b); t.put('fx',snd('riser/build'),b*16-4-1.66/q,.8); t.put('fx',snd('riser/shepard'),b*16-4-3.71/q,.5); t.put('fx',snd('laser/beam'),b*16-3,.0); t.put('fx',snd('record/scratch'),b*16-3.6,.7)
    hit(t,14,.4); hit(t,28,.4); t.put('fx',snd('downlifter/synth_fall'),14*16,.35)
    sweepbus(t.b['keys'],t,0,6,.25,1.); sweepbus(t.b['keys'],t,14,20,.5,1.)
    t.b['keys']+=.3*verb(t.b['keys'],1.4); t.b['stab']+=.3*verb(t.b['stab'],.8); t.b['lead']+=.35*delay(t.b['lead'],3*q)+.3*verb(t.b['lead'],1.5); t.b['clap']+=.2*verb(t.b['clap'],.5)
    quieter(t,0,4,.42,.62); quieter(t,4,6,.7,.9); quieter(t,28,30,.8,.5)
    for b in(6,20): silence(t,b*16-4,4)
    note_hits(t,'dead-man-dancing',(96,320))
    master(t,'dead-man-dancing',{'bass':.8,'sub':.95,'stab':.8,'lead':.55,'keys':.75,'hat':.25},{'kick':1.15,'clap':.62,'hat':.62,'bass':.74,'sub':.62,'stab':.8,'lead':.62,'keys':.85,'snare':.7,'fx':.55},B)

def forty_floors():   # dubstep, 140 half time
    B=34; t=T(140,B); K=kit(); q=t.st; R=28
    prog=[(28,[52,59,64,67,71]),(24,[52,55,60,67,72]),(31,[50,55,62,67,71]),(26,[50,57,62,66,69])]   # Em C G D
    mel=[(0,79,3),(3,78,1),(4,76,3),(8,71,2),(10,74,2),(12,76,4)]; mel2=[(0,83,3),(3,81,1),(4,79,3),(8,78,2),(10,74,2),(12,78,4)]
    # (step, semitones above the root, length, wobbles per beat, source, shape)
    A=[[(0,0,3,2,'saw','sin'),(3,12,1,0,'fm','down'),(4,0,3.5,4,'saw','sin'),(11,3,1,0,'sq','down'),(12,0,1.8,3,'fm','up'),(14,7,1.8,6,'saw','sin')],
       [(0,0,2,1,'fm','up'),(2,0,2,4,'saw','sin'),(4,-2,3.8,3,'sq','sin'),(10,12,1,0,'fm','down'),(11,10,1,0,'fm','down'),(12,0,4,8,'saw','down')],
       [(0,0,3,3,'saw','down'),(3,15,1,0,'sq','down'),(4,0,1.8,2,'fm','sin'),(6,0,1.8,6,'saw','sin'),(11,5,1,0,'sq','down'),(12,3,3.8,4,'fm','sin')],
       [(0,0,1,0,'saw','down'),(1.5,0,1,0,'saw','down'),(3,0,1,0,'fm','down'),(4,-4,3.8,6,'saw','sin'),(10,0,2,3,'sq','up'),(12,-2,1.3,0,'saw','down'),(13.33,-2,1.3,0,'saw','down'),(14.67,-2,1.3,0,'fm','down')]]
    for b in range(B):
        sec='intro' if b<4 else 'build' if b<8 else 'drop' if b<16 else 'brk' if b<20 else 'build2' if b<22 else 'drop2' if b<32 else 'out'; dr=sec.startswith('drop')
        rt,ch=prog[(b//(1 if dr else 1))%4]
        if dr:
            for s in ((0,10) if b%2==0 else (0,3,10)): t.put('kick',K['k'],b*16+s,1.)
            t.put('snare',K['sf'],b*16+8,1.); t.put('snare',K['sn'],b*16+8,.9); t.put('snare',K['cl'],b*16+8,.7)
            lane(t,'hat',lambda i:K['hc'][i%3],'x.x.x.x.x.xxx.x.',b,.4,.15); lane(t,'hat',K['rd'],'....x.......x...',b,.25,-.2,cut=4)
            song=sec=='drop2' and (b-22)%4<2 or sec=='drop' and b in(12,13)
            if song:   # the melodic half: huge chords chopped against the drums
                for s,l in ((0,2.6),(3,2.6),(6,1.7),(10,1.8),(12,1.),(13.33,1.),(14.67,1.)): t.put('stab',chord(ch,l*q),b*16+s,.75); t.put('sub',sub(rt+12,l*q),b*16+s,.8)
                for s,m,l in (mel if b%2==0 else mel2): t.put('lead',note('note/saw_lead',m),b*16+s,.4,cut=l); t.put('lead',note('note/square_lead',m+12),b*16+s,.25,cut=l)
            else:
                for s,iv,l,w,kd,sh in A[b%4]:
                    m=R+12+iv; hi=.93 if kd!='fm' else .85; r=(w/(4*q)) if w else 1/(l*q); t.put('bass',wob(m,l*q*.98,r,kd,.1,hi,sh,4.5,.0,.9),b*16+s,.95); t.put('sub',sub(R+(iv if iv<5 else iv-12)+(12 if iv<-3 else 0),l*q*.95),b*16+s,.85)
                if b%4==3: t.put('fx',snd('laser/pulse'),b*16+9.5,.35)
                if b%4==1: t.put('fx',snd('zap/laser'),b*16+9,.4)
        else:
            if sec!='out' or b==32:
                x=chord(ch,16*q); t.put('pad',x,b*16,.4)
                for m in ch[1:4]: t.put('keys',note('note/grand_piano',m),b*16,.3)
                if sec=='out': t.put('sub',sub(rt+12,16*q),b*16,.6)
            if sec in('intro','build','brk','build2'):
                for s,m,l in (mel if b%2==0 else mel2): t.put('keys',note('note/music_box',m),b*16+s,.45); t.put('keys',note('note/felt_piano',m-12),b*16+s,.4)
            if sec=='build' and b<6:
                for s in(0,8): t.put('kick',K['k'],b*16+s,.6)
            if sec=='brk': t.put('sub',sub(rt+12,15.5*q),b*16,.5); lane(t,'hat',lambda i:K['hc'][i%3],'x...x...x...x...',b,.3)
    roll(t,6,2,K['sn'],K['cl']); roll(t,20,2,K['sn'],K['cl'])
    for b in(8,22): hit(t,b,.7); t.put('fx',snd('sub_drop/pro'),b*16,.5,cut=8); t.put('fx',snd('riser/shepard'),b*16-4-3.71/q,.6); t.put('fx',snd('riser/build'),b*16-4-1.66/q,.8); t.put('fx',snd('scream/person'),b*16-4,.55,cut=4)
    hit(t,16,.4); hit(t,32,.5); hit(t,0,.25); t.put('fx',snd('downlifter/air_fall'),16*16,.4)
    sweepbus(t.b['pad'],t,0,8,.3,1.); sweepbus(t.b['pad'],t,16,22,.35,1.)
    t.b['keys']+=.45*delay(t.b['keys'],3*q)+.45*verb(t.b['keys'],2.); t.b['pad']+=.4*verb(t.b['pad'],1.8); t.b['stab']+=.35*verb(t.b['stab'],1.2); t.b['lead']+=.3*delay(t.b['lead'],3*q)+.35*verb(t.b['lead'],1.6); t.b['snare']+=.25*verb(t.b['snare'],.9)
    quieter(t,0,8,.55,.9); quieter(t,16,22,.7,.95)
    for b in(8,22): silence(t,b*16-4,4)
    note_hits(t,'forty-floors',(128,352))
    master(t,'forty-floors',{'bass':.6,'sub':.9,'stab':.65,'lead':.3,'pad':.5},{'kick':1.15,'snare':.88,'hat':.55,'bass':.82,'sub':.72,'stab':.9,'lead':.62,'pad':.75,'keys':.8,'fx':.55},B)

def nine_screens():   # drum and bass, 174
    B=42; t=T(174,B); K=kit(); q=t.st
    prog=[(33,[57,60,64,67]),(29,[57,60,65,69]),(36,[55,60,64,67]),(31,[55,59,62,69])]   # Am F C G, two bars each
    mel=[(0,76,3),(3,79,3),(6,81,4),(12,79,2),(14,76,2),(16,74,3),(19,76,3),(22,72,6),(28,69,2),(30,72,2)]
    bl=[[(0,0,3,0),(3,0,2,0),(6,12,1,0),(8,0,4,3),(14,3,2,0)],[(0,0,2,0),(3,0,3,2),(7,-2,1,0),(8,0,3,4),(12,7,1,0),(13,5,1,0),(14,3,2,0)]]
    for b in range(B):
        sec='intro' if b<4 else 'build' if b<8 else 'drop' if b<20 else 'brk' if b<26 else 'build2' if b<28 else 'drop2' if b<40 else 'out'; dr=sec.startswith('drop'); rt,ch=prog[(b//2)%4]
        if dr:
            for s in ((0,10) if b%4!=3 else (0,6,10)): t.put('kick',K['k'],b*16+s,1.,cut=3)
            for s in (4,12): t.put('snare',K['sf'],b*16+s,.9); t.put('snare',K['st'],b*16+s,.8); t.put('snare',K['sn'],b*16+s,.5)
            for s,v in ((7,.22),(9,.3),(15,.25)): t.put('snare',K['st'],b*16+s,v)
            if b%4==3: t.put('snare',K['st'],b*16+14,.6); t.put('snare',K['tm'],b*16+13,.4)
            lane(t,'hat',lambda i:K['hc'][i%3],'x.x.x.x.x.x.x.x.',b,.55,.12); lane(t,'hat',lambda i:K['hh'][i%3],'.x.o.x.o.x.o.x.o',b,.3,-.2); lane(t,'hat',K['rd'],'x...x...x...x...',b,.3,.2,cut=4)
            for s,iv,l,w in bl[b%2]:
                m=rt+iv+(12 if rt+iv<34 else 0); r=w/(4*q) if w else .6/(l*q)
                t.put('bass',wob(m,l*q*.98,r,'reese',.22,.82,'sin' if w else 'down',3.2,.0,.5),b*16+s,.85); t.put('sub',sub(m if m<42 else m-12,l*q*.95),b*16+s,.9)
            if sec=='drop2' or b>=12:
                if b%2==0:
                    for s,m,l in mel: t.put('lead',note('note/saw_lead',m),b*16+s,.42,cut=l); t.put('lead',note('note/square_lead',m),b*16+s,.35,cut=l); t.put('lead',note('note/fm_bell',m+12),b*16+s,.15)
                t.put('stab',chord(ch,16*q),b*16,.33)
        else:
            t.put('pad',chord(ch,16*q),b*16,.4)
            for i in range(16):
                if sec=='out' and i: break
                m=(ch+[c+12 for c in ch])[[0,2,4,6,3,5,7,2][i%8]]; t.put('keys',note('note/glass_pluck',m),b*16+i,.32,.4*(-1)**i)
            if b%2==0 and sec!='out' and b>=2:
                for s,m,l in mel: t.put('lead',note('note/square_lead',m),b*16+s,.3,cut=l); t.put('lead',note('note/fm_keys',m),b*16+s,.3)
            if sec!='intro': t.put('sub',sub(rt+(12 if rt<34 else 0),15*q),b*16,.4)
            if sec in('intro','build') and b>=2 and b<6: lane(t,'hat',lambda i:K['hc'][i%3],'x.x.x.x.x.x.x.x.',b,.4,.1); t.put('snare',K['st'],b*16+8,.4)
    roll(t,6,2,K['sn'],K['cl']); roll(t,26,2,K['sn'],K['cl'])
    for b in(8,28): hit(t,b,.65); t.put('fx',snd('riser/shepard'),b*16-4-3.71/q,.6); t.put('fx',snd('riser/build'),b*16-4-1.66/q,.7); t.put('fx',snd('glitch/hit'),b*16-3.5,.7)
    hit(t,20,.4); hit(t,40,.5); hit(t,16,.3); hit(t,36,.3); t.put('fx',snd('downlifter/synth_fall'),20*16,.35)
    sweepbus(t.b['pad'],t,0,8,.3,1.); sweepbus(t.b['pad'],t,20,28,.35,1.)
    t.b['keys']+=.35*delay(t.b['keys'],3*q)+.4*verb(t.b['keys'],1.6); t.b['pad']+=.4*verb(t.b['pad'],1.8); t.b['stab']+=.35*verb(t.b['stab'],1.4); t.b['lead']+=.3*delay(t.b['lead'],4*q)+.35*verb(t.b['lead'],1.6); t.b['snare']+=.14*verb(t.b['snare'],.6)
    quieter(t,4,8,.8,.95); quieter(t,20,28,.65,.95)
    for b in(8,28): silence(t,b*16-4,4)
    note_hits(t,'nine-screens',(128,448))
    master(t,'nine-screens',{'bass':.55,'sub':.85,'stab':.6,'lead':.25,'pad':.4},{'kick':1.15,'snare':.80,'hat':.58,'bass':.74,'sub':.70,'stab':.85,'lead':.62,'pad':.75,'keys':.75,'fx':.5},B)
if __name__=='__main__':
    for fn in (dead_man_dancing,forty_floors,nine_screens):
        if len(sys.argv)<3 or sys.argv[2] in fn.__name__: fn()
