import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
A=args(); W=int(A.get('w',768)); H=int(W*.7); SPP=int(A.get('spp',48)); FIG=A.get('fig'); q=1 if W>1400 else .5
reset(); R.seed(11)
HW=1.55; CH=2.85; L=33.
T=[f't{i}' for i in range(4)]; RM=[f'r{i}' for i in range(8)]; GR=T+RM+['crt','exit','moon','back']; R2=random.Random(3)
wall=m_wall('wall',(.50,.52,.44),(.10,.24,.20)); flo=m_floor('floor',smear=(-.15,1.2,15.)); conc=m_concrete('conc')
white=m_metal('white',(.55,.55,.50),.35,.4); steel=m_metal('steel',(.32,.33,.33),.35,.33,.85); dark=m_plain('dark',(.02,.02,.02),.6); rubber=m_plain('rub',(.025,.024,.022),.7)
ctile=m_plain('ctile',(.50,.47,.39),.95,dirt=.8,bs=260,bd=.003); paper=m_plain('paper',(.62,.57,.45),.9,dirt=.55); plast=m_concrete('plast',(.38,.35,.30),(.60,.56,.49),.3,.004)
glass=m_glass('glass'); doorm=m_metal('door',(.13,.20,.18),.42,.4); wood=m_plain('body',(.07,.065,.058),.42,dirt=.5); copper=m_metal('pipe',(.24,.24,.22),.7,.5)
cloth=m_plain('cloth',(.56,.53,.45),.95,dirt=.9,bs=400,bd=.002)
sx=lambda m:max(2,int(m/(.018/q)))
# --- shell, with door openings
doors=[(-1,4.2,'lit'),(1,6.6,'open'),(-1,10.2,'open'),(1,13.5,'lit'),(-1,17.,'lit'),(1,20.4,'open'),(-1,24.,'open'),(1,27.5,'lit')]
DW=1.12; DH=2.12
for sd in (-1,1):
    ds=[(y,k) for a,y,k in doors if a==sd]
    def keep(s,t,ds=ds):
        y=-1.5+s*(L+1.5); z=t*CH; return not any(abs(y-d)<DW/2 and z<DH for d,_ in ds)
    grid((sd*HW,-1.5,0),(0,L+1.5,0),(0,0,CH),sx(L+1.5)//(1),sx(CH),wall,keep)
grid((-HW,-1.5,0),(2*HW,0,0),(0,L+1.5,0),sx(2*HW),sx(L+1.5),flo)
# end wall with double doors, light behind them
for x in (-1,1): grid((x*1.0 if x<0 else 1.0,L-1,0),(HW-1.0 if x>0 else -(HW-1.0),0,0),(0,0,CH),sx(.55),sx(CH),wall)
grid((-1.0,L-1,2.2),(2,0,0),(0,0,CH-2.2),60,30,wall)
for x,a in ((-1,.95),(1,.25)):
    def leaf(x=x):
        box((x*-.49,0,.0),(.96,.045,2.14),doorm); cyl((x*-.62,-.03,.42),(x*-.62,.03,.42),.17,glass); tube([(x*-.62+math.cos(i/24*math.tau)*.18,-.03,.42+math.sin(i/24*math.tau)*.18) for i in range(24)],.012,steel,cyc=True)
        box((x*-.12,-.03,0),(.12,.006,.4),steel)
    os_,_=new_objs(leaf); merge(os_,'leaf',(x*.99,L-1,1.09),(0,0,x*a))
box((0,L+2.2,1.4),(4,.02,3),m_emit('backl',9),lg='back',bev=0); grid((-2,L-1,0),(4,0,0),(0,4,0),50,50,flo)
for x in(-2.,2.): box((x,L+1,1.4),(.1,4,3),conc)
box((0,L+1,2.95),(4,4,.1),conc)
# side rooms
for sd,y,k in doors:
    X=sd*HW
    for dy in (-1,1): box((X,y+dy*(DW/2+.03),DH/2),(.20,.07,DH+.06),white)
    box((X,y,DH+.03),(.20,DW+.13,.08),white)
    def slab():
        box((0,DW/2,0),(.045,DW-.02,DH-.02),doorm); box((-sd*.026,DW/2,-.75),(.004,DW-.16,.42),steel,bev=0); cyl((-sd*.03,DW-.12,-.03),(-sd*.09,DW-.12,-.03),.012,steel); cyl((-sd*.09,DW-.12,-.03),(-sd*.09,DW-.25,-.03),.011,steel)
        box((-sd*.028,DW*.72,.45),(.01,.16,.62),dark); 
    o,_=new_objs(slab); merge(o,'slab',(X+sd*.02,y-DW/2,DH/2),(0,0,sd*-R2.uniform(1.25,1.5) if k=='lit' else sd*-R.uniform(1.0,1.45) if R.random()<.99 else 0))
    rx=X+sd*2.2; ri=[d[1] for d in doors].index(y)
    box((rx+sd*.1,y,1.45),(.1,4.4,3),conc); box((X+sd*1.2,y-1.9,1.45),(2.4,.1,3),conc); box((X+sd*1.2,y+1.9,1.45),(2.4,.1,3),conc); box((X+sd*1.2,y,2.95),(2.4,4,.1),conc)
    grid((min(X,rx),y-2,0),(2.2,0,0),(0,4,0),60,100,flo)
    if k=='open':
        box((rx,y+.2,1.75),(.02,1.3,1.2),m_emit('moonw',3.2),lg='moon',bev=0)
        for i in range(-2,3): box((rx-sd*.05,y+.2+i*.27,1.75),(.05,.03,1.25),white)
    # the lamp in this room: a caged work light, low enough to throw the doorway across the hall
    lx,ly,lz=X+sd*1.75,y+.62,1.62+.25*(ri%3)
    box((lx+sd*.05,ly,lz),(.05,.62,.46),dark,bev=.01); box((lx,ly,lz),(.02,.52,.36),m_emit('rm%d'%ri,95,cam=26),lg=RM[ri],bev=0)
    for q in(-.17,0,.17): box((lx-sd*.04,ly+q,lz),(.008,.010,.44),steel,bev=0)
    for q in(-.4,.4): tube([(lx+sd*.05,ly+q,lz+.2),(lx+sd*.05,ly+q*1.3,0)],.014,steel)
# rails, conduit, skirting
for sd in(-1,1):
    ys=sorted(y for a,y,_ in doors if a==sd); seg=[-1.2]+[v for y in ys for v in (y-DW/2-.12,y+DW/2+.12)]+[L-1.1]
    for a,b in zip(seg[::2],seg[1::2]):
        dr=R.random()<.3 and a>2
        tube([(sd*(HW-.075),a,.92),(sd*(HW-.075),b,.92 if not dr else .25)],.028,wood); box((sd*(HW-.012),(a+b)/2,.06),(.03,b-a,.12),rubber,bev=.004)
        for k in range(int((b-a)/1.1)+1):
            if not dr: box((sd*(HW-.035),a+.15+k*1.1,.92),(.07,.03,.03),steel)
    tube([(sd*(HW-.03),-1.5,2.42),(sd*(HW-.03),L-1,2.42)],.013,white)
    for k in range(int(L/1.5)): box((sd*(HW-.03),k*1.5,2.42),(.035,.02,.045),steel)
for (sd,y) in((-1,2.35),(1,3.9),(1,9.),(-1,13.)): box((sd*(HW-.02),y,1.28),(.03,.085,.125),white)
# --- ceiling: grid, tiles, plenum
box((0,L/2,3.75),(3.4,L+3,.1),conc,bev=0)
for sd in(-1,1): box((sd*1.62,L/2,3.3),(.1,L+3,1.),conc,bev=0)
for x,r,m in((-1.0,.10,copper),(-.72,.05,steel),(.35,.19,steel),(1.05,.06,copper),(1.2,.035,copper)): tube([(x,-1.5,3.35+r*.5),(x,L,3.35+r*.5)],r,m,res=8)
P0=.61; nx=5; ox=-nx*P0/2
lamps=[1.15+i*3.05 for i in range(10)]
lampcell=set((2,int((y+1.22)//P0)+j) for y in lamps for j in(0,1))
for i in range(nx+1): 
    tube([(ox+i*P0,-1.2,CH),(ox+i*P0,L-1,CH)],.0,None) if 0 else box((ox+i*P0,L/2-1,CH),(.024,L,.03),white,bev=0)
ny=int((L)/P0)
tms=[box_me(P0-.02,P0-.02,.016,.002) for _ in range(1)]
for j in range(ny):
    y=-1.22+j*P0
    if R.random()>.05: box((0,y,CH),(nx*P0,.024,.03),white,bev=0,rot=(0,R.gauss(0,.004),0))
    for i in range(nx):
        if (i,j) in lampcell: continue
        r=R.random(); c=(ox+(i+.5)*P0,y+P0/2,CH+.014); dens=.34+.22*mn.noise(Vector((i*.3,j*.21,0)))
        if r<dens: 
            if r<.055: obj('tl',tms[0],ctile,(c[0],c[1]+.05,CH-.2),(R.uniform(.7,1.3)*R.choice((-1,1)),R.gauss(0,.2),0))
            continue
        obj('tl',tms[0],ctile,c,(R.gauss(0,.012),R.gauss(0,.012),R.gauss(0,.01)))
# --- lamps
for i,y in enumerate(lamps):
    g=T[min(i,3)]; hang=i in(1,3,6); em=m_emit('tube%d'%i,42,cam=16)
    def lamp():
        box((0,0,.055),(.58,1.2,.07),white); box((-.28,0,.0),(.02,1.2,.07),white); box((.28,0,0),(.02,1.2,.07),white)
        for x in((-.13,.13) if i not in(3,) else(-.13,)): cyl((x,-.56,-.012),(x,.56,-.012),.0165,em,16,lg=g); box((x,-.58,0),(.045,.03,.05),white); box((x,.58,0),(.045,.03,.05),white)
    o,_=new_objs(lamp)
    if hang:
        merge(o,'lamp',(.06*(i-3),y,CH-.33),(R.choice((-1,1))*.42,R.gauss(0,.12),R.gauss(0,.1))); 
        for x in(-.2,.2): cable((x,y+.4,3.5),(x*1.1,y+.45,CH-.05),-.05,.004,dark)
    else: merge(o,'lamp',(0,y,CH-.02),(0,0,0))
# cables
for k in range(26):
    y=R.uniform(1.2,28); dangle((R.uniform(-1.1,1.1),y,3.3),R.uniform(.7,1.7),R.choice((.004,.006,.009)),dark,.16)
for k in range(9):
    y=R.uniform(1.5,24); cable((R.uniform(-1.2,0),y,3.2),(R.uniform(0,1.2),y+R.uniform(.6,2.5),3.1),R.uniform(.5,.95),R.choice((.006,.01)),dark)
# exit sign
def ex(): box((0,0,0),(.42,.07,.2),white); box((0,-.037,0),(.38,.004,.16),m_emit('ex',26,cam=3),lg='exit',bev=0)
o,_=new_objs(ex); merge(o,'exit',(0.02,22.6,2.42),(0,.16,0)); tube([(-.15,22.6,2.5),(-.15,22.6,2.9)],.006,steel)
box((-1.38,7.6,2.3),(.12,.24,.12),white); box((-1.31,7.6,2.3),(.02,.16,.07),m_emit('ex2',20,cam=3),lg='exit',bev=0)
# --- debris
ch=[chunk_me(i) for i in range(9)]; [m.materials.append(plast) for m in ch]
edge=lambda r:(lambda x:(x,r.uniform(.6,30),.0))(math.copysign(HW-.05-abs(r.gauss(0,.36)),r.random()-.5))
allw=lambda r:(r.uniform(-1.45,1.45),r.uniform(.5,31),.0)
scatter(ch,plast,int(1500),edge,.012,.17); scatter(ch,plast,900,allw,.006,.05)
br=box_me(.23,.11,.07,.008); br.materials.append(m_plain('brick',(.25,.085,.05),.95,dirt=.6,bs=60,bd=.006)); scatter([br],None,46,edge,.7,1.05,.5)
st=[shard_me(.28,.014) for _ in range(7)]; [m.materials.append(ctile) for m in st]; scatter(st,ctile,95,lambda r:(r.uniform(-1.3,1.3),r.uniform(1.6,30),.012),.25,1.15,.07)
gs=[shard_me(.05,.003,2,.7) for _ in range(6)]; [m.materials.append(glass) for m in gs]; scatter(gs,glass,420,allw,.3,1.5,.08)
pp=[paper_me(i) for i in range(8)]; [m.materials.append(paper) for m in pp]; scatter(pp,paper,85,lambda r:(r.uniform(-1.4,1.4),r.uniform(1.3,28),.006),.9,1.05,.03)
# --- gurney with the set on it
def gurney():
    for x in(-.33,.33):
        tube([(x,-.95,.62),(x,.95,.62)],.016,steel); tube([(x,-.7,.18),(x,.7,.18)],.013,steel); tube([(x,-.62,.6),(x,.45,.2)],.012,steel); tube([(x,.62,.6),(x,-.45,.2)],.012,steel)
        for y in(-.7,.7):
            cyl((x,y,.18),(x,y,.10),.012,steel); cyl((x-.014,y,.07),(x+.014,y,.07),.068,rubber); cyl((x-.018,y,.07),(x+.018,y,.07),.03,steel)
        tube([(x*1.1,-.5,.66),(x*1.1,-.5,.9),(x*1.1,.45,.9),(x*1.1,.45,.66)],.010,steel)
    for y in(-.95,.95): tube([(-.33,y,.62),(-.33,y,.86),(.33,y,.86),(.33,y,.62)],.014,steel)
    m=box((0,0,.68),(.64,1.84,.10),cloth,bev=.04)
    # sheet sliding off
    g=grid((-.40,-.86,.742),(.84,0,0),(0,1.3,0),70,90,cloth)
    for v in g.data.vertices:
        c=v.co; ov=max(0,-.33-c.x)+max(0,c.x-.33); f=mn.noise(Vector((c.x*4,c.y*3,1)))*.03+mn.noise(Vector((c.x*13,c.y*7,4)))*.010
        c.z+=abs(f); 
        if ov>0: s=math.copysign(1,c.x); c.x=s*(.335+.02*math.sin(c.y*17)); c.z-=ov*2.6*(1+.35*mn.noise(Vector((c.y*2.2,0,s))))
o,_=new_objs(gurney); GX,GY,GA=.66,2.75,-.16; merge(o,'gurney',(GX,GY,0),(0,0,GA))
sm=m_screen('crtglass',5.,None if FIG else 1.); SW=.50; o=crt(SW,(wood,dark,steel),sm,'crt'); SL=(.50,2.18,.75+.5*SW*.76*1.22+.012); SR=(.0,.045,-.24); merge(o,'crt',SL,SR)
for s in(-1,1): tube([(SL[0]+.05*s,SL[1]+.25,SL[2]+.2),(SL[0]+.05*s+s*.23,SL[1]+.27,SL[2]+.62)],.0028,steel)
cable((SL[0],SL[1]+.45,SL[2]-.1),(HW-.04,3.9,1.28),.75,.006,dark)
# --- wheelchair on its side, iv stand
def chair():
    for x in(-.29,.29):
        for r,t in((.30,.013),(.27,.006)): tube([(x,math.cos(i/40*math.tau)*r,.30+math.sin(i/40*math.tau)*r) for i in range(40)],t,rubber if t>.01 else steel,cyc=True)
        for i in range(18): a=i/18*math.tau; tube([(x,0,.3),(x,math.cos(a)*.29,.3+math.sin(a)*.29)],.0016,steel,res=1)
        cyl((x-.03,0,.3),(x+.03,0,.3),.025,steel); s=.8*x
        tube([(s,.24,.95),(s,.2,.92),(s,.18,.48),(s,-.25,.48),(s,-.32,.12),(s,-.45,.1)],.012,steel); tube([(s,.18,.70),(s,-.18,.70),(s,-.2,.48)],.011,steel); cyl((s-.012,-.3,.08),(s+.012,-.3,.08),.075,rubber); box((s*.6,-.47,.10),(.14,.18,.012),dark)
    box((0,-.03,.48),(.44,.42,.02),dark); b=box((0,.19,.72),(.44,.02,.40),dark)
o,_=new_objs(chair); merge(o,'chair',(-.72,4.5,0),(0,0,-.55))
def iv():
    cyl((0,0,.05),(0,0,1.9),.011,steel)
    for i in range(5): a=i/5*math.tau; tube([(0,0,.09),(math.cos(a)*.26,math.sin(a)*.26,.05)],.011,steel); cyl((math.cos(a)*.26-.01,math.sin(a)*.26,.025),(math.cos(a)*.26+.01,math.sin(a)*.26,.025),.025,rubber)
    tube([(-.12,0,1.86),(-.1,0,1.83),(0,0,1.88),(.1,0,1.83),(.12,0,1.86)],.005,steel,True); box((.1,0,1.66),(.10,.03,.24),m_plain('bag',(.45,.38,.28),.2,dirt=.3),bev=.014); cable((.1,0,1.54),(.3,.1,.02),.1,.003,rubber)
o,_=new_objs(iv); merge(o,'iv',(-1.02,3.05,0),(0,-.05,.4))
def bench():
    for i in range(4): box((0,i*.52,.45),(.42,.47,.035),m_plain('seat%d'%i,(.35,.11,.04),.4,dirt=.6),bev=.015); box((.2,i*.52,.68),(.03,.47,.34),m_plain('sb%d'%i,(.35,.11,.04),.4,dirt=.6),rot=(0,.15,0),bev=.012)
    tube([(.02,-.2,.41),(.02,1.76,.41)],.02,steel)
    for y in(0,1.55): tube([(-.2,y,0),(.02,y,.4),(.22,y,0)],.014,steel)
o,_=new_objs(bench); merge(o,'bench',(1.22,8.1,0),(0,.0,0))
ink=m_plain('ink',(.035,.006,.005),.38,dirt=.3,bs=80,bd=.002)
scrawl('THEY HEAR',(-(HW-.017),1.05,1.86),(0,1,0),.30,ink); scrawl('YOU',(-(HW-.017),1.35,1.40),(0,1,0),.34,ink)
for k in range(7): hand((-(HW-.014),5.6+k*.42+R.gauss(0,.08),1.25+R.gauss(0,.16)),ink)
CAM=(0,0,1.42)
gr=['back','t0'] if FIG else GR
s=setup(CAM,-1.5,gr,W,H,SPP,haze=.028,box_c=(0,L/2,1.9),box_s=(9,L+9,4.2))
if FIG:
    # the figure, frame by frame: only the middle of the picture, only the two lamps that reach it
    for o in s.objects:
        if o.lightgroup and o.lightgroup not in gr: o.hide_render=True
    BOX=(.5-21/120,6/84,.5+21/120,66/84); r=s.render; r.use_border=r.use_crop_to_border=True; r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=BOX
    skin=m_flesh('flesh',(.20,.17,.14)); gown=m_flesh('gown',(.36,.34,.29),.9); hair=m_flesh('hair',(.012,.010,.009),.45)
    FR=[(y,p) for y in(18,10,5.5) for p in 'abcd']+[(3.1,'e'),(1.35,'f'),(4.5,'a')]; FR[4]=(12,'a'); FR[8]=(7.5,'a')   # the page uses 0, 4, 8, 14 and 12, in that order: ever closer, in the light of the far door
    for i,(y,p) in enumerate(FR):
        if FIG!='all' and str(i) not in FIG.split(','): continue
        f=figure(skin,gown,hair,p,seed=1+i); f.location=({18:.04,10:-.05,5.5:-.42,3.1:-.42,1.35:-.10,4.5:-.06,12:-.05,7.5:-.055}[y] if p!='d' else 0,y,0); f.rotation_euler=(0,0,.10 if p in 'ab' else 0)
        render('fig%02d'%i,gr,depth=False)
        for o in list(f.children): bpy.data.objects.remove(o)
        bpy.data.objects.remove(f)
    json.dump({'box':BOX,'n':len(FR)},open(os.path.join(OUT,'fig.json'),'w'))
else:
    json.dump({'cam':CAM,'basis':list(s['basis']),'screens':[[*SL,*SR,SW,SW*.76]]},open(os.path.join(OUT,'corridor.json'),'w'))
    render('corridor',gr)
