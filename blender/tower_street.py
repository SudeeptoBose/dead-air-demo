import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
A=args(); W=int(A.get('w',768)); H=int(W*.7); SPP=int(A.get('spp',48))
reset(); R.seed(5)
FH=3.3; N=36; BW=3.25; NB=8; X0=-NB*BW/2; Y=13.; D=6.; HT=N*FH
F=[f'f{i}' for i in range(12)]; GR=F+['bill','street','sky','moon']
band=lambda f:F[f%12]  # neighbouring floors never share a lamp, so each can follow its own part of the beat
conc=m_concrete('conc',(.20,.19,.175),(.40,.38,.345),.8,.03,form=True); inn=m_concrete('inn',(.24,.23,.20),(.46,.44,.38),.5,.02); dconc=m_concrete('dconc',(.085,.08,.075),(.24,.225,.20),1.,.05)
span=m_metal('span',(.20,.25,.25),.55,.5,scale=.35); steel=m_metal('steel',(.17,.17,.165),.55,.45,.6,scale=.6); frame=m_metal('frame',(.30,.31,.30),.45,.4,.5,scale=.6); rusty=m_metal('rusty',(.12,.10,.09),1.2,.7,scale=.7); dark=m_plain('dark',(.015,.015,.015),.7)
glass=m_glass('glass',dirt=.55); wood=m_plain('wood',(.23,.15,.085),.85,dirt=.7,bs=14,bd=.004); cloth=m_plain('cloth',(.34,.30,.24),.95,dirt=.8); office=m_wall('office',(.44,.42,.34),(.36,.36,.30),peel=.0,brick=False,disp=False)
hx,hf=5.6,15.5
def hole(b,f): 
    cx=X0+(b+.5)*BW; return ((cx-hx)/5.0)**2+((f-hf)/3.0)**2<1+.35*mn.noise(Vector((b*.9,f*.7,0)))
hole2=lambda b,f:((X0+(b+.5)*BW+9.2)/3.0)**2+((f-25)/3.2)**2<1
gone=lambda b,f:hole(b,f) or hole2(b,f)
shards=[shard_me(.55,.012,2,.75) for _ in range(6)]; [m.materials.append(glass) for m in shards]
ch=[chunk_me(i) for i in range(8)]; [m.materials.append(inn) for m in ch]
# frame
for b in range(NB+1):
    x=X0+b*BW; z=0
    while z<HT:
        f=int(z/FH); g1=gone(max(0,b-1),f) and gone(min(NB-1,b),f)
        if not g1: box((x,Y-.05,z+FH/2),(.52,.75,FH),conc,bev=.02)
        else:
            for k in range(4): tube([(x+R.gauss(0,.12),Y+R.gauss(0,.1),z),(x+R.gauss(0,.3),Y-R.uniform(.0,.6),z+FH*.5),(x+R.gauss(0,.25),Y-R.uniform(-.1,.4),z+FH)],.016,rusty,True)
        z+=FH
for f in range(N+1):
    z=f*FH
    for b in range(NB):
        cx=X0+(b+.5)*BW; g=gone(b,min(f,N-1)); back=R.uniform(1.2,3.2) if g else 0
        box((cx,Y+back+(D-back)/2-.12,z),(BW+.01,D-back+.25,.30),inn if not g else inn,rot=((-R.uniform(.02,.16) if g else 0),0,0),bev=.02)
        if g:
            for k in range(9): x=cx+R.uniform(-1.5,1.5); tube([(x,Y+back+.1,z),(x+R.gauss(0,.15),Y+back-.5,z-R.uniform(0,.3)),(x+R.gauss(0,.4),Y+back-R.uniform(.9,1.7),z-R.uniform(.2,1.3))],.013,rusty,True)
            for k in range(5): o=obj('s',R.choice(ch),None,(cx+R.uniform(-1.5,1.5),Y+back+R.uniform(-.25,.2),z+R.uniform(-.2,.3)),(R.random()*6,R.random()*6,R.random()*6)); o.scale=(R.uniform(.25,.8),)*3
            if R.random()<.5:
                p=(cx+R.uniform(-1,1),Y+back-.6,z-R.uniform(.6,1.8)); o=obj('hang',R.choice(ch),None,p,(1,2,R.random()*6)); o.scale=(R.uniform(.6,1.3),)*3; cable((p[0],p[1],p[2]),(p[0]+.2,Y+back+.2,z),-.1,.014,rusty,6)
        else: box((cx,Y-.36,z+.0),(BW+.02,.30,.42),conc,bev=.03)
