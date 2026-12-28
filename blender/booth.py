import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
A=args(); W=int(A.get('w',768)); H=int(W*2/3); SPP=int(A.get('spp',48)); FIG=A.get('fig')
reset(); R.seed(21)
AT=[f'a{i}' for i in range(6)]; GR=AT+['moon','neon','end','desk',*[f'm{i}' for i in range(9)]]
wall=m_wall('wall',(.40,.40,.34),(.24,.22,.17),split=1.0,brick=False,disp=False); conc=m_concrete('conc',(.27,.26,.24),(.50,.48,.44),.6,.015); tilef=m_floor('tf',(.40,.38,.34),(.30,.27,.24),.6,wet=.03); 
steel=m_metal('steel',(.24,.25,.25),.35,.35,.7); white=m_metal('white',(.52,.51,.46),.35,.4); body=m_plain('body',(.085,.08,.072),.40,dirt=.6); beige=m_plain('beige',(.36,.32,.25),.45,dirt=.6); dark=m_plain('dark',(.018,.018,.018),.5); rusty=m_metal('rusty',(.14,.11,.09),1.0,.7)
glass=m_glass('glass',dirt=.35); gcl=m_glass('gcl',(.93,.96,.95),dirt=.10); paper=m_plain('paper',(.62,.57,.46),.9,dirt=.5); wood=m_plain('wood',(.15,.09,.05),.45,dirt=.6,bs=20,bd=.002); shut=m_metal('shut',(.33,.35,.34),.55,.4,.3); cloth=m_plain('cloth',(.30,.05,.04),.95,dirt=.7); red=m_plain('red',(.32,.03,.02),.35,dirt=.4); plast=m_concrete('plast',(.36,.34,.30),(.58,.55,.49),.3,.005); ctile=m_plain('ctile',(.46,.43,.36),.95,dirt=.8,bs=260,bd=.003)
# ---- booth
BX=2.0; WX=1.62; Z0,Z1=1.08,2.38; YW=2.02
for s in(-1,1): box((s*BX,.3,1.3),(.1,3.6,2.7),wall,bev=0); box((s*(BX+WX)/2,YW,1.3),(BX-WX,.14,2.7),wall,bev=.01)
box((0,YW,Z0/2),(2*WX,.14,Z0),wall,bev=.01); box((0,YW,(Z1+2.66)/2),(2*WX,.14,2.66-Z1),wall,bev=.01)
grid((-BX,-1.5,0),(2*BX,0,0),(0,3.5,0),160,140,tilef)
for i in range(7):
    for j in range(6):
        if R.random()<.80: box((-BX+.3+i*.6,-1.2+j*.6,2.62),(.585,.585,.016),ctile,rot=(R.gauss(0,.012),R.gauss(0,.012),0),bev=.002)
