# Three nineties rap beats, one mid-2000s club track, and the quiet the building makes when nothing plays.
# Drums and instruments are Earshot's sounds, put through an old sampler (26 kHz, 12 bit), a worn tape and a record's crackle.
# run: <earshot venv>/bin/python boombap.py <outdir> [dead|forty|nine|quiet]
import sys,os,numpy as np
from beats import *
from edm import note_hits,sub,osc,silence
def sampler(x,rate=26040,bits=12,lp=None,drive=1.):
    """What an SP-1200 does to a sound: too few samples, too few bits, and a little too loud."""
    x=np.tanh(drive*x)/np.tanh(drive); n=len(x); i=np.floor(np.arange(n)*rate/SR)*SR/rate; y=x[np.minimum(n-1,i.astype(int))]; q=2**(bits-1); y=np.round(y*q)/q
    return f('low',lp,y,2) if lp else y
def worn(x,wow=.0016,flut=.00025):
    """A record that is not quite round."""
    n=len(x); t=np.arange(n)/SR; p=np.arange(n)+SR*(wow*np.sin(2*np.pi*.55*t)+flut*np.sin(2*np.pi*6.3*t)); p=np.clip(p,0,n-2); i=p.astype(int); w=(p-i)[:,None]; return x[i]*(1-w)+x[i+1]*w
def layer(*L):
    n=max(len(x) for x,_ in L); y=np.zeros((n,2))
    for x,g in L: y[:len(x)]+=x*g
    return y/np.abs(y).max()
def fade(x,sec): n=min(len(x),int(sec*SR)); x=x[:n].copy(); r=int(.35*n); x[-r:]*=np.linspace(1,0,r)[:,None]**1.4; return x
def body(f0,f1,sec,dec): n=int(sec*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-t/.018))/SR)*np.exp(-t/dec))[:,None]*[1.,1.]
def drums(heavy=1.):
    k=layer((body(150,52,.34,.12*heavy),1.),(fade(snd('kick/deep'),.3),.55),(snd('kick/punch'),.7)); k=sampler(k,lp=7000,drive=1.6+heavy)
    nz=rng.standard_normal((int(.22*SR),2))*np.exp(-np.arange(int(.22*SR))/(.055*SR))[:,None]; nz=f('band',[1400,8500],nz)
    s=layer((fade(snd('snare/fat'),.24),1.),(snd('rim/shot'),.55),(body(250,178,.16,.05),.45),(nz/np.abs(nz).max(),.42)); s=sampler(s,lp=9500,drive=1.9*heavy)
    hh=[sampler(fade(snd('hat/closed',seed=i),.12),lp=10500) for i in range(4)]; oh=sampler(fade(snd('hat/open'),.34),lp=10000)
    return dict(k=k/np.abs(k).max(),s=s/np.abs(s).max(),hh=hh,oh=oh,rd=sampler(fade(snd('ride/ping'),1.1),lp=9000),br=snd('snare/brush'),rim=sampler(snd('rim/click')),pd=sampler(snd('hat/pedal')))
def horn(m,sec,mute=1.,seed=1):
    """A muted horn, off some old record: a buzzing reed, breath, late vibrato."""
    n=int((sec+.10)*SR); t=np.arange(n)/SR; r=np.random.default_rng(seed); vib=.18*np.clip((t-.22)/.3,0,1)*np.sin(2*np.pi*5.1*t); fr=hz(m+vib-.7*np.exp(-t/.035)); ph=2*np.pi*np.cumsum(fr)/SR
    e=np.minimum(1,t/.045)*np.clip((sec+.10-t)/.10,0,1)*(.8+.2*np.exp(-t/.15)); y=np.zeros(n)
    for h in range(1,26): y+=np.sin(h*ph)*np.exp(-h/(2.2+5.5*e))/h**.35*(1 if h*hz(m)<9000 else 0)
    x=y[:,None]*[1.,1.]; x=.45*x+1.5*f('band',[900,2100],x,1)*mute; x+=.10*f('band',[1500,6000],r.standard_normal((n,2)),1)*np.abs(x).max()
    return x*e[:,None]/np.abs(x*e[:,None]).max()
def beat(t,K,b,k,s,h,sw=.30,ghost=True,g=1.):
    """One bar behind the kit. Every other sixteenth comes late, the snare a hair later still."""
    for i,v in pat(k): t.put('kick',K['k'],b*16+i+(sw if i%2 else 0),v*g)
    for i,v in pat(s): t.put('snare',K['s'],b*16+i+(sw if i%2 else 0)+.07,(1. if v==1 else .22 if v<.5 else .45)*g)
    for i,v in pat(h): t.put('hat',K['oh'] if v==.6 and i in(6,14) else K['hh'][int(rng.integers(4))],b*16+i+(sw if i%2 else 0)+rng.normal(0,.03),(.42 if i%4==0 else .30 if i%2==0 else .20)*(1+.2*rng.random())*(1.5 if v==.6 and i in(6,14) else 1),.12)