box((0,Y+D,HT/2),(NB*BW,.2,HT),office,bev=0)
em={g:m_emit('e'+g,26,cam=9) for g in F}
skin=m_flesh('flesh',(.07,.06,.05),mask=None); gown=m_flesh('gown',(.10,.095,.08),.9,None); hair=m_flesh('hair',(.012,.010,.009),.45,None)
fig_cells={(2,3),(5,5),(1,8),(6,9),(3,12),(4,20),(2,7)}
for f in range(N):
    z=f*FH
    for b in range(NB):
        cx=X0+(b+.5)*BW; g=gone(b,f)
        if R.random()<.7: box((cx+BW/2,Y+D/2+.1,z+FH/2),(.12,D-.5,FH),office,bev=0)
        lit=R.random()<.74 or (b,f) in fig_cells
        if lit:
            t=R.gauss(0,.05); n=R.choice((1,1,2)); a=R.choice((0,0,0,.35,-.5)) 
            for k in range(n):
                p=(cx+R.uniform(-.7,.7),Y+1.3+k*1.7,z+FH-.42-abs(a)*.5); ry=a if k==0 else 0
                q=new_objs(lambda:[box((0,0,.05),(1.4,.3,.07),frame,bev=0),cyl((-.62,0,-.02),(.62,0,-.02),.035,em[band(f)],10,lg=band(f))])[0]; merge(q,'l',p,(0,ry,t))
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
for k in range(120): 
    f=R.randint(4,N-1); dangle((R.uniform(X0,-X0),Y-.5,f*FH),R.uniform(1.5,9),R.choice((.012,.018,.03)),R.choice((dark,rusty)),.5)
# fire escape
ex=-7.4
for f in range(2,17):
    z=f*FH; sag=.10 if f in(9,10) else 0
    def plat():
        for i in range(19): box((-1.7+i*.19,0,0),(.03,1.15,.05),steel,bev=0)
        for y in(-.58,.58): box((0,y,0),(3.6,.05,.10),steel,bev=0)
        for zz in(.5,1.02): tube([(-1.8,.55,zz),(-1.8,-.58,zz),(1.8,-.58,zz),(1.8,.55,zz)],.022,steel)
        for x in(-1.8,-.9,0,.9,1.8): tube([(x,-.58,0),(x,-.58,1.02)],.018,steel)
        for x in(-1.6,1.6): tube([(x,.6,-1.0),(x,-.5,-.05)],.03,steel)
    q,_=new_objs(plat); merge(q,'pl',(ex,Y-1.1,z),(R.gauss(0,.01),sag*2,0))
    d=1 if f%2 else -1
    if f not in(9,):
        def st():
            for y in(-.24,.24): tube([(-1.35*d,y,0),(1.35*d,y,FH)],.035,steel)
            for i in range(1,14): box((-1.35*d+2.7*d*i/14,0,FH*i/14),(.2,.48,.025),steel,bev=0)
            tube([(-1.35*d,-.26,.9),(1.35*d,-.26,FH+.9)],.018,steel)
        q,_=new_objs(st); merge(q,'st',(ex,Y-1.38,z),(0,0,0))
# billboard, torn off its upper-left mounts
BWd,BH=9.4,5.3; BC=Vector((4.3,10.2,18.2)); BR=(math.radians(40),math.radians(11),math.radians(7))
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
        x=-3.4+i*2.3; tube([(x,-.1,-BH/2-.2),(x+R.gauss(0,.1),-1.0,-BH/2-.55),(x+R.gauss(0,.2),-1.3,-BH/2-.3)],.03,steel,True); box((x,-1.3,-BH/2-.22),(.5,.22,.14),steel)
q,_=new_objs(bill); e=merge(q,'bill',BC,BR); M=e.matrix_basis if False else Matrix.Translation(BC)@Euler(BR).to_matrix().to_4x4()
for p,t in(((BWd/2,1.2,BH/2),(9.6,Y-.3,21.5)),((BWd/2,1.2,-BH/2),(9.3,Y-.3,15)),((2,1.2,BH/2),(5,Y-.3,22.5)),((-BWd/2,1.2,BH/2),(-1.6,Y-.3,23.6)),((-2,1.2,BH/2),(0,Y-.3,24.5))):
    p=M@Vector(p); (cable(p,t,.25,.035,dark,8) if p.x<3 else tube([p,t],.09,rusty))