for i in range(8): box((-BX+i*.6,.3,2.61),(.024,3.6,.03),white,bev=0)
for j in range(7): box((0,-1.5+j*.6,2.61),(4,.024,.03),white,bev=0)
box((0,.3,3.1),(4.2,3.8,.1),conc,bev=0); box((0,YW+.02,2.9),(4.2,.12,.55),conc,bev=0)
for k in range(9): dangle((R.uniform(-1.5,1.5),R.uniform(.9,1.9),2.75),R.uniform(.25,.75),R.choice((.004,.007)),dark,.12)
# window frame and what is left of the glass
for s in(-1,1): box((s*WX,YW-.02,(Z0+Z1)/2),(.07,.2,Z1-Z0),steel)
for z in(Z0,Z1): box((0,YW-.02,z),(2*WX,.2,.07),steel)
def shard(p,dirv,wd,ln):
    p=Vector(p); d=Vector(dirv).normalized(); n=Vector((0,1,0)).cross(d); bm=bmesh.new()
    pts=[p-n*wd/2,p-n*wd*.12*R.random()+d*ln*R.uniform(.45,.7)-n*wd*.1,p+d*ln+n*R.uniform(-.3,.3)*wd,p+n*wd*.25+d*ln*R.uniform(.3,.6),p+n*wd/2]
    v=[bm.verts.new((q.x,q.y+R.gauss(0,.001),q.z)) for q in pts]; f=bm.faces.new(v); e=bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,vec=(0,.006,0),verts=[a for a in e['geom'] if isinstance(a,bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); obj('sh',from_bm(bm),gcl)
x=-WX
while x<WX:
    w=R.uniform(.08,.34); shard((x+w/2,YW,Z0+.03),(R.gauss(0,.3),0,1),w*1.15,R.choice((.03,.06,.10,.22))*R.uniform(.6,1.3)); shard((x+w/2,YW,Z1-.03),(R.gauss(0,.3),0,-1),w*1.15,R.choice((.04,.09,.16,.34))*R.uniform(.6,1.2)); x+=w
for s in(-1,1):
    z=Z0
    while z<Z1: w=R.uniform(.1,.3); shard((s*(WX-.03),YW,z+w/2),(-s,0,R.gauss(0,.4)),w*1.1,R.uniform(.05,.3)); z+=w
# desk
box((0,1.52,.74),(3.7,.92,.045),wood,bev=.008); box((0,1.08,.66),(3.7,.03,.14),steel); box((0,1.9,.37),(3.7,.03,.72),dark)
for s in(-1.75,-.6,.6,1.75): box((s,1.5,.36),(.05,.8,.72),steel)
SC=[]; sm=m_screen('glass_crt',4.2); mats=lambda:(R.choice((body,beige,body)),dark,steel)
def mon(x,y,z,w,yaw,pitch,lg,roll=0):
    lg=f'm{len(SC)}'  # every set throws its own light
    o=crt(w,mats(),sm,lg); merge(o,'m',(x,y,z),(pitch,roll,yaw)); SC.append([x,y,z,pitch,roll,yaw,w,w*.76])
mw=.37; mz=.765+mw*.76*1.22/2
mon(0,1.50,mz,mw,0,0,'mC'); mon(-.50,1.46,mz,mw,.32,0,'mL'); mon(.50,1.47,mz,mw,-.30,0,'mR'); mon(-.98,1.28,mz,mw,.66,0,'mL',.02); mon(.98,1.30,mz,mw,-.64,0,'mR')
for s,lg in((-1,'mL'),(1,'mR')):
    X=s*1.14; Yy=1.70
    box((X,Yy+.16,1.235),(.56,.42,.02),steel); box((X,Yy+.16,1.655),(.56,.42,.02),steel)
    for dx in(-.27,.27):
        for dy in(-.0,.34): box((X+dx,Yy+dy,1.4),(.025,.025,1.35),steel,bev=0)
    mon(X,Yy,1.245+.17,.36,-s*.52,0,lg); mon(X,Yy,1.665+.17,.36,-s*.52,.12,lg,.05*s)
# console: buttons, sliders, small lamps
con=new_objs(lambda:[box((0,0,0),(1.1,.27,.05),beige,bev=.012)]+[box((-.48+i*.052,-.06+j*.055,.032),(.034,.034,.016),R.choice((dark,dark,red,white)),bev=.004) for i in range(12) for j in range(3)]+[box((.2+i*.05,.0,.027),(.006,.19,.004),dark,bev=0) for i in range(6)]+[box((.2+i*.05,R.uniform(-.07,.07),.037),(.026,.014,.018),white,bev=.003) for i in range(6)])[0]; merge(con,'con',(-.12,1.17,.80),(.16,0,.03))
for i in range(5): box((-.62+i*.052,1.215,.852),(.010,.010,.006),m_emit('led%d'%i,14,cam=6),lg='desk',bev=0)
def mug(): cyl((0,0,0),(0,0,.095),.041,white,28); cyl((0,0,.0952),(0,0,.0955),.036,dark,24); tube([(.038,0,.075),(.068,0,.07),(.068,0,.03),(.038,0,.02)],.006,white,True)
q,_=new_objs(mug); merge(q,'mug',(.62,1.14,.765),(0,0,.8))
def phone(): box((0,0,.03),(.20,.22,.06),red,bev=.02); tube([(-.11,-.02,.085),(-.09,0,.10),(.09,0,.10),(.11,-.02,.085)],.018,red,True)
q,_=new_objs(phone); merge(q,'ph',(.92,1.02,.765),(0,0,-.5))
def lamp():
    cyl((0,0,0),(0,0,.02),.08,dark,30); tube([(0,0,.02),(-.10,.05,.24),(.08,-.03,.44)],.008,steel); cyl((.08,-.03,.44),(.15,-.07,.37),.028,red,24,r2=.075); 
    o=obj('bulb',chunk_me(1,1,2,0),m_emit('bulb',55,cam=14),(.135,-.06,.385)); o.scale=(.05,)*3; o.lightgroup='desk'
q,_=new_objs(lamp); merge(q,'lamp',(-.80,1.06,.765),(0,0,.25))
pp=[paper_me(i) for i in range(6)]; [m.materials.append(paper) for m in pp]
scatter(pp,paper,16,lambda r:(r.uniform(-1.3,1.3),r.uniform(1.06,1.25),.766),.8,1.0,.02); scatter(pp,paper,14,lambda r:(r.choice((-1,1))*(BX-.056),r.uniform(.5,1.8),r.uniform(1.3,2.1)),.7,1.0,.0)
for o in bpy.context.scene.objects:
    if o.name.startswith('s') and o.data in pp and abs(o.location.x)>1.9: o.rotation_euler=(0,math.copysign(math.pi/2,-o.location.x),R.gauss(0,.08))
gs=[shard_me(.04,.004,2,.7) for _ in range(6)]; [m.materials.append(glass) for m in gs]; scatter(gs,glass,130,lambda r:(r.uniform(-1.6,1.6),r.uniform(1.06,1.45),.768),.3,1.3,.1)
for k in range(12): x=R.uniform(-1.3,1.3); cable((x,1.85,1.0),(x+R.uniform(-.4,.4),1.9,.8),.12,.006,dark)
for s in(-1,1): cable((s*1.1,1.95,1.9),(s*.45,1.88,1.1),.10,.008,dark); cable((s*1.2,1.95,1.5),(s*.9,1.7,.95),.06,.008,dark)
# ---- atrium
G0=-2.8; AX=8.; L1,L2=.15,4.25; Y0,Y1=2.3,58.; GI=4.6; TOP=9.2
grid((-AX-3,Y0,G0),(2*AX+6,0,0),(0,Y1-Y0,0),240,560,m_floor('af',(.44,.42,.38),(.20,.10,.075),1.2,wet=.045))
shards=[shard_me(.5,.012,2,.7) for _ in range(5)]; [m.materials.append(glass) for m in shards]
ys=[Y0+i*5.2 for i in range(11)]
em={a:m_emit('e'+a,24,cam=9) for a in AT}
for s in(-1,1):
    for L in(L1,L2,TOP):
        cx=s*(GI+AX+3)/2; 
        for i,y in enumerate(ys):
            brk=(s,L,i) in((-1,L2,3),(1,L1,5))
            box((cx+(s*1.0 if brk else 0),y+2.6,L-.2),(AX+3-GI-(2.0 if brk else 0),5.2,.38),conc,rot=(0,s*.14 if brk else 0,0),bev=.02)
            if brk:
                for k in range(26): yy=y+R.uniform(0,5.2); tube([(s*(GI+2.1),yy,L-.2),(s*(GI+1.3),yy+R.gauss(0,.2),L-.3),(s*(GI+R.uniform(.1,.9)),yy+R.gauss(0,.4),L-R.uniform(.4,1.6))],.014,rusty,True)
            if L<TOP and not brk:
                box((s*GI,y+2.6,L-.05),(.12,5.2,.55),white,bev=.01); tube([(s*GI,y,L+1.05),(s*GI,y+5.2,L+1.05-(R.uniform(.1,.5) if R.random()<.2 else 0))],.035,steel)
                for k in range(4):
                    yy=y+k*1.3; tube([(s*GI,yy,L),(s*GI,yy,L+1.05)],.02,steel); r=R.random()
                    if r<.5: box((s*GI,yy+.65,L+.56),(.012,1.18,.8),glass,rot=(0,R.gauss(0,.01),0),bev=0)
                    elif r<.8:
                        for q in range(4): o=obj('sh',R.choice(shards),None,(s*GI,yy+R.uniform(.1,1.2),L+R.choice((.2,.25,.9))),(R.random()*6,math.pi/2,0)); o.scale=(R.uniform(.3,.8),)*3
    for i,y in enumerate(ys):
        box((s*(GI+.28),y,(G0+TOP)/2),(.55,.55,TOP-G0),conc,bev=.04)
        for L,ht in((G0,3.2),(L1,3.7),(L2,4.6)):
            X=s*(AX-.1); r=R.random(); box((X,y,L+ht/2),(.3,.7,ht),wall,bev=0); box((X,y+2.6,L+ht-.35),(.3,4.6,.75),wall,bev=.01)
            if r<.42: # shutter
                h=ht-.8 if R.random()<.6 else (ht-.8)*R.uniform(.4,.8); n=int(h/.11)
                for k in range(n): cyl((X,y+.35,L+ht-.75-k*.11),(X,y+4.85,L+ht-.75-k*.11+(R.gauss(0,.01))),.058,shut,8)
            elif r<.8:
                for k in range(4): box((X,y+.4+k*1.45,L+(ht-.8)/2),(.08,.07,ht-.8),steel,bev=0)
                for k in range(3):
                    if R.random()<.5: box((X,y+1.12+k*1.45,L+(ht-.8)/2),(.012,1.35,ht-.85),glass,bev=0)
            box((s*(AX+3),y+2.6,L+ht/2),(.1,5.2,ht),wall,bev=0)
            if R.random()<.55: box((X-s*.22,y+2.6,L+ht-.36),(.16,R.uniform(2,3.6),.5),R.choice((red,steel,white,beige)),rot=(R.choice((0,0,.12,-.22)),0,0),bev=.03)
        # lamps under each gallery, deeper with every group
        g=AT[min(5,i*6//10)]
        for L in(L1,L2,TOP):
            if R.random()<.86: 
                a=R.choice((0,0,0,.35)); q=new_objs(lambda:[box((0,0,.05),(.22,2.2,.07),white,bev=0),cyl((0,-1.0,-.02),(0,1.0,-.02),.03,em[g],10,lg=g)])[0]; merge(q,'l',(s*(GI+1.5),y+2.6,L-.46-a*.9),(a,0,0))
# roof trusses and the broken skylight
for i in range(15):
    y=Y0+1+i*3.9; pr=None
    for k in range(9):
        a=k/8*math.pi; p=(math.cos(a)*GI*1.02,y,TOP+math.sin(a)*2.6); q=(math.cos(a)*GI*1.02*.9,y,TOP+math.sin(a)*2.6-.5)
        if pr: tube([pr[0],p],.05,steel); tube([pr[1],q],.035,steel); tube([pr[0],q],.022,steel); tube([pr[1],p],.022,steel)
        pr=(p,q)
        if k%1==0 and i<14: tube([p,(p[0],y+3.9,p[2])],.028,steel)
    if i<14:
        for k in range(8):
            r=R.random(); a=(k+.5)/8*math.pi; c=(math.cos(a)*GI*1.02,y+1.95,TOP+math.sin(a)*2.6)
            if r<.42: box(c,(1.75,3.8,.012),glass,rot=(0,math.pi/2-a,0),bev=0)
            elif r<.5: box((c[0],c[1],c[2]-.7),(1.7,3.6,.012),glass,rot=(R.uniform(-.6,.6),math.pi/2-a+.4,0),bev=0)
for k in range(46): y=R.uniform(5,54); dangle((R.uniform(-4,4),y,R.uniform(9.5,11.4)),R.uniform(1.5,7),R.choice((.012,.02,.03)),R.choice((dark,rusty)),.7)
for k in range(12): y=R.uniform(6,50); cable((-GI,y,R.uniform(4,9)),(GI,y+R.uniform(-5,5),R.uniform(4,9)),R.uniform(.8,2.5),.02,dark,18)
# escalators
def esc():
    ang=math.atan2(2.95,7.2)
    for x in(-.62,.62): box((x,3.6,1.5),(.10,8.0,.85),steel,rot=(ang,0,0),bev=.03); box((x,3.6,2.0),(.05,8.0,.05),dark,rot=(ang,0,0),bev=.02); box((x,3.6,1.75),(.012,7.6,.5),glass,rot=(ang,0,0),bev=0)
    for k in range(24): box((0,k*.30+.1,.10+k*.123),(1.1,.31,.15),steel,bev=.004)
for x,y in((-1.9,15),(1.3,15.6)): q,_=new_objs(esc); merge(q,'esc',(x,y,G0),(0,0,0))
box((-.3,24.2,L1-.2),(9.2,2.6,.36),conc,bev=.02)
for yy in(22.95,25.45): tube([(-4.5,yy,L1+1.05),(4.5,yy,L1+1.0)],.035,steel); [tube([(-4.5+k*1.0,yy,L1),(-4.5+k*1.0,yy,L1+1.03)],.018,steel) for k in range(10)]
# dead tree in its planter
box((2.3,9.4,G0+.35),(3.4,3.4,.7),conc,bev=.05); bark=m_plain('bark',(.10,.075,.055),.95,dirt=.5,bs=40,bd=.012)
def br(p,d,l,r,n):
    pts=[p]; q=p.copy(); dd=d.copy()
    for i in range(4): dd=(dd+Vector((R.gauss(0,.22),R.gauss(0,.22),R.gauss(.04,.12)))).normalized(); q=q+dd*l/4; pts.append(q.copy())
    tube(pts,r,bark,True,res=2)
    if n: 
        for i in range(R.choice((2,3))): k=R.choice((2,3,4)); br(pts[k],(dd+Vector((R.gauss(0,.75),R.gauss(0,.75),R.gauss(.1,.35)))).normalized(),l*R.uniform(.55,.8),r*.55,n-1)
br(Vector((2.3,9.4,G0+.6)),Vector((.05,0,1)),2.1,.13,4)
# torn banners
for x,y,z,h in((-2.6,12.5,8.6,4.8),(2.9,18.,8.6,3.8),(-1.2,30,8.6,5)):
    c=grid((x-.65,y,z),(1.3,0,0),(0,0,-h),40,120,cloth,keep=lambda s,t:not(t>.62 and mn.noise(Vector((s*5,t*3,x)))>.55-(t-.62)*2.1) and mn.noise(Vector((s*6,t*9,x+9)))<.42)
    for v in c.data.vertices: q=(z-v.co.z); v.co.y+=.16*math.sin(v.co.x*4+q*.8)+.22*mn.noise(Vector((v.co.x,q*.7,x))); v.co.x+=.1*q*mn.noise(Vector((3,q*.3,x)))
    tube([(x-.75,y,z),(x+.75,y,z+.06)],.025,steel)
# rubble
ch=[chunk_me(i) for i in range(9)]; [m.materials.append(plast) for m in ch]
scatter(ch,plast,900,lambda r:(r.uniform(-7,7),r.uniform(3,54),G0),.04,.6); scatter(ch,plast,160,lambda r:(r.gauss(-3.6,1.),18+r.gauss(0,1.8),G0+abs(r.gauss(0,.3))),.2,1.3); scatter(ch,plast,120,lambda r:(r.gauss(3.6,1.),29+r.gauss(0,1.8),G0+abs(r.gauss(0,.3))),.2,1.3)
scatter(pp,paper,130,lambda r:(r.uniform(-6,6),r.uniform(3,40),G0+.02),1.,1.4,.05)
# neon: a crooked arrow and a heart that still have current
nm=m_emit('neon',34,cam=10)
hp=[(16*math.sin(t)**3/16,(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/16) for t in [i/40*math.tau for i in range(41)]]
for sc in(1.,.78): tube([(GI-.35,13.4+a*.95*sc,2.45+b*.95*sc) for a,b in hp],.030,nm,True,lg='neon')
box((GI-.2,13.4,2.45),(.08,2.5,2.3),dark,bev=.03)
# far end
box((0,Y1,3),(24,.3,14),conc,bev=0,rot=(0,0,0)) if 0 else None
for s in(-1,1): box((s*8.2,Y1,3),(10.6,.4,14),conc,bev=0)
box((0,Y1,9.6),(6,.4,5),conc,bev=0); box((0,Y1+1.6,2),(7,.05,11),m_emit('endl',7),lg='end',bev=0)
for k in range(5): box((-3+k*1.5,Y1,2),(.12,.2,11),steel,bev=0)
for k in range(6): box((0,Y1,-2.6+k*1.9),(6.2,.2,.12),steel,bev=0)
# company
skin=m_flesh('flesh',(.12,.10,.085),mask=None); gown=m_flesh('gown',(.16,.15,.13),.9,None); hair=m_flesh('hair',(.012,.010,.009),.45,None)
# (rendered apart from the room, below, so that it can be anywhere)
# moon through the roof
lt=bpy.data.lights.new('moon','SUN'); lt.energy=7.; lt.angle=.008; lo=bpy.data.objects.new('moon',lt); bpy.context.scene.collection.objects.link(lo); lo.rotation_euler=(math.radians(-24),math.radians(20),0); lo.lightgroup='moon'
# leaning in from one end of the desk: the sets run away down one side of the frame and the atrium falls off the other
CAM,YAW,P,ROLL={'a':((-1.45,.10,1.95),-34,-12,-9),'b':((1.35,.35,1.12),36,7,8),'c':((-1.55,.75,1.62),-44,-5,-7),'z':((0,0,1.42),0,0,0),'d':((-.42,-.38,2.0),-13,-11,-12),'e':((-.45,-.10,1.12),-21,9,-11)}[A.get('cam','z')]; TAG='booth'+('_'+A['cam'] if 'cam' in A else '')
gr=['end','neon'] if FIG else GR
s=setup(CAM,P,gr,W,H,SPP,yaw=YAW,roll=ROLL,haze=.007,box_c=(0,30,3),box_s=(34,64,20),aniso=.45,lon=90,lat=60)   # wide, because the page looks at this room through a fisheye
if FIG:
    # the visitor, place by place: black against the far window, or red when the lamps come on
    for o in s.objects:
        if o.lightgroup in AT: o.lightgroup='neon'
        elif o.lightgroup and o.lightgroup not in gr: o.hide_render=True
    BOX=(.5-31/180,46/120,.5+31/180,80/120); r=s.render; r.use_border=r.use_crop_to_border=True; r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=BOX
    # the bridge, the left walkway, the right walkway, on the way down the escalator, and at the glass
    FR=[((-.55,24.,L1),.1,'a',1.12),((-4.95,15.4,L1),.35,'b',1.12),((4.68,11.6,L1),-.4,'a',1.12),((-1.9,19.2,-.95),.05,'e',1.12),((.22,2.85,-.04),0,'f',1.)]
    skin=m_flesh('flesh2',(.42,.37,.32)); gown=m_flesh('gown2',(.46,.43,.37),.9)
    lt=bpy.data.lights.new('near','AREA'); lt.energy=5; lt.size=.5; nl=bpy.data.objects.new('near',lt); s.collection.objects.link(nl); nl.location=(.5,.9,1.0); nl.rotation_euler=(Vector((.2,2.9,1.5))-Vector((.5,.9,1.0))).to_track_quat('-Z','Y').to_euler(); nl.lightgroup='neon'
    for i,(p,a,q,k) in enumerate(FR):
        if FIG!='all' and str(i) not in FIG.split(','): continue
        q0=Vector(p)+Vector((.5,-1.5,3.3)) if i<4 else Vector((.5,.9,1.0)); nl.location=q0; nl.rotation_euler=((Vector(p)+Vector((0,0,1.6)))-q0).to_track_quat('-Z','Y').to_euler(); lt.energy=5 if i==4 else 90; nl.hide_render=i==0
        f=figure(skin,gown,hair,q,seed=240+i); f.location=p; f.rotation_euler=(0,0,a); f.scale=(k,)*3
        render('bfig%02d'%i,gr,depth=False)
        for o in list(f.children): bpy.data.objects.remove(o)
        bpy.data.objects.remove(f)
    json.dump({'box':BOX,'n':len(FR)},open(os.path.join(OUT,'bfig.json'),'w'))
else:
    json.dump({'cam':CAM,'basis':list(s['basis']),'screens':SC},open(os.path.join(OUT,TAG+'.json'),'w'))
    render(TAG,GR)
