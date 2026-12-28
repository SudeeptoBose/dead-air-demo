import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
A=args(); W=int(A.get('w',768)); H=int(W*.7); SPP=int(A.get('spp',48))
reset(); R.seed(5)
FH=3.3; N=17; BW=3.25; NB=8; X0=-NB*BW/2; Y=13.; D=6.; HT=N*FH
F=[f'f{i}' for i in range(12)]; GR=F+['bill','street','sky','moon','mint','pale']; MD=Vector((-.17,-.17,.97)).normalized()
band=lambda f:F[f%12]  # neighbouring floors never share a lamp, so each can follow its own part of the beat
conc=m_concrete('conc',(.20,.19,.175),(.40,.38,.345),.8,.03,form=True); inn=m_concrete('inn',(.24,.23,.20),(.46,.44,.38),.5,.02); dconc=m_concrete('dconc',(.085,.08,.075),(.24,.225,.20),1.,.05)
span=m_metal('span',(.20,.25,.25),.55,.5,scale=.35); steel=m_metal('steel',(.17,.17,.165),.55,.45,.6,scale=.6); frame=m_metal('frame',(.30,.31,.30),.45,.4,.5,scale=.6); rusty=m_metal('rusty',(.12,.10,.09),1.2,.7,scale=.7); dark=m_plain('dark',(.015,.015,.015),.7)
glass=m_glass('glass',dirt=.55); wood=m_plain('wood',(.23,.15,.085),.85,dirt=.7,bs=14,bd=.004); cloth=m_plain('cloth',(.34,.30,.24),.95,dirt=.8); office=m_wall('office',(.44,.42,.34),(.36,.36,.30),peel=.0,brick=False,disp=False)
_bx={}
def box(c,sz,mat,rot=(0,0,0),bev=.006,lg=None):
    """Same size, same stuff: same mesh. Four different buildings are a lot of boxes."""
    k=(*[round(v,2) if v>.2 else round(v,3) for v in sz],bev,mat.name)
    if k not in _bx: _bx[k]=box_me(*sz,bev); _bx[k].materials.append(mat)
    return obj('b',_bx[k],None,c,rot,lg)
shards=[shard_me(.55,.012,2,.75) for _ in range(6)]; [m.materials.append(glass) for m in shards]
ch=[chunk_me(i) for i in range(8)]; [m.materials.append(inn) for m in ch]
em={g:m_emit('e'+g,150) for g in F+['mint','pale']}
R2=random.Random(77)   # its own dice, so that new curtains do not reshuffle the buildings
def glow(p,g,rad=.20):
    """A lamp you never see, only what it does to the room."""
    k='glow'+g
    if k not in _bx:
        o=cyl((0,0,-rad*.7),(0,0,rad*.7),rad,em[g],10,lg=g); _bx[k]=o.data; bpy.data.objects.remove(o)
    o=obj('glow',_bx[k],None,p,(0,0,0),g); o.visible_camera=o.visible_glossy=o.visible_transmission=False
def m_pane(name):
    """A small window in a blind wall: the glass itself glows, dirty and uneven."""
    g=G(name); v=g.pos(); e=g.n('Emission',ins={0:(1,1,1),1:g.ss(g.noise(v,1.6,6,.6),.32,.68,lo=.35,hi=3.2)}); o=g.t.nodes.new('ShaderNodeOutputMaterial'); g.t.links.new(e.o,o.inputs[0]); return g.m
pane={g:m_pane('pane'+g) for g in F+['mint','pale']}
R3=random.Random(11)
def flat(f):   # whose lamp a flat has: mostly its storey's, a few have another bulb, and some stay dark
    r=R3.random(); return 'mint' if r<.08 else 'pale' if r<.17 else None if r<.30 else band(f)
def curtain(x,w,z0,z1,y,g):   # drawn cloth with the lamp behind it
    if not g: R2.random(); R2.uniform(16,26); return
    c=grid((x-w/2,y,z1),(w,0,0),(0,0,-(z1-z0)),18,8,pane[g]); c.lightgroup=g; a,b=R2.random()*6,R2.uniform(16,26)
    for v in c.data.vertices: v.co.y+=.035*math.sin(v.co.x*b+a)+.02*math.sin(v.co.x*b*2.3+a*2)