for k in range(16): p=M@Vector((R.uniform(-BWd/2,BWd/2),.6,-BH/2-.2)); dangle(p,R.uniform(.8,4.5),R.choice((.015,.03)),dark,.4)
# neighbours
def side(x,y0,y1,h,s):
    box((x+s*3,(y0+y1)/2,h/2),(6,y1-y0,h),dconc,bev=.05)
    for f in range(1,int(h/3.4)):
        for k in range(int((y1-y0)/2.7)):
            y=y0+1.6+k*2.7; u=R.random(); h=1.75 if u<.8 else 2.3
            box((x-s*.03,y,f*3.4+.4),(.07,1.35,h),dark,bev=.0)
            for dy in(-.66,0,.66): box((x-s*.07,y+dy,f*3.4+.4),(.06,.06,h),frame,bev=0)
            for q in(-.32,.32):
                if R.random()<.45: box((x-s*.075,y+q,f*3.4+.4),(.012,.58,h-.1),glass,rot=(0,R.gauss(0,.012),R.gauss(0,.02)),bev=0)
            if R.random()<.9: box((x-s*.10,y,f*3.4+.4-h/2-.06),(.28,1.6,.12),dconc)
            if R.random()<.08: box((x-s*.12,y,f*3.4+.4),(.04,1.5,h*R.uniform(.4,.9)),wood,rot=(R.gauss(0,.08),0,0),bev=0)
            if R.random()<.12: box((x-s*.45,y,f*3.4-.25),(.7,.85,.55),frame,bev=.03)
    for k in range(5): y=R.uniform(y0+1,y1-.5); tube([(x-s*.18,y,0),(x-s*.18,y,h)],.07,rusty)
    box((x+s*2.7,(y0+y1)/2,h+.2),(6.4,y1-y0+.5,.5),dconc)
def ledge(x,y0,y1,h,s):
    for f in range(4,int(h/3.4),4): box((x-s*.12,(y0+y1)/2,f*3.4-1.3),(.5,y1-y0,.28),dconc,bev=.03)
ledge(-15.5,-16,12,58,-1); ledge(16.5,-14,12.4,41,1)
side(-15.5,-16,12,58,-1); side(16.5,-14,12.4,41,1)
box((-24,30,40),(14,20,80),dconc,bev=.1); box((27,34,46),(16,20,92),dconc,bev=.1)
for a,b,s in(((-15.4,3,17),(16.4,7,21),3.4),((-15.4,8,26),(5,Y-.4,30),2.2),((-15.4,6,33),(16.4,2,36),4.5),((-15.4,1,24),(16.4,9,15),2.5),((-6,Y-.5,40),(16.4,8,34),3),((-15.4,9.5,44),(16.3,3,39),3.6)): cable(a,b,s,.03,dark,24)
for k in range(5): cable((-15.4,R.uniform(4,10),12+k*.3),(16.4,R.uniform(4,10),13.5+k*.35),R.uniform(1.2,2.6),.018,dark,20)
# bent street lamp
tube([(-6.2,7,0),(-6.1,7,4.5),(-5.7,6.8,7.2),(-4.6,6.2,8.6),(-3.6,5.6,8.7)],.085,steel,True); q=new_objs(lambda:[box((0,0,0),(.95,.36,.16),steel,bev=.05),box((0,0,-.085),(.7,.26,.02),m_emit('slamp',30,cam=9),lg='street',bev=0)])[0]; merge(q,'sl',(-3.3,5.45,8.62),(.12,.28,-.5))
box((-3,8.5,.2),(5,2.5,.1),m_emit('fire',14,cam=.6),lg='street',bev=0)
box((0,0,-.35),(60,60,.5),dconc,bev=0); [setattr(o,'scale',(R.uniform(.5,1.6),)*3) for o in [obj('s',R.choice(ch),None,(R.uniform(-13,13),R.uniform(4,12.5),R.uniform(-.1,.1)),(R.random()*6,R.random()*6,R.random()*6)) for k in range(150)]]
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
m=g.n('VectorMath',{'operation':'DOT_PRODUCT'},{0:v,1:Vector((-.18,-.02,.98)).normalized()},'Value'); gl=g.math('POWER',g.math('MAXIMUM',m,0.),26.)
bg=g.n('Background',ins={0:g.grey(cl*.20+.018+gl*cl*1.1+gl*.18),1:1.}); o=g.t.nodes.new('ShaderNodeOutputWorld'); g.t.links.new(bg.o,o.inputs[0]); wd.lightgroup='sky'
# down in the gutter by the right-hand wall, head tipped over: the tower falls across the frame
CAM,YAW,P,ROLL={'a':((8.5,1.5,1.5),14,58,24),'b':((10.,-2.,1.4),22,50,20),'c':((-8.,1.,1.5),-18,56,-24),'d':((9.8,-1.,1.4),24,45,40),'e':((-9.5,-1.5,1.5),-24,46,-38),'f':((9.8,-1.,1.4),20,48,-34),'g':((-9.6,-.8,1.5),-23,52,-33)}[A.get('cam','g')]
s=setup(CAM,P,GR,W,H,SPP,yaw=YAW,roll=ROLL,haze=.0042,world=True,box_c=(0,4,68),box_s=(62,60,150),aniso=.3); TAG='tower'+('_'+A['cam'] if 'cam' in A else '')
json.dump({'cam':CAM,'basis':list(s['basis']),'screens':[[*BC,*BR,BWd,BH]],'facade':{'y':Y,'x0':X0,'bw':BW,'fh':FH,'n':N,'nb':NB}},open(os.path.join(OUT,TAG+'.json'),'w'))
render(TAG,GR)
