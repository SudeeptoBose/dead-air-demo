# The end of every song: it runs at you. Fourteen frames of the figure alone, lit from above, from below and from behind,
# one light per colour channel, so that the page can light it like whichever room you are in.
# blender -b -P lunge.py -- w=896 spp=128 [only=0,7,13]
import sys,os; D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
from lib import *
import numpy as np
A=args(); W=int(A.get('w',896)); SPP=int(A.get('spp',128)); N=14; GR=['top','low','rim']; ONLY=[int(i) for i in A['only'].split(',')] if 'only' in A else range(N)
reset()
s=setup((0,0,1.6),0,GR,W,W,SPP); s.render.film_transparent=True
c=s.camera.data; c.type='PERSP'; c.sensor_fit='HORIZONTAL'; c.angle=math.radians(100); c.clip_start=.01
skin=m_flesh('flesh',(.46,.42,.37),.62); gown=m_flesh('gown',(.36,.34,.29),.9); hair=m_flesh('hair',(.020,.017,.015),.42)
# where it ends: face against yours, a hand on either side of your head
END=dict(hip=(.05,.72,1.22),belly=(.04,.52,1.38),chest=(.02,.24,1.52),neck=(.0,.04,1.57),jaw=(.0,-.10,1.485),head=(-.012,-.14,1.60),top=(-.030,-.12,1.70),
  sL=(.22,.18,1.60),eL=(.50,.10,1.74),wL=(.33,-.09,1.70),hL=(.29,-.18,1.68),sR=(-.20,.18,1.60),eR=(-.50,.12,1.50),wR=(-.34,-.09,1.53),hR=(-.30,-.18,1.52))
def area(n,g,e,sz):
    l=bpy.data.lights.new(n,'AREA'); l.energy=e; l.size=sz; o=bpy.data.objects.new(n,l); s.collection.objects.link(o); o.lightgroup=g; return o
def aim(o,p,q): o.location=p; o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
L=[area('top','top',9,.35),area('low','low',5,.25),area('r1','rim',16,.3),area('r2','rim',16,.3)]
a,b=dict(STAND),dict(STAND)
for k,v in POSE['e'].items(): a[k]=(*v,STAND[k][3])
for k,v in {**POSE['e'],**END}.items(): b[k]=(*v,STAND[k][3])
ss=lambda x:x*x*(3-2*x)
for i in ONLY:
    t=i/(N-1); u=t**1.35; y=3.3+(.385-3.3)*u; m=ss(min(1,max(0,(t-.15)/.8))); sway=.10*math.sin(t*9)*(1-t)
    POSE['g']={k:tuple(a[k][j]+(b[k][j]-a[k][j])*m for j in range(3)) for k in STAND}
    # it runs: the legs swing under it
    for sd,ph in(('L',0),('R',math.pi)):
        for k,am in(('k',.28),('a',.42),('t',.42)): q=POSE['g'][k+sd]; POSE['g'][k+sd]=(q[0],q[1]+am*math.sin(t*13+ph),q[2]+.12*max(0,math.cos(t*13+ph)))
    f=figure(skin,gown,hair,'g',seed=4,gape=1+m); f.location=(sway,y,.03*math.sin(t*26)*(1-t))
    h=Vector(POSE['g']['head'])+f.location
    aim(L[0],h+Vector((.25,-.45,.85)),h); aim(L[1],h+Vector((-.15,-.40,-.75)),h); aim(L[2],h+Vector((.75,.55,.45)),h); aim(L[3],h+Vector((-.75,.60,.35)),h)
    render('lunge%02d'%i,GR,depth=False,alpha=True)
    for o in list(f.children): bpy.data.objects.remove(o)
    bpy.data.objects.remove(f)
def px(p):
    im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'; n=np.empty(im.size[0]*im.size[1]*4,np.float32); im.pixels.foreach_get(n); bpy.data.images.remove(im); return n.reshape(W,W,4)
O=os.path.join(OUT,'web'); os.makedirs(O,exist_ok=True)
for i in ONLY:
    d=os.path.join(OUT,'lunge%02d'%i); q=np.zeros((W,W,4),np.float32)
    for j,g in enumerate(GR): q[...,j]=np.clip(px(os.path.join(d,g+'.exr'))[...,:3].mean(-1),0,1)**(1/2.2)
    q[...,3]=np.clip(px(os.path.join(d,'alpha.exr'))[...,0],0,1); print('LUNGE',i,[round(float(np.percentile(q[...,j][q[...,3]>.5],99)),2) for j in range(3)] if (q[...,3]>.5).any() else 'EMPTY')
    im=bpy.data.images.new('l',W,W,alpha=True); im.alpha_mode='CHANNEL_PACKED'; im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(q.ravel()); im.filepath_raw=os.path.join(O,'lunge_%02d.png'%i); im.file_format='PNG'; im.save()
print('ALLDONE')