def bassline(t,L,b,sw=.3,g=1.):
    for s,m,l in L:
        q=s+(sw if s%2==1 else 0); x=note('note/upright_bass',m); x=f('low',1800,x); t.put('bass',x,b*16+q,.85*g,cut=l*1.02); t.put('sub',sub(m if m>=28 else m+12,l*t.st*.92),b*16+q,.62*g)
def press(t,keys,lp,rate=22050,duck=.0):
    """Everything that is meant to come off the record goes through the same sampler."""
    for k in keys:
        if k in t.b: x=t.b[k]; p=np.abs(x).max()+1e-9; t.b[k]=worn(sampler(x/p,rate,12,lp,1.3))*p
def dust(t,g=1.): v=np.tile(snd('crackle/vinyl'),(8,1))[:t.n]; t.b['vinyl']=v*g
def mute_bus(t,k,b0,b1,g=0.): i,j=int(b0*16*t.st*SR),int(b1*16*t.st*SR); r=int(.01*SR); t.b[k][i:j]*=g; t.b[k][i-r:i]*=np.linspace(1,g,r)[:,None]

def dead_man_dancing():   # 88. A cold piano loop in D minor, drums right in your face
    B=21; t=T(88,B); K=drums(1.); q=t.st
    P=[ [(0,62,6),(0,57,6),(3,65,3),(6,69,3),(9,68,3),(12,65,4)], [(0,61,6),(0,58,6),(3,65,3),(6,70,3),(9,69,3),(12,64,4)],
        [(0,60,6),(0,57,6),(3,65,3),(6,69,3),(9,68,3),(12,65,4)], [(0,58,6),(0,55,6),(3,62,3),(6,67,3),(9,64,3),(12,61,2),(14,57,2)] ]
    LH=[38,37,36,34]; BL=[[(0,38,3),(3,38,1),(6,41,2),(10,38,3),(14,36,1.5)],[(0,37,3),(3,37,1),(6,40,2),(10,37,3),(13,40,2)],[(0,36,3),(3,36,1),(6,41,2),(10,36,3),(14,33,1.5)],[(0,34,3),(3,34,1),(6,38,2),(9,33,3),(13,33,1),(14,37,1.5)]]
    H=[(0,77,3),(3,76,1),(4,74,6),(12,69,3)]; H2=[(0,73,3),(3,74,1),(4,76,4),(10,73,2),(12,70,4)]; H3=[(0,72,3),(3,74,1),(4,77,6),(12,74,3)]; H4=[(0,74,4),(6,73,2),(8,70,3),(12,69,4)]
    for b in range(B):
        j=b%4; sec='in' if b<2 else 'v' if b<8 else 'h' if b<14 else 'v2' if b<18 else 'h2'; full=sec in('h','h2')
        if sec!='v2' or b%2==0:
            for s,m,l in P[j]: t.put('keys',note('note/grand_piano',m),b*16+s,.50*(1 if s%6==0 else .8),(m-64)*.02,cut=l*2.4)
            t.put('keys',note('note/grand_piano',LH[j]),b*16,.55,cut=15)
        if full:
            for m in (LH[j]+12,LH[j]+19,P[j][0][1],P[j][3][1]): t.put('str',osc(m,16*q,(-14,-5,6,13),width=.8,seed=m)*np.minimum(1,np.minimum(np.arange(int(16*q*SR))/(.25*SR),(16*q*SR-np.arange(int(16*q*SR)))/(.2*SR)))[:,None],b*16,.11)
            for s,m,l in (H,H2,H3,H4)[j]: t.put('horn',horn(m,l*q*.95,seed=m),b*16+s,.38,-.2)
        if b>=2:
            beat(t,K,b,('x......x..x.....','x..x...x..x...x.')[b%2] if not(b in(7,13,17)) else 'x......x........','....x..-.-..x...' if b%4!=3 else '....x..-.-..x..o','x.x.x.o.x.x.x.x.' if b%2 else 'x.x.x.x.x.xxx.o.')
            bassline(t,BL[j],b)
        if sec=='v2': 
            for s in((6,14) if b%2 else (14,)): t.put('stab',layer(*[(fade(note('note/grand_piano',m),.5),1) for m in(50,53,57,61,64)]),b*16+s,.5)
        if full and b%2: t.put('scr',snd('record/scratch',seed=b),b*16+12,.42,.25); t.put('scr',snd('record/scratch',seed=b+1),b*16+14.3,.34,.25,cut=1.5)
        if b in(2,8,18): t.put('fx',snd('crash/dark'),b*16,.55)
        if b in(8,18): t.put('fx',snd('boom/wide'),b*16,.5)
    t.b['horn']=t.b['horn']+.4*delay(t.b['horn'],3*q,.45)+.45*verb(t.b['horn'],2.); t.b['keys']+=.30*verb(t.b['keys'],1.6); t.b['str']+=.4*verb(t.b['str'],2.)
    b=t.b['bass']; b=np.tanh(2.2*b/np.abs(b).max()); t.b['bass']=(b+.7*np.tanh(3*f('band',[85,280],b,1)))*.62; t.b['sub']=np.tanh(1.9*t.b['sub'])*.85   # growl in the range small speakers can play
    press(t,('keys','stab'),3600); press(t,('str','horn'),2600); press(t,('scr',),6500); dust(t); t.b['snare']+=.16*verb(t.b['snare'],.6,5200)
    a=int(32*q*SR); t.b['keys'][:a]=.75*f('band',[260,2200],t.b['keys'][:a],1)
    silence(t,14*16-2,2,('fx','vinyl','keys')); silence(t,8*16-1,1,('fx','vinyl','scr'))
    note_hits(t,'dead-man-dancing',(14*16+2,))
    master(t,'dead-man-dancing',{'keys':.35,'str':.45,'horn':.2,'bass':.35,'sub':.55,'vinyl':.3},{'kick':1.35,'snare':1.2,'hat':.72,'bass':1.45,'sub':1.30,'keys':1.3,'str':.62,'horn':.62,'stab':.8,'scr':.5,'fx':.42,'vinyl':.055},B)