skin=m_flesh('flesh',(.07,.06,.05),mask=None); gown=m_flesh('gown',(.10,.095,.08),.9,None); hair=m_flesh('hair',(.012,.010,.009),.45,None)
brk=m_wall('brk',(.20,.12,.09),(.16,.10,.08),peel=.16); brk2=m_wall('brk2',(.23,.24,.20),(.15,.17,.15),peel=.03); lconc=m_concrete('lconc',(.30,.285,.25),(.50,.475,.42),.9,.03,form=True)
teal=m_metal('teal',(.10,.17,.17),.6,.5,scale=.35); cream=m_metal('cream',(.36,.32,.24),.6,.5,scale=.35)
def front(seed,gone,conc,span,style,B0=0):
    """One long front, thirteen metres from the middle of the block to either end. gone(bay, floor) says what has fallen."""
    R.seed(seed); fig_cells={(R.randint(B0,NB-1),R.randint(1,12)) for _ in range(4)}
    # frame
    for b in range(B0,NB+1):
        x=X0+b*BW; z=0
        while z<HT:
            f=int(z/FH); g1=gone(max(0,b-1),f) and gone(min(NB-1,b),f)
            if not g1: box((x,Y-.05,z+FH/2),(.52,.75,FH),conc,bev=.02)
            else:
                for k in range(4): tube([(x+R.gauss(0,.12),Y+R.gauss(0,.1),z),(x+R.gauss(0,.3),Y-R.uniform(.0,.6),z+FH*.5),(x+R.gauss(0,.25),Y-R.uniform(-.1,.4),z+FH)],.016,rusty,True)
            z+=FH
    for f in range(N+1):
        z=f*FH
        for b in range(B0,NB):
            cx=X0+(b+.5)*BW; g=gone(b,min(f,N-1)); back=R.uniform(1.2,3.2) if g else 0
            box((cx,Y+back+(D-back)/2-.12,z),(BW+.01,D-back+.25,.30),inn if not g else inn,rot=((-R.uniform(.02,.16) if g else 0),0,0),bev=.02)
            if g:
                for k in range(9): x=cx+R.uniform(-1.5,1.5); tube([(x,Y+back+.1,z),(x+R.gauss(0,.15),Y+back-.5,z-R.uniform(0,.3)),(x+R.gauss(0,.4),Y+back-R.uniform(.9,1.7),z-R.uniform(.2,1.3))],.013,rusty,True)
                for k in range(5): o=obj('s',R.choice(ch),None,(cx+R.uniform(-1.5,1.5),Y+back+R.uniform(-.25,.2),z+R.uniform(-.2,.3)),(R.random()*6,R.random()*6,R.random()*6)); o.scale=(R.uniform(.25,.8),)*3
                if R.random()<.5:
                    p=(cx+R.uniform(-1,1),Y+back-.6,z-R.uniform(.6,1.8)); o=obj('hang',R.choice(ch),None,p,(1,2,R.random()*6)); o.scale=(R.uniform(.6,1.3),)*3; cable((p[0],p[1],p[2]),(p[0]+.2,Y+back+.2,z),-.1,.014,rusty,6)
            else: box((cx,Y-.36,z+.0),(BW+.02,.30,.42),conc,bev=.03)
    for f in range(N):
        for b in range(B0,NB):
            if not gone(b,f): box((X0+(b+.5)*BW,Y+D,(f+.5)*FH),(BW+.02,.2,FH+.02),office,bev=0)
    for f in range(N):
        z=f*FH
        for b in range(B0,NB):
            cx=X0+(b+.5)*BW; g=gone(b,f)
            if R.random()<.7: box((cx+BW/2,Y+D/2+.1,z+FH/2),(.12,D-.5,FH),office,bev=0)
            lit=R.random()<.68 or (b,f) in fig_cells
            if lit:
                fl=flat(f); t=R.gauss(0,.05); n=R.choice((1,1,2)); a=R.choice((0,0,0,.35,-.5)) 
                for k in range(n):
                    p=(cx+R.uniform(-.7,.7),Y+.62+k*2.2,z+FH-.42-abs(a)*.5); ry=a if k==0 else 0
                    if k==0 and (not g or R2.random()<.28) and fl: glow((p[0],Y+(2.4 if g else 1.55),z+(1.0 if g else .85)),fl)
                if not g and (b,f) not in fig_cells and R2.random()<.74:   # drawn curtains, whole or half gone
                    w3=(BW-.56)/3
                    for k in range(3):
                        if R2.random()<.72: zt=z+FH-.24; curtain(cx+(k-1)*w3,w3+.05,zt-R2.choice((1.9,1.9,1.9,1.2,.7)),zt,Y+.12+R2.uniform(0,.05),fl)
            if (b,f) in fig_cells:
                fg=figure(skin,gown,hair,'abab'[f%4],seed=f); fg.location=(cx+R.uniform(-.5,.5),Y+.55,z+.95 if not g else z+.2); fg.rotation_euler=(.0,0,R.uniform(-.3,.3)); fg.scale=(.95,)*3
            if g: 
                if R.random()<.6: 
                    c=grid((cx-.8,Y+R.uniform(.9,2),z+FH-.3),(1.6,0,0),(0,0,-R.uniform(1,2.6)),24,30,cloth)
                    for v in c.data.vertices: v.co.y+=.12*math.sin(v.co.x*9)+.15*mn.noise(v.co*1.3)
                continue
            # spandrel
            if R.random()>.09: box((cx,Y-.10,z+.62),(BW-.54,.10,.84),span,rot=(R.gauss(0,.012),R.gauss(0,.008) if R.random()>.05 else .2,0),bev=.01)
            zz0,zz1=z+1.06,z+FH-.22; w=(BW-.56)/3; x0=cx-(BW-.56)/2
            for k in range(4): box((x0+k*w,Y-.12,(zz0+zz1)/2),(.06,.09,zz1-zz0),frame,rot=(0,R.gauss(0,.01),0),bev=0)
            for zz in(zz0,zz1,zz0+.55): box((cx,Y-.12,zz),(BW-.56,.09,.06),frame,bev=0)
            for k in range(3):
                r=R.random(); px=x0+(k+.5)*w; h=zz1-zz0-.55
                if r<.42: box((px,Y-.11,zz0+.55+h/2),(w-.05,.012,h-.05),glass,rot=(R.gauss(0,.012),0,R.gauss(0,.006)),bev=0)
                elif r<.72:
                    for q in range(6):
                        a=R.random()*6.3; o=obj('sh',R.choice(shards),None,(px+math.copysign(w/2-.10,math.cos(a))*(1 if q%2 else R.uniform(-1,1)),Y-.11,(zz0+.58 if q%2==0 and R.random()<.6 else zz1-.06 if q%2==0 else R.uniform(zz0+.6,zz1))),(math.pi/2+R.gauss(0,.05),R.random()*6,0)); o.scale=(R.uniform(.4,1),)*3
                elif r<.80: box((px,Y-.17,zz0+.55+h/2),(w+.1,.025,h*R.uniform(.7,1.05)),wood,rot=(0,R.gauss(0,.07),0),bev=.004)
                elif r<.86: box((px+R.gauss(0,.05),Y-.25,zz0+.55+h/2-R.uniform(0,.5)),(w-.05,.012,h-.05),glass,rot=(R.uniform(.2,.6),R.gauss(0,.2),0),bev=0)
            if R.random()<.30:
                px=x0+R.uniform(.3,2.0); c=grid((px-.45,Y+.18,zz1),(.9,0,0),(0,0,-R.uniform(.7,2.0)),20,30,cloth)
                for v in c.data.vertices: q=(zz1-v.co.z); v.co.y+=.05*math.sin(v.co.x*21)-q*.10*abs(mn.noise(Vector((v.co.x,z,q))))*2; v.co.x+=q*.12*mn.noise(Vector((b,f,q)))
    # vines and cables down the face
    for k in range(46): 
        f=R.randint(4,N-1); dangle((R.uniform(X0+B0*BW,-X0),Y-.5,f*FH),R.uniform(1.5,9),R.choice((.012,.018,.03)),R.choice((dark,rusty)),.5)
    for f in range(N):   # what each kind of house has on its front
        z=f*FH
        for b in range(B0,NB):
            cx=X0+(b+.5)*BW
            if gone(b,f):
                if gone(b,f+1) and R.random()<.45: box((cx+R.gauss(0,.3),Y+R.uniform(.2,1.4),z+R.uniform(1.2,2.4)),(BW*R.uniform(.5,.95),R.uniform(1.6,3.2),.26),inn,rot=(-R.uniform(.5,1.35),R.gauss(0,.3),R.gauss(0,.2)),bev=.03)
                continue
            if style=='brick':
                for q in(-1,1): box((cx+q*(BW/2-.62),Y-.18,z+FH/2),(.86,.18,FH-.3),brk,bev=.01)
                box((cx,Y-.18,z+.55),(BW-.4,.18,.9),brk,bev=.01); box((cx,Y-.32,z+1.04),(1.7,.24,.12),conc,bev=.02)
            if style=='balcony' and (b+f//5)%2==0 and R.random()<.86:
                u=R.random(); t=(0,0,0) if u<.72 else (R.uniform(.15,.5),R.gauss(0,.15),0)
                def bal():
                    box((0,-.75,.06),(BW-.5,1.5,.16),conc,bev=.03)
                    if u<.9:
                        tube([(-1.3,-.05,1.05),(-1.3,-1.42,1.05),(1.3,-1.42,1.05),(1.3,-.05,1.05)],.03,steel)
                        for i in range(11): tube([(-1.3+i*.26,-1.42,.1),(-1.3+i*.26,-1.42,1.05)],.012,rusty)
                    if u<.35: box((R.uniform(-.8,.8),-1.46,.6),(1.1,.03,.8),wood,rot=(0,R.gauss(0,.1),0),bev=0)
                q,_=new_objs(bal); merge(q,'bal',(cx,Y-.36,z),t)
            if style=='fins' and b%2==0: box((cx-BW/2,Y-.62,z+FH/2),(.16,1.0,FH+.02),conc,rot=(0,0,R.gauss(0,.01)),bev=.02)
    for b in range(B0,NB): # roof edge, broken where the hole reaches it, and what is left of the aerials
        cx=X0+(b+.5)*BW
        if not gone(b,N-1): box((cx,Y-.25,HT+.55),(BW+.02,.5,1.1),conc,rot=(0,R.gauss(0,.006),0),bev=.04)
    for k in range(16):
        x=R.uniform(X0,-X0); h=R.uniform(1.5,5.5); l=R.gauss(0,.35); tube([(x,Y+.3,HT),(x+l,Y-.2+R.gauss(0,.4),HT+h)],R.choice((.03,.045)),rusty)
        for q in range(R.randint(0,5)): zz=h*(.55+.09*q); tube([(x+l*zz/h-.6,Y-.05,HT+zz),(x+l*zz/h+.6,Y-.05,HT+zz)],.014,rusty)
def escape(ex,f0,f1,torn=()):
    # fire escape
    for f in range(f0,f1):
        z=f*FH; sag=.10 if f in torn else 0
        def plat():
            for i in range(19): box((-1.7+i*.19,0,0),(.03,1.15,.05),steel,bev=0)
            for y in(-.58,.58): box((0,y,0),(3.6,.05,.10),steel,bev=0)
            for zz in(.5,1.02): tube([(-1.8,.55,zz),(-1.8,-.58,zz),(1.8,-.58,zz),(1.8,.55,zz)],.022,steel)
            for x in(-1.8,-.9,0,.9,1.8): tube([(x,-.58,0),(x,-.58,1.02)],.018,steel)
            for x in(-1.6,1.6): tube([(x,.6,-1.0),(x,-.5,-.05)],.03,steel)
        q,_=new_objs(plat); merge(q,'pl',(ex,Y-1.1,z),(R.gauss(0,.01),sag*2,0))
        d=1 if f%2 else -1
        if f not in torn:
            def st():
                for y in(-.24,.24): tube([(-1.35*d,y,0),(1.35*d,y,FH)],.035,steel)
                for i in range(1,14): box((-1.35*d+2.7*d*i/14,0,FH*i/14),(.2,.48,.025),steel,bev=0)
                tube([(-1.35*d,-.26,.9),(1.35*d,-.26,FH+.9)],.018,steel)
            q,_=new_objs(st); merge(q,'st',(ex,Y-1.38,z),(0,0,0))
def gable(seed,egone,gm,win=.62,ac=.34,pipes=(Y+.35,Y+2.95,Y+5.5)):
    R.seed(seed)
    # the blind end of the slab, on the corner
    for f in range(N):
        z=f*FH
        if egone(f):
            for k in range(5): y=Y+R.uniform(.2,D-.2); tube([(X0-.1,y,z),(X0-.2+R.gauss(0,.3),y+R.gauss(0,.2),z+R.uniform(.5,1.6))],.016,rusty,True)
            continue
        box((X0-.12,Y+D/2-.1,z+FH/2),(.3,D+.3,FH+.01),gm,bev=0)
        if f==0: continue
        box((X0-.30,Y+D/2-.1,z),(.10,D+.32,.22),conc,bev=.02)
        for y,p in((Y+1.7,win),(Y+4.2,win)):
            if R.random()<p:
                box((X0-.28,y,z+1.8),(.06,1.0,1.35),dark,bev=0)
                for dy in(-.5,0,.5): box((X0-.33,y+dy,z+1.8),(.06,.05,1.4),frame,bev=0)
                for dz in(-.68,.68): box((X0-.33,y,z+1.8+dz),(.06,1.06,.05),frame,bev=0)
                if R.random()<.4: fl=flat(f) or band(f); q=new_objs(lambda:[box((0,0,0),(.02,.98,1.32),pane[fl],bev=0,lg=fl)])[0]; R.gauss(0,.15); merge(q,'l',(X0-.318,y,z+1.8))
            if R.random()<ac: box((X0-.62,y+R.uniform(-.2,.2),z+.75),(.6,.9,.6),frame,rot=(R.gauss(0,.04),R.gauss(0,.05),0),bev=.03); tube([(X0-.6,y+.3,z+.5),(X0-.35,y+.4,z-.6),(X0-.33,y+.35,z-2.4)],.02,rusty,True)
    for y in pipes:
        zz=0
        for f in range(N+1):
            if f==N or egone(f):
                if f*FH-zz>1: tube([(X0-.38,y,zz),(X0-.38,y,f*FH-.2)],.07,rusty)
                zz=(f+1)*FH
    for k in range(26): dangle((X0-.45,R.uniform(Y,Y+D),R.uniform(12,HT)),R.uniform(2,10),R.choice((.015,.03)),dark,.4)
def pack(name):
    """Everything made since the last call becomes one block that can be put down again and again."""
    c=bpy.data.collections.new(name); sc=bpy.context.scene.collection
    for o in list(sc.objects): sc.objects.unlink(o); c.objects.link(o)
    return c
el=lambda b,f,cb,cf,rb,rf,s=0:((b-cb)/rb)**2+((f-cf)/rf)**2<1+.5*mn.noise(Vector((b*.9+s,f*.7,s)))
# nearest: a corner bitten off the roof and one flat blown out, plain grid of concrete
def b0(): front(5,lambda b,f:el(b,f,.6,15.8,1.9,2.4,1) or (b,f) in((3,6),(4,6),(4,7)),conc,span,'grid')
def b0w(): front(15,lambda b,f:el(b,f,3.5,4,1.5,1.4,2) or (f in(11,) and b>4),conc,span,'grid',2)
# left: brick; the middle storeys have fallen in, the roof still stands on what is left
def b1(): front(25,lambda b,f:7<=f<=9 and b<6-(f==9)*2+(f==8) or (b,f) in((6,3),(1,13)),lconc,cream,'brick')
def b1w(): front(35,lambda b,f:(8<=f<=9 and b>4) or (f==7 and b>5),lconc,cream,'brick',2); escape(-4.5,2,8,(6,))
# top: the upper floors are only a skeleton
def b2(): front(45,lambda b,f:f>13-(b*7%5)*.8 or el(b,f,5,6,1.2,1.6,4),conc,teal,'fins')
def b2w(): front(55,lambda b,f:f>14-(b*5%4) or (b,f)==(6,9),conc,teal,'fins',2)
# right: balconies, split from low down nearly to the roof
def b3(): front(65,lambda b,f:3<=f<=13 and abs(b-1.2-.12*(f-8))<.8+.45*math.sin(f*1.9),dconc,rusty,'balcony')
def b3w(): front(75,lambda b,f:el(b,f,5.4,12.5,1.5,2.2,6),dconc,rusty,'balcony',2)
def e0(): gable(6,lambda f:f==15,dconc)
def e1(): gable(26,lambda f:7<=f<=9,brk2,.35,.12,(Y+1.2,)); box((X0-.36,Y+3,12*FH),(.05,4.6,5.2),teal,rot=(.03,0,0),bev=0)
def e2(): gable(46,lambda f:f>12,conc,.8,.5,(Y+.35,Y+5.5))
def e3(): gable(66,lambda f:f in(5,),dconc,.25,.7,(Y+2.4,Y+2.8,Y+3.2)); escape_end()
def escape_end():   # a ladder in a cage up the blind wall
    for f in range(2,N-1):
        if f in(5,6): continue
        for q in(-.25,.25): tube([(X0-.75,Y+4.6+q,f*FH),(X0-.75,Y+4.6+q,(f+1)*FH)],.03,steel)
        for i in range(9): tube([(X0-.75,Y+4.35,f*FH+i*.36),(X0-.75,Y+4.85,f*FH+i*.36)],.016,steel)
        for i in(0,1): z=f*FH+i*1.6; tube([(X0-.75,Y+4.3,z),(X0-1.35,Y+4.35,z),(X0-1.5,Y+4.6,z),(X0-1.35,Y+4.85,z),(X0-.75,Y+4.9,z)],.02,rusty)
PK=[]
for k,(fr,wg,en) in enumerate(((b0,b0w,e0),(b1,b1w,e1),(b2,b2w,e2),(b3,b3w,e3))):
    fr(); A1=pack(f'f{k}'); wg(); A2=pack(f'w{k}'); en(); PK.append((A1,A2,pack(f'e{k}')))
    print('BLOCK',k,[len(c.objects) for c in PK[-1]],flush=True)
R.seed(99)
# a crossroads: four blocks, sunk to four different heights
CX=Vector((-18.4,7.6,0)); W2=Matrix.Translation((-26,32,0))@Matrix.Rotation(-math.pi/2,4,'Z')
for k,sink in enumerate((0,2.6,5.3,3.6)):
    M4=Matrix.Translation(CX+Vector((0,0,-sink*FH)))@Matrix.Rotation(k*math.pi/2,4,'Z')@Matrix.Translation(-CX)
    for c,m in((PK[k][0],M4),(PK[k][1],M4@W2),(PK[k][2],M4)):
        o=bpy.data.objects.new('put',None); o.instance_type='COLLECTION'; o.instance_collection=c; o.matrix_world=m; bpy.context.scene.collection.objects.link(o)
# billboard, slung across the side street between two of the blocks, clear of both; one bracket has let go
BWd,BH=7.4,4.2; BC=Vector((-8.4,7.6,22.4)); BR=(math.radians(58),math.radians(9),math.radians(-90))
sm=m_screen('led',2.6)
def bill():
    g=grid((-BWd/2,0,-BH/2),(BWd,0,0),(0,0,BH),32,18,sm); g.lightgroup='bill'
    for s in(-1,1): box((s*(BWd/2+.14),.1,0),(.28,.5,BH+.56),steel,bev=.02); box((0,.1,s*(BH/2+.14)),(BWd+.56,.5,.28),steel,bev=.02)
    box((0,.45,0),(BWd+.2,.12,BH+.2),dark,bev=0)
    for i in range(7):
        x=-BWd/2+i*BWd/6; tube([(x,.5,-BH/2),(x,1.2,-BH/2),(x,1.2,BH/2),(x,.5,BH/2)],.05,rusty)
        if i<6: tube([(x,1.2,-BH/2),(x+BWd/6,1.2,BH/2)],.035,rusty); tube([(x,1.2,BH/2),(x+BWd/6,1.2,-BH/2)],.035,rusty)
    for zz in(-BH/2,0,BH/2): tube([(-BWd/2,1.2,zz),(BWd/2,1.2,zz)],.05,rusty)
    for i in range(4): # lamps on arms
        x=-2.6+i*1.75; tube([(x,-.1,-BH/2-.2),(x+R.gauss(0,.1),-1.0,-BH/2-.55),(x+R.gauss(0,.2),-1.3,-BH/2-.3)],.03,steel,True); box((x,-1.3,-BH/2-.22),(.5,.22,.14),steel)
q,_=new_objs(bill); e=merge(q,'bill',BC,BR); M=e.matrix_basis if False else Matrix.Translation(BC)@Euler(BR).to_matrix().to_4x4()
WA,WB=13.0,2.2   # the two walls it hangs from
def truss(x,z,y0,y1,h=.9,w=.7,r=.05,bend=0.):
    n=max(2,int(abs(y1-y0)/.95)); P=lambda i,a,b:(x+a*w/2,y0+(y1-y0)*i/n,z+b*h/2-bend*(i/n)**2)
    for a,b in((-1,-1),(1,-1),(-1,1),(1,1)): tube([P(i,a,b) for i in range(n+1)],r,steel)
    for i in range(n):
        e=1 if i%2 else -1
        for a in(-1,1): tube([P(i,a,-e),P(i+1,a,e)],r*.6,rusty)
        for b in(-1,1): tube([P(i,-1,b),P(i,1,b)],r*.6,rusty)
truss(-6.1,24.2,WA,WB); truss(-5.0,19.5,WA,8.6); truss(-5.0,19.5,WB,4.6,bend=.9)   # the lower beam has snapped
for y in(WA-.1,WB+.1):
    for x,z in((-6.1,24.2),(-5.0,19.5)): box((x,y,z),(1.3,.16,1.5),steel,bev=.02)
for lx in(-3.2,-1.1,1.1,3.2):
    p=M@Vector((lx,1.2,BH/2-.2)); tube([p,(-6.3,p.y,23.8)],.06,steel)
for lx,on in((-3.2,1),(-1.1,1)): p=M@Vector((lx,1.2,-BH/2+.3)); tube([p,(-5.2,p.y,19.7)],.06,rusty)
p=M@Vector((3.1,1.2,-BH/2+.2)); tube([p,p+Vector((.5,-.5,-.9)),p+Vector((.4,-.3,-1.9))],.06,rusty,True)
for lx,y,z in((-BWd/2,WA-.2,29.5),(BWd/2,WB+.2,30.5),(-BWd/2+.6,WA-.2,32),(BWd/2-.6,WB+.2,33)): cable(M@Vector((lx,.6,BH/2+.2)),(-9.3,y,z),.12,.035,dark,8)
# panels that have come out of the face, hanging by their ribbon
pw,ph=BWd/12,BH/7
for i,j,rx,rz,out in((10,0,-1.0,.15,.5),(11,0,-1.35,-.2,.65),(11,1,-.5,.1,.3),(9,0,-.35,0,.2),(3,5,-.4,.1,.25),(2,1,-.8,-.1,.4)):
    c=Vector((-BWd/2+(i+.5)*pw,-.04,-BH/2+(j+.5)*ph)); o=box(M@c,(pw*.97,.05,ph*.97),dark,bev=.01); o.rotation_euler=Euler(BR).to_matrix().to_euler()
    q=box(M@(c+Vector((.05,-out*.6,-ph*.45-out*.3))),(pw*.96,.09,ph*.96),steel,bev=.015); q.rotation_euler=(Euler(BR).to_matrix()@Euler((rx,rz,rz)).to_matrix()).to_euler()
    for k in range(3): dangle(M@(c+Vector((R.uniform(-.2,.2),-.1,0))),R.uniform(.6,2.6),.014,dark,.3)
for k in range(14): p=M@Vector((R.uniform(-BWd/2,BWd/2),.6,-BH/2-.2)); dangle(p,R.uniform(.6,3.2),R.choice((.015,.03)),dark,.4)
# wires over the crossing
E1,E2,S1,S2=-13.4,-23.4,12.6,2.6
for a,b,q in(((E1,S1,22),(E2,S1+2,25),2.2),((E1,S1+3,31),(E2,S2-1,24),3.4),((E1,S2-1,19),(E2,S1+1,28),2.6),((E1+4,S1,36),(E1+3,S2,26),2.4),((E2-2,S1,33),(E2-3,S2,22),2.),((E1,S2,30),(E2,S2-2,27),2.8)): cable(a,b,q,.03,dark,24)
for k in range(5): cable((E1,S1+5+k*.25,25+k*.3),(E2,S2-3-k*.3,24+k*.35),R.uniform(1.2,2.6),.018,dark,20)
# bent street lamp
LD=Vector((-10.4,-1.4,0)); tube([Vector(p)+LD for p in((-6.2,7,0),(-6.1,7,4.5),(-5.7,6.8,7.2),(-4.6,6.2,8.6),(-3.6,5.6,8.7))],.085,steel,True); q=new_objs(lambda:[box((0,0,0),(.95,.36,.16),steel,bev=.05),box((0,0,-.085),(.7,.26,.02),m_emit('slamp',30,cam=.5),lg='street',bev=0)])[0]; merge(q,'sl',Vector((-3.3,5.45,8.62))+LD,(.12,.28,-.5))
box((-15,-1,.2),(5,2.5,.1),m_emit('fire',14,cam=.6),lg='street',bev=0)
box((-22,4,-.35),(90,90,.5),dconc,bev=0); [setattr(o,'scale',(R.uniform(.5,1.6),)*3) for o in [obj('s',R.choice(ch),None,(R.uniform(-31,-13),R.uniform(-5,13),R.uniform(-.1,.1)),(R.random()*6,R.random()*6,R.random()*6)) for k in range(150)]]
# moonlight, raking
lt=bpy.data.lights.new('moon','SUN'); lt.energy=2.2; lt.angle=.02; lo=bpy.data.objects.new('moon',lt); bpy.context.scene.collection.objects.link(lo); lo.rotation_euler=(math.radians(38),math.radians(46),math.radians(8)); lo.lightgroup='moon'
# sky
wd=bpy.data.worlds.new('sky'); bpy.context.scene.world=wd
try: wd.use_nodes=True
except Exception: pass
class WG(G):
    def __init__(s,w): s.m=w; s.t=w.node_tree; s.t.nodes.clear(); s.cache={}
g=WG(wd); v=g.n('TexCoord',out='Generated'); x,y,z=g.xyz(v); zz=g.math('MAXIMUM',z,.12); pv=g.vec(x/zz,y/zz,0.)
c=g.noise(pv,1.5,12,.62,.6); c2=g.noise(pv,.55,5,.5); cl=g.ss(c*.65+c2*.35,.36,.66)
m=g.n('VectorMath',{'operation':'DOT_PRODUCT'},{0:v,1:MD},'Value'); gl=g.math('POWER',g.math('MAXIMUM',m,0.),26.)
bg=g.n('Background',ins={0:g.grey(cl*.20+.018+gl*cl*1.1+gl*.18),1:1.}); o=g.t.nodes.new('ShaderNodeOutputWorld'); g.t.links.new(bg.o,o.inputs[0]); wd.lightgroup='sky'
# flat on your back in the crossing, head tipped over
CAM,YAW,P,ROLL={'h':((-18.0,8.2,1.5),-41,87,14),'i':((-18.4,7.6,1.5),-36,84,20),'j':((-19.6,5.6,1.5),-45,82,-12)}[A.get('cam','i')]
s=setup(CAM,P,GR,W,H,SPP,yaw=YAW,roll=ROLL,haze=.0042,world=True,box_c=(-18,8,70),box_s=(260,260,150),aniso=.3); TAG='tower'+('_'+A['cam'] if 'cam' in A else '')
json.dump({'cam':CAM,'basis':list(s['basis']),'screens':[[*BC,*BR,BWd,BH]],'facade':{'y':Y,'x0':X0,'bw':BW,'fh':FH,'n':N,'nb':NB}},open(os.path.join(OUT,TAG+'.json'),'w'))
render(TAG,GR)