def forty_floors():   # 104. Hard drums and a dark C minor loop; the jazz is only in the horn stabs, the upright and one vibes run
    B=24; t=T(104,B); K=drums(1.15); q=t.st; sw=.24
    BL=[[(0,36,2.5),(3,36,1),(5,39,1),(6,36,2),(10,34,1.5),(12,31,2),(14,34,1.8)],[(0,36,2.5),(3,36,1),(6,41,2),(9,42,1),(10,43,2),(13,39,1),(14,37,1.8)],
        [(0,32,2.5),(3,32,1),(5,36,1),(6,39,2),(10,32,1.5),(12,34,3)],[(0,37,2.5),(3,37,1),(6,41,2),(8,31,2.5),(11,31,1),(12,35,2),(14,31,1.8)]]
    CH=[[51,55,58,62],[51,55,60,63],[51,55,60,67],[53,59,63,68]]
    ST=[[(0,2.4),(3,1),(10,1.6)],[(0,2.4),(6,1.2),(7,2.4),(13,2)],[(0,2.4),(3,1),(10,1.6),(12,1)],[(0,2.4),(6,1.4),(8,2.6),(11,1),(14,1.6)]]
    PR=[[(0,72),(1,67),(3,63),(4,72),(6,75),(7,74),(9,67),(11,70),(12,72)],[(0,72),(1,67),(3,63),(4,72),(6,78),(7,77),(9,75),(11,72),(12,70)],[(0,72),(1,68),(3,63),(4,72),(6,75),(7,74),(9,68),(11,70),(12,72)],[(0,73),(1,68),(3,65),(4,73),(8,71),(9,68),(11,65),(12,74),(14,71)]]
    HK=[[(0,79,2),(2,79,1),(3,78,1),(4,77,1),(5,75,3),(10,72,1),(11,75,1),(12,77,3)],[(0,79,2),(2,82,1),(3,79,3),(8,77,1),(9,75,1),(10,72,4)],[(0,80,2),(2,80,1),(3,79,1),(4,77,1),(5,75,3),(10,72,1),(11,75,1),(12,77,3)],[(0,77,2),(3,80,3),(8,79,1),(9,77,1),(10,74,1),(11,71,4)]]
    KK=['x..x..x...x..x..','x.x...x..xx.....','x..x..x...x.x...','x.x....x..x..x..']; HH=['x.x.x.xxx.x.x.o.','x.xxx.x.x.x.xxo.','x.x.x.xxx.xxx.o.','xxx.x.x.x.x.xxxx']
    run=[(0,0),(1,1),(2,2),(3,3),(4,4),(6,3),(7,2),(8,4),(9,3),(10,1),(12,2),(13,3),(14,4)]
    for b in range(B):
        j=b%4; sec='in' if b<2 else 'a' if b<8 else 'h' if b<14 else 'brk' if b<18 else 'h2'; hook=sec in('h','h2')
        if sec!='brk' or j==3:
            for s,m in PR[j]: t.put('keys',note('note/grand_piano',m),b*16+s+(sw if s%2 else 0),.5 if hook else .72,.12,cut=2.6); t.put('keys',note('note/grand_piano',m-12),b*16+s+(sw if s%2 else 0),.34,.12,cut=2.6)
        if sec!='in':
            for s,l in ST[j]:
                if sec=='brk' and s!=0: continue
                for i,m in enumerate(CH[j]): t.put('sect',horn(m+(12 if hook and i>1 else 0),l*q,.7,seed=m+b),b*16+s+(sw if s%2 else 0)+i*.05,.30 if s else .38,(i-1.5)*.28)
            bassline(t,BL[j],b,sw); beat(t,K,b,KK[(b*3+b//4)%4],'....x..-.-..x...' if j<3 else '....x..-.x..x.xx',HH[(b+b//4)%4],sw)
        else: beat(t,K,b,'x..............x' if b==0 else 'x..x..x.........','................' if b==0 else '....x...x.x.xxxx','x.x.x.x.x.x.x.x.',sw,g=.8)
        if hook:
            for s,m,l in HK[(b-(8 if sec=='h' else 18))%4]: 
                t.put('horn',horn(m-12,l*q*.95,seed=m+b),b*16+s+(sw if s%2 else 0),.5,-.15)
                if sec=='h2': t.put('horn',horn(m-(5 if m not in(79,80) else 4)-12,l*q*.95,seed=m+b+9),b*16+s+(sw if s%2 else 0)+.06,.32,.25)
            t.put('ride',K['rd'],b*16,.3,-.25); [t.put('ride',K['rd'],b*16+s,.24,-.25) for s in(4,8,12)]
        if sec=='brk':
            for n,(s,i) in enumerate(run): t.put('vib',note('note/vibraphone',(sorted(CH[j])+[CH[j][0]+12])[(i+b)%5]+12),b*16+s+(sw if s%2 else 0),.6,.25,cut=5)
        if (hook and b%2) or b in(7,17): t.put('scr',snd('record/scratch',seed=b),b*16+12,.42,.3,cut=2); t.put('scr',snd('record/scratch',seed=b+1),b*16+14.2,.40,.3,cut=1.7)
        if b in(2,8,14,18): t.put('fx',snd('crash/dark'),b*16,.5)
        if b in(8,18): t.put('fx',snd('boom/wide'),b*16,.5)
    t.b['horn']+=.22*delay(t.b['horn'],3*q,.35)+.28*verb(t.b['horn'],1.5); t.b['sect']+=.22*verb(t.b['sect'],1.); t.b['vib']+=.3*verb(t.b['vib'],1.6); t.b['keys']+=.18*verb(t.b['keys'],1.1); t.b['sub']=np.tanh(1.6*t.b['sub'])*.8
    press(t,('keys',),4200); press(t,('sect',),3600); press(t,('horn','vib'),4400); press(t,('scr',),6500); dust(t); t.b['snare']+=.15*verb(t.b['snare'],.5,5200)
    a=int(32*q*SR); t.b['keys'][:a]=.8*f('band',[260,2400],t.b['keys'][:a],1)
    silence(t,8*16-1,1,('fx','vinyl','scr')); silence(t,18*16-3,3,('fx','vinyl','scr'))
    note_hits(t,'forty-floors',(8*16,18*16))
    master(t,'forty-floors',{'keys':.35,'sect':.25,'horn':.12,'bass':.3,'sub':.55,'vinyl':.3},{'kick':1.35,'snare':1.15,'hat':.62,'ride':.40,'bass':.90,'sub':.66,'keys':.85,'sect':.80,'horn':.58,'vib':.40,'scr':.5,'fx':.42,'vinyl':.05},B)

def nine_screens():   # 84. The heavy one, in five different rooms: strings, brass, a piano alone, a new beat, then all of it
    B=20; t=T(84,B); K=drums(1.25); q=t.st
    BR=f('low',2400,snd('braam/brass'))
    def strs(m,sec,seed,att=.02,dec=.16):
        n=int(sec*SR); a=np.arange(n)/SR; return osc(m,sec,(-16,-7,5,14),width=.8,seed=seed)*(np.minimum(1,a/att)*np.clip((sec-a)/.05,0,1)*(.55+.45*np.exp(-a/dec)))[:,None]
    V=[[52,55,59,64],[53,57,60,65],[52,55,59,64],[51,54,59,63]]; Hc=[[48,55,60,64],[47,54,59,63],[45,52,57,60],[47,54,57,63]]
    Vb=[[(0,28,2.6),(3,28,1),(6,28,2),(10,31,1.5),(12,29,3)],[(0,29,2.6),(3,29,1),(6,29,2),(10,33,1.5),(12,29,3)],[(0,28,2.6),(3,28,1),(6,35,2),(10,34,1.5),(12,31,3)],[(0,31,2.6),(4,30,2),(8,29,3),(12,27,3.5)]]
    Hb=[[(0,36,3),(4,36,1),(6,43,2),(9,36,1),(10,40,2),(14,38,2)],[(0,35,3),(4,35,1),(6,42,2),(10,39,2),(13,35,2)],[(0,33,3),(3,33,1),(6,40,2),(8,33,2),(11,36,1),(12,35,3)],[(0,35,2),(2,35,1),(6,39,2),(8,42,2),(11,39,1),(12,35,1.5),(14,33,1.8)]]
    Bb=[[(0,28,1.5),(2,28,1),(5,28,1),(7,31,1),(8,28,2),(11,34,1),(12,33,1),(14,31,1.8)],[(0,28,1.5),(2,28,1),(5,28,1),(7,35,1),(8,34,2),(11,33,1),(12,31,1.5),(14,29,1.8)]]
    HM=[[(0,76,4),(4,79,2),(6,83,4),(12,81,2),(14,79,2)],[(0,78,6),(8,75,2),(10,78,2),(12,71,4)],[(0,72,3),(3,76,3),(6,81,4),(12,79,2),(14,76,2)],[(0,78,3),(4,81,2),(6,83,3),(10,84,2),(12,83,4)]]
    S16=[[(0,64),(1,64),(3,67),(4,64),(6,71),(7,70),(9,64),(10,69),(12,67),(13,64),(14,65)],[(0,64),(1,64),(3,67),(4,64),(6,72),(7,71),(9,70),(10,69),(12,67),(14,63),(15,62)]]
    PL=[[(0,71),(2,76),(4,79),(6,78),(8,76),(11,71),(12,70)],[(0,69),(2,72),(4,76),(6,75),(8,72),(10,69),(12,66),(14,63)]]
    KV=['x.x.......xx....','x..x..x...x...x.','x.x....x..x.....','x..x....x.xx....']; KH=['x..x..x.x.....x.','x.....xx..x...x.','x..x..x.x..x....','x.x...x...xx....']; KB=['x.x..x.x....x...','x.x..x....xx..x.','x.x..x.x..x.....','x..x.x.x..x..x..']
    for b in range(B):
        j=b%4; sec='in' if b<2 else 'v' if b<6 else 'h' if b<10 else 'alone' if b<12 else 'new' if b<16 else 'h2'; hook=sec in('h','h2'); i=(b-6)%4 if sec=='h' else j
        if sec in('in','v'):
            for s,l in (((0,2.5),(3,1.4),(6,3.5)) if b%2==0 else ((0,2.5),(3,1.4),(6,1.6),(8,1.6),(11,3.5))):
                for m in V[(b-2)%4]: t.put('str',strs(m,l*q,m),b*16+s,.24); t.put('str',strs(m-12,l*q,m+3),b*16+s,.16)
            if b>=4:
                for s,m in(((8,71),(9,72),(11,71),(14,67)) if b%2==0 else ((4,76),(6,75),(7,71),(12,65),(13,64),(14,63))): t.put('keys',note('note/grand_piano',m),b*16+s,.5,.2,cut=5); t.put('keys',note('note/grand_piano',m+12),b*16+s,.28,.2,cut=5)
            if b>=2: beat(t,K,b,KV[(b-2)%4],('....x.......x...','....x..-....x..-','....x..-.-..x...','....x..-.x..x.xx')[(b-2)%4],'x.x.x.x.x.x.x.o.',.26); bassline(t,Vb[(b-2)%4],b,.26)
        if hook:
            for m in Hc[i]: t.put('str',strs(m,15.5*q,m,.08,1.2),b*16,.17); t.put('str',strs(m+12,15.5*q,m+3,.08,1.2),b*16,.12)
            t.put('brass',f('low',2600,resample_poly(BR,100,int(100*2**(((36,35,33,35)[i]-36+8)/12)),axis=0)),b*16,.5 if i%2==0 else .38,cut=14)
            for s,m,l in HM[i]: 
                t.put('horn',horn(m-12,l*q,seed=m),b*16+s,.45,-.15)
                if sec=='h2': t.put('horn',horn(m-24,l*q,seed=m+5),b*16+s,.34,.2)
            beat(t,K,b,KH[i],('....x..-....x...','....x..-.-..x...')[b%2] if i<3 else '....x.....x.xxxx','x.xxx.x.x.xxx.o.' if sec=='h' else 'xxxxx.xxxxx.xxo.',.26); bassline(t,Hb[i],b,.26)
            t.put('bell',note('note/church_bell',(48,47,45,47)[i]),b*16,.40,cut=16)
            if sec=='h2':
                for s,m in S16[b%2]: 
                    if i in(0,2): t.put('stab',strs(m+(0 if i==0 else -4),.9*q,m,.004,.06),b*16+s,.30,.3)
        if sec=='alone':
            for s,m in PL[b%2]: t.put('keys',note('note/grand_piano',m),b*16+s,.85,.1,cut=9); t.put('keys',note('note/grand_piano',m-12),b*16+s,.4,.1,cut=9)
            t.put('bell',note('note/church_bell',52 if b%2==0 else 45),b*16,.7,cut=30)
            for s in(0,2.6,8,10.6): t.put('kick',K['k'],b*16+s,.55 if s in(0,8) else .35)
            if b==11: [t.put('snare',K['s'],b*16+s,g) for s,g in((8,.3),(9,.3),(10,.45),(11,.55),(12,.8),(13,.9),(13.5,.9),(14,1.))]
        if sec=='new':
            for s,m in S16[b%2]:
                for o,g in((0,.42),(-12,.42),(-24,.25)): t.put('stab',strs(m+o,.95*q,m+o,.004,.07),b*16+s,g,.15 if o==0 else -.15)
            if b>=14:
                for s,m,l in(((8,83,1),(9,82,1),(10,79,4)) if b%2==0 else ((4,76,1),(6,79,1),(7,82,4))): t.put('horn',horn(m-12,l*q,seed=m),b*16+s,.45,-.2)
            beat(t,K,b,KB[j],('....x..x....x...','....x..x.-..x...')[b%2] if j<3 else '....x..x..x.x.xx',('x.x.xxx.x.x.x.xx','xxx.x.xxx.x.xxo.')[b%2],.26); bassline(t,Bb[b%2],b,.26)
            t.put('hat',K['rim'],b*16+10+.26*0,.5,.35)
        if b in(2,6,12,16): t.put('fx',snd('crash/dark'),b*16,.6); t.put('fx',snd('impact/deep'),b*16,.6)
        if b in(5,9,13,15): t.put('scr',snd('record/scratch',seed=b),b*16+10.3,.45,.2,cut=2.5); t.put('scr',snd('record/scratch',seed=b+3),b*16+13,.5,.2,cut=2.5)
    t.b['str']+=.35*verb(t.b['str'],1.5); t.b['stab']+=.2*verb(t.b['stab'],.9); t.b['horn']+=.4*verb(t.b['horn'],2.); t.b['keys']+=.35*verb(t.b['keys'],1.8); t.b['sub']=np.tanh(1.8*t.b['sub'])*.8
    press(t,('str','keys','horn'),3300); press(t,('stab',),4200); press(t,('scr',),6500); dust(t); t.b['snare']+=.2*verb(t.b['snare'],.7,4800)
    a=int(32*q*SR); t.b['str'][:a]=.8*f('low',900,t.b['str'][:a],1)
    silence(t,6*16-2,2,('fx','vinyl','scr','bell')); silence(t,12*16-1.4,1.4,('fx','vinyl')); silence(t,16*16-3,3,('fx','vinyl','scr'))
    note_hits(t,'nine-screens',(6*16,12*16,16*16))
    master(t,'nine-screens',{'str':.45,'stab':.3,'horn':.2,'bass':.3,'sub':.55,'brass':.4,'vinyl':.3},{'kick':1.3,'snare':1.1,'hat':.55,'bass':.72,'sub':.72,'str':1.0,'stab':.85,'keys':.75,'horn':.52,'brass':.5,'bell':.42,'scr':.5,'fx':.42,'vinyl':.05},B)

def sugar_rot():   # 116. Mid-2000s club: a snaky string riff in E with the Arabic second, claps, dry drums, a fat synth bass
    B=27; t=T(116,B); q=t.st
    kk=layer((body(132,50,.30,.11),1.),(fade(snd('kick/electro'),.28),.7),(snd('kick/punch'),.45)); kk=np.tanh(2.2*kk); kk/=np.abs(kk).max()
    cl=layer((fade(snd('clap/electro'),.3),1.),(fade(snd('clap/hands'),.3),.7),(fade(snd('snare/tight'),.14),.35)); sn=snd('snap/finger'); hh=[fade(snd('hat/closed',seed=i),.07) for i in range(3)]; oh=fade(snd('hat/open'),.2); sh=snd('shaker/tick')
    co,cm,bh=fade(snd('conga/open'),.35),fade(snd('conga/muted'),.2),fade(snd('bongo/high'),.2)
    def bow(m,sec,seed=1,slide=0.,bright=5200):
        n=int(sec*SR); a=np.arange(n)/SR; y=np.zeros((n,2)); r=np.random.default_rng(seed)
        for k,c in enumerate((-13,-4,6,15)):
            fr=hz(m+c/100-slide*np.exp(-a/.028)+.10*np.clip((a-.16)/.2,0,1)*np.sin(2*np.pi*5.6*a)); ph=2*np.pi*(np.cumsum(fr)/SR+r.random()); x=np.zeros(n)
            for h in range(1,min(34,int(14000/hz(m)))+1): x+=np.sin(h*ph)/h**.9
            y+=x[:,None]*[1-.22*k,.34+.22*k]
        y=f('low',bright,y)+.5*f('band',[700,2600],y,1); return y*(np.minimum(1,a/.007)*np.clip((sec-a)/.03,0,1)*(.45+.55*np.exp(-a/.10)))[:,None]/6
    def fat(m,sec):
        n=int(sec*SR); a=np.arange(n)/SR; x=.6*osc(m+12,sec,(-6,6),width=.3,seed=m)[:n]+.5*osc(m,sec,(0,),kind='sq',width=0,seed=m)[:n]; x=f('low',300,x,3)+.45*f('low',1300,x)*np.exp(-a/.09)[:,None]; x=np.tanh(3.4*x); x=x+.35*np.tanh(4*f('band',[90,260],x,1)); return x*(np.minimum(1,a/.004)*np.clip((sec-a)/.02,0,1))[:,None]
    R1=[(0,64,1.6),(2,71,1),(3,72,1.6),(5,71,1),(6,68,1.6),(8,65,1.6),(10,68,1),(11,69,1.6),(13,68,1),(14,65,1.7)]
    R2=[(0,64,1),(1,64,1),(3,76,1),(4,74,1.6),(6,72,1),(7,71,1.6),(9,72,1),(10,71,1),(12,68,1.6),(14,65,1),(15,62,1)]
    R4=[(0,64,1),(1,64,1),(3,76,1),(4,77,1.6),(6,76,1),(7,74,1.6),(9,72,1),(10,71,1),(12,69,1),(13,68,1),(14,65,1),(15,68,1)]
    RF=[R1,R2,R1,R4]; HI=[[(0,83,5.5),(6,84,1.5),(8,83,3),(12,80,3.6)],[(0,81,3),(3,80,2.6),(6,77,1.6),(8,76,7)],[(0,83,5.5),(6,84,1.5),(8,86,3),(12,84,3.6)],[(0,88,5),(6,86,1.6),(8,84,1.6),(10,83,1.6),(12,80,3.6)]]
    BS=[[(0,28,2.9),(3,28,2.8),(6,28,1.9),(8,29,2.8),(11,28,2.6),(14,33,1.9)],[(0,28,2.9),(3,28,2.8),(6,31,1.9),(8,32,1.9),(10,29,3.6),(14,29,1.9)]]
    KP=['x..x..x...x.....','x..x..x...x..x..','x..x..x.x.x.....','x..x..x...x.x.x.']; AR=[52,59,64,68]
    for b in range(B):
        j=b%4; sec='in' if b<2 else 'a' if b<10 else 'h' if b<18 else 'brk' if b<20 else 'h2'; hook=sec in('h','h2')
        for s,m,l in RF[j if sec!='h2' else (b-20)%4]:
            sl=1. if s in(3,4,11) else 0.
            if sec=='brk' and b==19 and s>7: continue
            t.put('riff',bow(m,l*q*.92,m+s,sl),b*16+s,.62 if s%4==0 else .5,-.12)
            if sec!='brk' and b>=6: t.put('riff',bow(m-12,l*q*.92,m+s+7,sl,3000),b*16+s,.42,.15)
            if hook: t.put('riff',bow(m+12,l*q*.8,m+s+3,sl,7000),b*16+s,.17,.35)
        if hook:
            for s,m,l in HI[(b-(10 if sec=='h' else 20))%4]: t.put('lead',bow(m,l*q,m,1.2,3800),b*16+s,.34,.2)
            for s in((0,6) if b%2==0 else (0,6,10)):
                for m in AR: t.put('stab',f('low',2600,osc(m+(1 if s==10 else 0),1.3*q,(-12,0,12),width=.8,seed=m))*np.exp(-np.arange(int(1.3*q*SR))/(.10*SR))[:,None],b*16+s,.16)
        if sec!='in':
            for i,v in pat(KP[(b+b//4)%4] if not(b in(9,17)) else 'x..x..x.........'): t.put('kick',kk,b*16+i,v)
            for s in(4,12): t.put('snare',cl,b*16+s,1.)
            if j==3: t.put('snare',cl,b*16+15,.45)
            for s,m,l in BS[b%2]: t.put('bass',fat(m,l*q),b*16+s,.9); t.put('sub',sub(m if m>=28 else m+12,l*q*1.25),b*16+s,1.)
            for i,v in pat('..x...x...x...x.' if sec!='h2' else 'x.xxx.x.x.xxx.x.'): t.put('hat',hh[int(rng.integers(3))],b*16+i,.42*v*(1+.2*rng.random()),.15)
            if hook: t.put('hat',oh,b*16+14,.35,.15)
        else:
            t.put('kick',kk,b*16,.8)
        for s in(4,12): t.put('snap',sn,b*16+s,.8 if sec in('in','brk') else .4,-.3)
        if b>=1:
            for (x,g,p),pt in(((co,.5,-.35),'...x.......x....'),((cm,.4,-.35),'.x....x..x....x.'),((bh,.42,.35),'.....x.x.....x.x')):
                for i,v in pat(pt): t.put('perc',x,b*16+i,g*(.8+.3*rng.random()),p)
            for i in range(16): t.put('shk',sh,b*16+i,.22 if i%4==2 else .12,.4)
        if b in(2,10,20): t.put('fx',snd('crash/dark'),b*16,.45)
        if b in(10,20): t.put('fx',snd('boom/wide'),b*16,.5)
    t.b['sub']=np.tanh(1.7*t.b['sub'])*.85; t.b['riff']+=.16*verb(t.b['riff'],.8,5000)+.10*delay(t.b['riff'],3*q,.25); t.b['lead']+=.35*verb(t.b['lead'],1.6)+.2*delay(t.b['lead'],3*q,.35); t.b['snare']+=.10*verb(t.b['snare'],.4,6000); t.b['stab']+=.2*verb(t.b['stab'],.7); t.b['perc']+=.12*verb(t.b['perc'],.5)
    a=int(32*q*SR); t.b['riff'][:a]=1.1*f('band',[380,2600],t.b['riff'][:a],1)
    silence(t,10*16-3,3,('fx','riff')); silence(t,20*16-4,4,('fx',))
    note_hits(t,'sugar-rot',(10*16,20*16))
    master(t,'sugar-rot',{'riff':.22,'lead':.15,'stab':.3,'bass':.55,'sub':.75},{'kick':1.35,'snare':1.7,'hat':.8,'snap':.9,'perc':1.1,'shk':.5,'riff':2.9,'lead':1.75,'stab':2.0,'bass':.95,'sub':.80,'fx':.5},B)

def quiet():   # 26 seconds of an empty building, joined end to start
    S=26; X=3; n=(S+X)*SR; m=np.zeros((n,2)); t=np.arange(n)/SR
    def lay(x,g): 
        r=int(1.5*SR); L=len(x); w=np.ones(L); w[:r]=np.linspace(0,1,r); w[-r:]=np.linspace(1,0,r); i=0
        while i<n: e=min(n-i,L); m[i:i+e]+=(x*w[:,None])[:e]*g; i+=L-r
    lay(f('low',900,snd('wind/window')),.30); lay(snd('room_tone/quiet'),.10); lay(f('low',240,snd('drone/dark')),.30); lay(f('low',2400,snd('rain/tin_roof')),.05)
    hum=(np.sin(2*np.pi*50*t)+.5*np.sin(2*np.pi*100*t)+.22*np.sin(2*np.pi*300*t)+.10*np.sin(2*np.pi*1100*t))*(.7+.3*np.sin(2*np.pi*.11*t)); m+=hum[:,None]*.022
    r=np.random.default_rng(8); fx=np.zeros((n,2))
    def put(x,s,g,p=0.): i=int(s*SR); x=x[:n-i]; fx[i:i+len(x)]+=x*g*np.array([1-max(0,p),1+min(0,p)])
    for s in np.cumsum(r.uniform(1.1,3.,14)): put(snd('drip/'+r.choice(['drop','plink','tiny'])),s,r.uniform(.05,.14),r.uniform(-.8,.8)) if s<S else None
    put(f('low',1500,snd('door/creak')),7.5,.10,.6); put(f('low',700,snd('impact/metal')),15.,.16,-.6); put(f('low',1200,snd('floor/creak')),20.5,.12,.3)
    m+=fx+1.6*verb(fx,3.,2600); k=X*SR; w=np.linspace(0,np.pi/2,k)[:,None]; m[:k]=m[:k]*np.sin(w)+m[S*SR:]*np.cos(w); m=m[:S*SR]
    m=np.concatenate([m[-SR//2:],m,m[:SR//2]]); m=f('high',35,m); sf.write(os.path.join(OUT,'quiet.wav'),m/np.abs(m).max()*.7,SR,subtype='PCM_16'); print('quiet')
def scare():   # what you hear when it is suddenly in front of you
    n=int(3.2*SR); y=np.zeros((n,2)); r=np.random.default_rng(5)
    def put(x,s,g): i=int(s*SR); x=x[:n-i]; y[i:i+len(x)]+=x*g
    put(snd('impact/suck'),0,.5); a=int(.28*SR); t=np.arange(n-a)/SR; e=np.minimum(1,t/.006)*np.exp(-t/.75)
    for m in (76,77,82.5,83.2,88.6,89.3): x=osc(m,(n-a)/SR+.01,(-22,9),width=.9,seed=int(m*10))[:n-a]; w=(1+.25*np.sin(2*np.pi*(13+r.random()*5)*t))[:,None]; put(f('high',700,x)*w*e[:,None],.28,.16)
    put(snd('braam/brass'),.28,.55); put(snd('impact/deep'),.28,.8); put(snd('metal/drop'),.30,.25); y=np.tanh(1.5*(y+.4*verb(y,2.)))
    y[-SR//2:]*=np.linspace(1,0,SR//2)[:,None]; sf.write(os.path.join(OUT,'scare.wav'),y/np.abs(y).max()*.92,SR,subtype='PCM_16'); print('scare')
if __name__=='__main__':
    for fn in (dead_man_dancing,forty_floors,nine_screens,sugar_rot,quiet,scare):
        if len(sys.argv)<3 or sys.argv[2] in fn.__name__: fn()
