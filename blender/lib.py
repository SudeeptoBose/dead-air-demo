# Shared helpers: procedural materials, meshes, light groups, panorama render.
import bpy, bmesh, math, random, os, sys, json, time
from mathutils import Vector, Matrix, Euler, noise as mn
R=random.Random(7)
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out'); os.makedirs(OUT,exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='CYCLES'
    p=bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type='OPTIX'; p.refresh_devices()
        for d in p.devices: d.use=(d.type=='OPTIX')
        s.cycles.device='GPU'
    except Exception as e: print('CPU',e)
    return s

# ---------- node graph with operators ----------
class S:
    def __init__(s,g,o): s.g=g; s.o=o
    def _m(a,op,b=None,c=None): return a.g.math(op,a,b,c)
    def __add__(a,b): return a._m('ADD',b)
    __radd__=__add__
    def __sub__(a,b): return a._m('SUBTRACT',b)
    def __rsub__(a,b): return a.g.math('SUBTRACT',b,a)
    def __mul__(a,b): return a._m('MULTIPLY',b)
    __rmul__=__mul__
    def __truediv__(a,b): return a._m('DIVIDE',b)
    def __pow__(a,b): return a._m('POWER',b)
    def fract(a): return a._m('FRACT')
    def floor(a): return a._m('FLOOR')
    def abs(a): return a._m('ABSOLUTE')
    def sat(a): return a.g.ss(a,0,1,'LINEAR')
class G:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name)
        try: s.m.use_nodes=True
        except Exception: pass
        s.t=s.m.node_tree; s.t.nodes.clear(); s.cache={}
    def link(s,v,i):
        if v is None: return
        if isinstance(v,S): s.t.links.new(v.o,i)
        elif isinstance(v,(tuple,list)) and i.type=='RGBA': i.default_value=(*v[:3],1)
        else: i.default_value=v
    def n(s,t,props=None,ins=None,out=0):
        k=s.t.nodes.new('ShaderNode'+t)
        for a,b in (props or {}).items(): setattr(k,a,b)
        for a,b in (ins or {}).items(): s.link(b,k.inputs[a])
        return S(s,k.outputs[out])
    def math(s,op,a,b=None,c=None):
        return s.n('Math',{'operation':op},{i:v for i,v in enumerate((a,b,c)) if v is not None})
    def pos(s):
        if 'p' not in s.cache: s.cache['p']=s.n('NewGeometry',out='Position')
        return s.cache['p']
    def obj(s): return s.n('TexCoord',out='Object')
    def nrm(s): return s.n('NewGeometry',out='Normal')
    def rnd(s): return s.n('ObjectInfo',out='Random')
    def xyz(s,v):
        k=s.t.nodes.new('ShaderNodeSeparateXYZ'); s.link(v,k.inputs[0]); return [S(s,o) for o in k.outputs]
    def vec(s,x,y,z): return s.n('CombineXYZ',ins={0:x,1:y,2:z})
    def scale(s,v,xyz): return s.n('VectorMath',{'operation':'MULTIPLY'},{0:v,1:xyz})
    def noise(s,v,sc=1,det=6,ro=.55,dist=0): 
        return s.n('TexNoise',ins={'Vector':v,'Scale':sc,'Detail':det,'Roughness':ro,'Distortion':dist})
    def vor(s,v,sc=1,feat='F1',out=0,rand=1): return s.n('TexVoronoi',{'feature':feat},{'Vector':v,'Scale':sc,'Randomness':rand},out)
    def white(s,v): return s.n('TexWhiteNoise',{'noise_dimensions':'3D'},{'Vector':v})
    def ss(s,x,a,b,interp='SMOOTHSTEP',lo=0.,hi=1.):
        return s.n('MapRange',{'interpolation_type':interp,'clamp':True} if interp=='LINEAR' else {'interpolation_type':interp},{0:x,1:a,2:b,3:lo,4:hi})
    def mix(s,f,a,b): 
        k=s.t.nodes.new('ShaderNodeMix'); k.data_type='RGBA'; s.link(f,k.inputs[0]); s.link(a,k.inputs[6]); s.link(b,k.inputs[7]); return S(s,k.outputs[2])
    def mul(s,f,a,b):
        k=s.t.nodes.new('ShaderNodeMix'); k.data_type='RGBA'; k.blend_type='MULTIPLY'; s.link(f,k.inputs[0]); s.link(a,k.inputs[6]); s.link(b,k.inputs[7]); return S(s,k.outputs[2])
    def lerp(s,f,a,b): return s.n('Mix',{'data_type':'FLOAT'},{0:f,2:a,3:b})
    def grey(s,v): return s.n('CombineColor',ins={0:v,1:v,2:v})
    def ao(s,d=.3): return s.n('AmbientOcclusion',{'samples':4},{'Distance':d},'AO')
    def out(s,col,rough=.6,metal=0.,h=None,hd=.01,disp=None,emit=None,es=0.,trans=0.,alpha=None,ior=1.45,mask=None,sub=None,coat=None):
        b=s.t.nodes.new('ShaderNodeBsdfPrincipled'); L=s.link
        L(col,b.inputs['Base Color']); L(rough,b.inputs['Roughness']); L(metal,b.inputs['Metallic']); L(ior,b.inputs['IOR'])
        if trans: L(trans,b.inputs['Transmission Weight'])
        if alpha is not None: L(alpha,b.inputs['Alpha'])
        if coat is not None: L(coat,b.inputs['Coat Weight']); L(.06,b.inputs['Coat Roughness'])
        if emit is not None: L(emit,b.inputs['Emission Color']); L(es,b.inputs['Emission Strength'])
        if h is not None: L(s.n('Bump',ins={'Strength':1.,'Distance':hd,'Height':h}),b.inputs['Normal'])
        o=s.t.nodes.new('ShaderNodeOutputMaterial'); s.t.links.new(b.outputs[0],o.inputs[0])
        if disp is not None:
            L(s.n('Displacement',ins={'Height':disp,'Midlevel':0.,'Scale':1.}),o.inputs['Displacement'])
            s.m.displacement_method='BOTH'
        if mask is not None:
            a=s.t.nodes.new('ShaderNodeOutputAOV'); a.aov_name='mask'; L(mask,a.inputs['Value'])
        return s.m

# ---------- materials ----------
def m_wall(name,top,bot,split=1.2,line=(.03,.05,.05),peel=.0,brick=True,disp=True):
    """Two-tone hospital paint that peels to plaster, then to brick; damp streaks; dirt from AO."""
    g=G(name); P=g.pos(); x,y,z=g.xyz(P)
    big=g.noise(P,.55,5,.6); mid=g.noise(P,2.3,9,.68); fin=g.noise(P,34,6,.6)
    d=big*.55+mid*.45+fin*.035+g.ss(z,0,.9,lo=.035,hi=0.)
    a=.535-peel; b=a+.075
    pl=g.ss(d,a,a+.008); br=g.ss(d,b,b+.012) if brick else 0.
    rim=g.ss((d-a).abs(),0,.03,lo=1.,hi=0.)
    paint=g.mix(g.ss(z,split-.004,split+.004),bot,top)
    paint=g.mix(g.ss((z-split).abs(),.022,.026,lo=.85,hi=0.),paint,line)
    paint=g.mul(1.,paint,g.grey(g.ss(g.noise(P,1.3,8,.7),.25,.75,lo=.5,hi=1.1)))
    paint=g.mix(g.ss(g.noise(P,5,8,.7),.55,.72,hi=.45),paint,(.19,.13,.06))
    plas=g.mix(g.ss(g.noise(P,9,8,.65),.3,.7),(.30,.27,.23),(.52,.48,.42))
    u=g.n('TexBrick',ins={'Vector':g.vec(x+y,z,0.),'Color1':(.24,.085,.05),'Color2':(.15,.05,.035),'Mortar':(.27,.24,.21),'Scale':1.,'Mortar Size':.008,'Mortar Smooth':.4,'Brick Width':.23,'Row Height':.075})
    k=u.o.node; bf=S(g,k.outputs[1])
    col=g.mix(pl,paint,plas)
    if brick: col=g.mix(br,col,g.mul(1.,u,g.grey(g.ss(fin,.2,.8,lo=.5,hi=1.2))))
    st=g.noise(g.vec(x*5,y*5,z*.28),1,7,.65); st=g.ss(st,.5,.74)*g.ss(big,.4,.6)
    col=g.mix(st*.72,col,(.045,.032,.018))
    mold=g.ss(g.noise(P,7,10,.8),.56,.66)*g.ss(g.noise(P,.9,3),.5,.62)
    col=g.mix(mold*.8,col,(.018,.022,.014))
    col=g.mix(g.ss(z,0,.35,lo=.75,hi=0.)*g.ss(mid,.3,.6),col,(.03,.024,.017))
    ao=g.ao(.35); col=g.mul(1.,col,g.grey(g.ss(ao,.25,.95,lo=.22,hi=1.)))
    ro=g.lerp(pl,g.ss(fin,.3,.7,lo=.32,hi=.55),.93)
    h=rim*.55+(1-pl)*.6-br*1.3*(1.-bf*-.4 if False else 1.)+fin*.10+g.noise(P,130,3)*.05+(bf*-.5*br if brick else 0.)
    dp=None
    if disp: dp=(1-pl)*.004+rim*.007-(br*.016 if brick else 0.)-(bf*br*.007 if brick else 0.)+(mid-.5)*.018+(fin-.5)*.003
    return g.out(col,ro,h=h,hd=.006,disp=dp)

def m_floor(name,ca=(.42,.43,.38),cb=(.10,.17,.15),tile=.33,wet=.0,smear=None):
    """Cracked lino tiles, missing pieces, grime, and standing water that mirrors the lights."""
    g=G(name); P=g.pos(); x,y,z=g.xyz(P)
    wob=(g.noise(P,1.1,3)-.5)*.02
    u=(x+wob)/tile; v=(y+wob)/tile; fu=u.fract(); fv=v.fract(); iu=u.floor(); iv=v.floor()
    e=g.math('MINIMUM',g.math('MINIMUM',fu,1-fu),g.math('MINIMUM',fv,1-fv))
    gr=g.ss(e,.006,.02,lo=1.,hi=0.); r=g.white(g.vec(iu,iv,1.)); r2=g.white(g.vec(iu,iv,7.))
    big=g.noise(P,.6,5,.6); mid=g.noise(P,3,9,.68); fin=g.noise(P,40,5)
    miss=g.ss(r2*.35+big*.8+mid*.25,.80,.815)
    ch=g.math('ABSOLUTE',g.math('MODULO',iu+iv,2.))
    c=g.mix(g.ss(ch,.4,.6),ca,cb); c=g.mul(1.,c,g.grey(r*.35+.72))
    cr=g.vor(g.scale(P,(1,1,0)),2.4,'DISTANCE_TO_EDGE'); cr=g.ss(cr+(mid-.5)*.05,.0,.012,lo=1.,hi=0.)*g.ss(big,.42,.55)
    c=g.mix(miss,c,g.mix(mid,(.15,.13,.11),(.34,.31,.27)))
    c=g.mix(g.math('MAXIMUM',gr,cr)*.9,c,(.018,.015,.012))
    c=g.mix(g.ss(g.noise(P,2.2,10,.75),.42,.68)*.82,c,(.052,.040,.027))
    w=g.ss(g.noise(g.scale(P,(1,.55,0)),.62,4,.5)+wet,.50,.535); w=w*(1-miss*.4)
    c=g.mix(w*.6,c,(.012,.012,.010)); c=g.mul(1.,c,g.grey(g.ss(g.ao(.3),.2,.95,lo=.25,hi=1.)))
    ro=g.lerp(w,g.ss(g.noise(P,6,8,.7),.3,.7,lo=.22,hi=.7),.025)
    if smear:
        cx=x-smear[0]-(g.noise(g.vec(0.,y,0.),.35,2)-.5)*1.6
        sm=g.ss(cx.abs(),.05,.24,lo=1.,hi=0.)*g.ss(g.noise(g.vec(x*26,y*1.1,0.),1,6,.6),.40,.56)*g.ss(y,smear[1],smear[1]+.5)*g.ss(y,smear[2]-3,smear[2],lo=1.,hi=0.)
        c=g.mix(sm*.93,c,(.030,.0035,.002)); ro=g.lerp(sm,ro,.24)
    dry=1-w
    h=(fin*.12+(1-gr)*.5+(1-miss)*.9-cr*.5+mid*.3)*dry
    dp=((1-miss)*.005+(mid-.5)*.012*dry)*dry
    return g.out(c,ro,h=h,hd=.004,disp=dp)

def m_concrete(name,c1=(.23,.22,.205),c2=(.42,.40,.37),damp=.6,bump=.01,disp=None,form=False):
    g=G(name); P=g.pos(); x,y,z=g.xyz(P)
    big=g.noise(P,.35,6,.6); mid=g.noise(P,2.7,10,.7); fin=g.noise(P,45,6,.6)
    c=g.mix(mid*.6+fin*.4,c1,c2)
    st=g.ss(g.noise(g.vec(x*2.6,y*2.6,z*.14),1,8,.7),.46,.70)
    c=g.mix(st*damp,c,(.030,.026,.021)); c=g.mix(g.ss(g.noise(P,1.2,8,.75),.55,.7)*.5,c,(.13,.075,.035))
    pit=g.vor(P,38); pit=g.ss(pit,.0,.22,lo=1.,hi=0.)*g.ss(mid,.45,.6)
    cr=g.ss(g.vor(g.scale(P,(1,1,1)),.8,'DISTANCE_TO_EDGE')+(mid-.5)*.12,.0,.008,lo=1.,hi=0.)
    c=g.mix(g.math('MAXIMUM',pit*.6,cr*.9),c,(.02,.018,.015))
    c=g.mul(1.,c,g.grey(g.ss(g.ao(.8),.2,.95,lo=.25,hi=1.)))
    h=mid*.7+fin*.25-pit*.5-cr*.8
    if form: h=h-g.ss((z/.6).fract(),.0,.02,lo=.5,hi=0.)
    dp=(mid-.5)*disp if disp else None
    return g.out(c,g.ss(st+fin*.3,.2,1.,lo=.92,hi=.45),h=h,hd=bump,disp=dp)

def m_metal(name,paint=(.30,.33,.31),rust=.5,rough=.42,metal=.0,scale=1.):
    """Painted steel: rust blooms through scratches and edges."""
    g=G(name); P=g.obj(); W=g.pos()
    n=g.noise(W,3.2*scale,10,.72); f=g.noise(W,60*scale,5); ed=g.n('NewGeometry',out='Pointiness')
    a=.72-rust*.36
    ru=g.ss(n+(f-.5)*.12+g.ss(ed,.5,.6)*.14,a,a+.05)
    sc=g.ss(g.noise(g.scale(W,(2,90,9)),1.*scale,3),.66,.7)*.7
    rc=g.mix(g.noise(W,14*scale,8,.7),(.055,.018,.008),(.30,.105,.03))
    c=g.mix(ru,g.mix(sc,paint,(.33,.33,.32)),rc)
    c=g.mix(g.ss(g.noise(W,5*scale,8,.7),.45,.75)*.55,c,(.035,.028,.02))
    c=g.mul(1.,c,g.grey(g.ss(g.ao(.12),.2,.95,lo=.35,hi=1.)))
    return g.out(c,g.lerp(ru,g.ss(f,.2,.8,lo=rough-.12,hi=rough+.15),.88),g.lerp(ru,metal,.1),h=ru*.5+f*.2*1.+n*.2,hd=.0025)

def m_plain(name,c,rough=.5,metal=0.,dirt=.5,bs=30,bd=.001,coat=None):
    g=G(name); W=g.pos(); n=g.noise(W,4,9,.7); f=g.noise(W,bs,5)
    k=g.mix(g.ss(n,.4,.72)*dirt,c,(.04,.031,.022)); k=g.mul(1.,k,g.grey(g.ss(g.ao(.1),.2,.95,lo=.35,hi=1.)))
    return g.out(k,g.ss(f*.5+n*.5,.3,.7,lo=max(.04,rough-.15),hi=min(1,rough+.18)),metal,h=f,hd=bd,coat=coat)

def m_glass(name,tint=(.75,.85,.82),dirt=.4):
    g=G(name); W=g.pos(); n=g.noise(W,3,9,.75)
    d=g.ss(n,.42,.75)*dirt+.04
    t=g.n('BsdfTransparent',ins={0:tint}); gl=g.n('BsdfGlossy',ins={0:(1,1,1),1:.04}); df=g.n('BsdfDiffuse',ins={0:(.16,.15,.12)})
    fr=g.n('Fresnel',ins={0:1.5})
    a=g.n('MixShader',ins={0:fr,1:t,2:gl}); b=g.n('MixShader',ins={0:d,1:a,2:df})
    o=g.t.nodes.new('ShaderNodeOutputMaterial'); g.t.links.new(b.o,o.inputs[0]); return g.m

def m_emit(name,st,col=(1,1,1),cam=None):
    """White on purpose: the page tints every lamp live. cam caps how bright the lamp itself looks."""
    g=G(name); e=g.n('Emission',ins={0:col,1:st})
    if cam is not None:
        lp=g.n('LightPath',out='Is Camera Ray'); e=g.n('Emission',ins={0:col,1:g.lerp(lp,st,cam)})
    o=g.t.nodes.new('ShaderNodeOutputMaterial'); g.t.links.new(e.o,o.inputs[0]); return g.m

def m_screen(name,st,mask=1.):
    g=G(name); return g.out((.012,.013,.013),.09,emit=(1,1,1),es=st,mask=mask)

# ---------- meshes ----------
def obj(name,me,mat=None,loc=(0,0,0),rot=(0,0,0),lg=None,smooth=False):
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=rot
    if mat and not me.materials: me.materials.append(mat)
    if lg: o.lightgroup=lg
    if smooth: me.shade_smooth()
    return o
def from_bm(bm,name='m'):
    me=bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free(); return me
def box_me(sx,sy,sz,bev=.006,seg=2):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=(sx,sy,sz),verts=bm.verts)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(sx,sy,sz)*.45),segments=seg,affect='EDGES',profile=.5)
    return from_bm(bm)
def box(c,s,mat,rot=(0,0,0),bev=.006,lg=None): return obj('b',box_me(*s,bev),mat,c,rot,lg)
def tube(pts,r,mat,smooth=False,cyc=False,res=4,lg=None):
    cu=bpy.data.curves.new('t','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=res; cu.use_fill_caps=True
    if smooth:
        sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
        for b,p in zip(sp.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type='AUTO'
        sp.resolution_u=8
    else:
        sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
        for b,p in zip(sp.points,pts): b.co=(*p,1)
    sp.use_cyclic_u=cyc
    if mat: cu.materials.append(mat)
    o=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(o)
    if lg: o.lightgroup=lg
    return o
def cyl(a,b,r,mat,seg=24,lg=None,r2=None):
    a=Vector(a); b=Vector(b); d=b-a; bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=d.length)
    me=from_bm(bm); o=obj('c',me,mat,(a+b)/2,d.to_track_quat('Z','Y').to_euler(),lg)
    for p in me.polygons: p.use_smooth=len(p.vertices)==4
    return o
def cable(a,b,sag,r,mat,n=14,jit=.0):
    a=Vector(a); b=Vector(b); pts=[]
    for i in range(n+1):
        t=i/n; p=a.lerp(b,t); p.z-=sag*4*t*(1-t); p+=Vector((R.gauss(0,jit),R.gauss(0,jit),0)); pts.append(p)
    return tube(pts,r,mat,True)
def dangle(a,l,r,mat,sw=.12):
    a=Vector(a); pts=[a]; d=Vector((R.gauss(0,sw),R.gauss(0,sw),0))
    for i in range(1,6): t=i/5; pts.append(a+d*t*t+Vector((R.gauss(0,sw*.12),R.gauss(0,sw*.12),-l*t)))
    return tube(pts,r,mat,True)
def grid(o,u,v,nu,nv,mat,keep=None,name='grid',smooth=True):
    """Finely divided sheet for real displacement. keep(s,t) can cut holes."""
    o=Vector(o); u=Vector(u); v=Vector(v); vs=[]; fs=[]
    for j in range(nv+1):
        for i in range(nu+1): vs.append(o+u*(i/nu)+v*(j/nv))
    for j in range(nv):
        for i in range(nu):
            if keep and not keep((i+.5)/nu,(j+.5)/nv): continue
            a=j*(nu+1)+i; fs.append((a,a+1,a+nu+2,a+nu+1))
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); me.update()
    if smooth: me.shade_smooth()
    return obj(name,me,mat)
def chunk_me(seed,flat=.6,sub=3,rough=.5):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=.5); q=Vector((seed*3.1,seed*1.7,0))
    for v in bm.verts:
        n=v.co.normalized(); f=1+rough*mn.noise(n*1.6+q)+rough*.35*mn.noise(n*5+q)
        # planar cuts make it read as broken masonry, not potatoes
        p=n*.5*f
        for k in range(5):
            r=random.Random(seed*50+k); c=Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized(); h=r.uniform(.2,.36); e=p.dot(c)-h
            if e>0: p-=c*e
        v.co=p; v.co.z*=flat
    return from_bm(bm)
def shard_me(rr,thick,n=6,rag=.35):
    """Flat broken plate: jagged polygon, extruded."""
    bm=bmesh.new(); vs=[]
    for i in range(n*3):
        a=i/(n*3)*math.tau; r=rr*(1-rag*R.random()); vs.append(bm.verts.new((math.cos(a)*r,math.sin(a)*r*.8,0)))
    f=bm.faces.new(vs); e=bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,vec=(0,0,thick),verts=[v for v in e['geom'] if isinstance(v,bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); return from_bm(bm)
def paper_me(seed,w=.21,h=.297):
    r=random.Random(seed); bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=10,y_segments=14,size=.5); k=r.uniform(.01,.05); q=Vector((seed*7.7,0,0))
    for v in bm.verts:
        c=v.co.copy(); v.co=Vector((c.x*w,c.y*h,.004+k*max(0,mn.noise(c*2.2+q)+.25)+k*2*max(0,abs(c.x+c.y*.5)-.35)))
    me=from_bm(bm); me.shade_smooth(); return me
def scatter(mes,mat,n,fn,smin,smax,tilt=.3,rnd=R):
    for i in range(n):
        p=fn(rnd)
        if p is None: continue
        s=smin*(smax/smin)**(rnd.random()**2.2); o=obj('s',rnd.choice(mes),None,p,(rnd.gauss(0,tilt),rnd.gauss(0,tilt),rnd.uniform(0,6.3)))
        if not o.data.materials: o.data.materials.append(mat)
        o.scale=(s,s*rnd.uniform(.7,1.2),s)
def merge(objs,name,loc=(0,0,0),rot=(0,0,0),scale=1):
    e=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(e)
    for o in objs: o.parent=e
    e.location=loc; e.rotation_euler=rot; e.scale=(scale,)*3; return e
def new_objs(fn,*a,**k):
    b=set(bpy.context.scene.objects); r=fn(*a,**k); return [o for o in bpy.context.scene.objects if o not in b and o.parent is None],r

def crt(w,mats,st_mat,lg,name='crt'):
    """Old glass tube set, facing -Y, screen centre at origin. mats: body, bezel, metal."""
    h=w*.76; bm=bmesh.new(); W=w*1.24; H=h*1.22; d=w*.95; x0=0
    # bezel ring
    def ring(sx,sz,y,n=6,r=.12):
        out=[]
        for cx,cz,a0 in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
            rr=min(sx,sz)*r
            for i in range(n+1):
                a=math.radians(a0+90*i/n); out.append(bm.verts.new((cx*(sx/2-rr)+math.cos(a)*rr,y,cz*(sz/2-rr)+math.sin(a)*rr)))
        return out
    rs=[ring(w*.985,h*.985,.012,r=.16),ring(w*1.02,h*1.02,-.018,r=.16),ring(w*1.07,h*1.08,-.030),ring(W*.985,H*.985,-.030,r=.06),ring(W,H,-.022,r=.06),ring(W,H,w*.22,r=.06),ring(W*.93,H*.92,w*.26,r=.06),ring(W*.62,H*.62,d*.85,r=.12),ring(W*.55,H*.55,d,r=.12)]
    for a,b in zip(rs,rs[1:]):
        for i in range(len(a)): j=(i+1)%len(a); bm.faces.new((a[i],a[j],b[j],b[i]))
    bm.faces.new(rs[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=from_bm(bm); me.materials.append(mats[0]); o=obj(name,me); 
    # glass
    n=24; g=grid((-w/2,0,-h/2),(w,0,0),(0,0,h),n,n,st_mat)
    for v in g.data.vertices:
        a=v.co.x/(w/2); c=v.co.z/(h/2); v.co.y=.012-.030*w*2*(1-a*a)*(1-c*c)**.8 if abs(c)<1 else .012
    g.lightgroup=lg
    out=[o,g]
    for i in range(3): out.append(cyl((W/2-.035-i*.0*w,-.032,-H/2+.05+i*.0),(W/2-.035,-.044,-H/2+.05),.010,mats[1])) if i==0 else None
    for i in range(9): out.append(box((-W*.36+i*.011,-.031,-H/2+.032),(.004,.004,.022),mats[1],bev=0))
    out.append(box((W*.30,-.031,-H/2+.03),(.05,.006,.012),mats[2],bev=.001))
    return out

def m_flesh(name,c,rough=.8,mask=1.):
    """Skin or cloth on the figure. It also marks its own pixels, so that the page can put it in front of every lamp."""
    g=G(name); W=g.obj(); n=g.noise(W,7,8,.7); return g.out(g.mix(g.ss(n,.35,.7),c,(.03,.022,.016)),rough,h=g.noise(W,40,5),hd=.004,mask=mask)
# about 2.3 m of it, head laid over on a neck that no longer holds it, hands hanging past the knees
STAND={'hip':(0,0,1.22,.100),'belly':(-.01,-.01,1.45,.080),'chest':(.01,-.06,1.74,.120),'neck':(.045,-.12,2.00,.036),'jaw':(.155,-.17,2.055,.052),'head':(.250,-.17,2.085,.084),'top':(.350,-.15,2.075,.060),
   'sL':(.20,-.05,1.83,.048),'eL':(.265,.0,1.33,.027),'wL':(.235,-.08,.86,.020),'hL':(.230,-.10,.75,.029),
   'sR':(-.175,-.04,1.88,.048),'eR':(-.255,.02,1.39,.027),'wR':(-.215,-.06,.93,.020),'hR':(-.205,-.08,.82,.029),
   'uL':(.080,0,1.12,.064),'kL':(.105,-.05,.61,.037),'aL':(.085,.03,.09,.028),'tL':(.105,-.13,.03,.028),
   'uR':(-.085,.0,1.12,.064),'kR':(-.095,-.01,.60,.037),'aR':(-.125,.06,.09,.028),'tR':(-.190,-.08,.03,.028)}
POSE={
 'a':{},
 # the head has gone over to the other side, and a hand has come up
 'b':dict(neck=(-.02,-.10,2.01),jaw=(-.12,-.15,2.05),head=(-.215,-.15,2.075),top=(-.315,-.13,2.06),eR=(-.33,.03,1.45),wR=(-.30,-.14,1.06),hR=(-.27,-.20,1.00),sR=(-.18,-.04,1.92)),
 # down on all fours, elbows and knees higher than its back
 'c':dict(hip=(.02,.40,1.00),belly=(.0,.18,1.08),chest=(.0,-.14,1.02),neck=(.03,-.36,.98),jaw=(.12,-.46,.99),head=(.19,-.49,1.06),top=(.27,-.48,1.13),sL=(.20,-.17,1.06),eL=(.66,-.20,1.34),wL=(.78,-.42,.58),hL=(.80,-.48,.30),sR=(-.20,-.15,1.05),eR=(-.60,-.24,1.24),wR=(-.82,-.52,.50),hR=(-.86,-.58,.24),
   uL=(.11,.40,.96),kL=(.56,.26,1.12),aL=(.58,.52,.12),tL=(.62,.38,.03),uR=(-.09,.40,.96),kR=(-.50,.20,1.06),aR=(-.60,.46,.12),tR=(-.66,.32,.03)),
 # wall to wall
 'd':dict(chest=(.0,-.05,1.72),neck=(.0,-.14,1.93),jaw=(.03,-.25,1.88),head=(.045,-.27,1.79),top=(.05,-.27,1.69),sL=(.21,-.03,1.86),eL=(.74,.03,2.05),wL=(1.20,-.03,1.78),hL=(1.31,-.05,1.70),sR=(-.20,-.03,1.88),eR=(-.70,.03,1.86),wR=(-1.17,-.03,1.98),hR=(-1.29,-.05,2.00)),
 # and two that come for you
 'e':dict(hip=(.05,.30,1.05),belly=(.03,.16,1.22),chest=(.0,-.06,1.42),neck=(-.02,-.24,1.52),jaw=(-.09,-.36,1.50),head=(-.13,-.37,1.60),top=(-.19,-.35,1.69),sL=(.21,-.10,1.52),eL=(.58,-.22,1.72),wL=(.60,-.66,1.42),hL=(.57,-.78,1.36),sR=(-.20,-.08,1.50),eR=(-.66,-.05,1.36),wR=(-.72,-.48,1.00),hR=(-.70,-.60,.94),
   uL=(.12,.30,1.0),kL=(.26,-.12,.66),aL=(.22,.06,.09),tL=(.25,-.10,.03),uR=(-.04,.32,1.0),kR=(-.26,.20,.60),aR=(-.24,.62,.12),tR=(-.28,.50,.03)),
 'f':dict(hip=(.12,.62,1.18),belly=(.09,.44,1.36),chest=(.05,.18,1.56),neck=(.02,.0,1.60),jaw=(-.035,-.12,1.50),head=(-.06,-.14,1.605),top=(-.095,-.12,1.70),sL=(.25,.14,1.66),eL=(.60,-.04,1.80),wL=(.44,-.44,1.72),hL=(.40,-.54,1.69),sR=(-.17,.16,1.64),eR=(-.60,.02,1.52),wR=(-.52,-.42,1.30),hR=(-.48,-.52,1.27),
   uL=(.18,.62,1.1),kL=(.25,.40,.6),aL=(.22,.60,.09),tL=(.25,.44,.03),uR=(.04,.62,1.1),kR=(-.02,.50,.6),aR=(-.04,.70,.09),tR=(-.08,.54,.03))}
def figure(skin,gown,hair,pose=None,seed=1,gape=1.):
    """Someone who should not be there: too thin, fingers too long, hair where the face should be."""
    r=random.Random(seed); J=dict(STAND)
    for k,v in POSE.get(pose,{}).items(): J[k]=(*v,STAND[k][3])
    E='hip-belly belly-chest chest-neck neck-jaw jaw-head head-top chest-sL sL-eL eL-wL wL-hL chest-sR sR-eR eR-wR wR-hR hip-uL uL-kL kL-aL aL-tL hip-uR uR-kR kR-aR aR-tR'.split()
    for s in 'LR':
        w,h=Vector(J['w'+s][:3]),Vector(J['h'+s][:3]); d=(h-w).normalized(); side=d.cross(Vector((0,-1,.25))); side=(side if side.length>.2 else Vector((1,0,0))).normalized()
        for i in range(4):
            q=(i-1.5)*.36; a=h+side*(i-1.5)*.020+d*.03; b=a+(d+side*q*.9+Vector((0,-.18,0))).normalized()*.12; c=b+(d+side*q*.3+Vector((0,-.35,-.15))).normalized()*.12
            for n,p,rr in(('p',a,.011),('q',b,.008),('r',c,.004)): J[f'{n}{s}{i}']=(*p,rr)
            E+=[f'h{s}-p{s}{i}',f'p{s}{i}-q{s}{i}',f'q{s}{i}-r{s}{i}']
    k=list(J); me=bpy.data.meshes.new('fig'); me.from_pydata([J[i][:3] for i in k],[(k.index(a),k.index(b)) for a,b in (e.split('-') for e in E)],[])
    o=obj('fig',me,skin); m=o.modifiers.new('s','SKIN')
    for i,n in enumerate(k): x=J[n][3]; me.skin_vertices[0].data[i].radius=(x,x*(.8 if n in('chest','belly','hip') else 1))
    me.skin_vertices[0].data[0].use_root=True
    s=o.modifiers.new('u','SUBSURF'); s.levels=s.render_levels=3
    t=bpy.data.textures.new('n','CLOUDS'); t.noise_scale=.07; q=o.modifiers.new('d','DISPLACE'); q.texture=t; q.strength=.014; q.mid_level=.5
    # torn gown, hung from the shoulders and falling straight from the hips
    V=lambda n:Vector(J[n][:3]); sp=[V('chest').lerp(V('neck'),.42),V('chest'),V('belly'),V('hip')]
    bm=bmesh.new(); n=56; rows=20; vs=[]
    for j in range(rows+1):
        f=j/rows
        if f<.5: g=f/.5*3; i=min(2,int(g)); c=sp[i].lerp(sp[i+1],g-i)
        else: c=V('hip')+Vector((0,0,-(f-.5)*.92))+((V('kL')+V('kR'))/2-V('hip'))*Vector((1,1,0))*(f-.5)*.8
        row=[]
        for i in range(n):
            a=i/n*math.tau; w=.085+.055*min(1,f*7)-.045*math.exp(-((f-.33)/.12)**2); w=w+.13*max(0,f-.45)+.030*math.sin(a*7+j*.22)*max(0,f-.25)+.02*mn.noise(Vector((math.cos(a)*2,math.sin(a)*2,f*3+seed)))
            row.append(bm.verts.new((c.x+math.cos(a)*w*1.12,c.y+math.sin(a)*w*.80,c.z)))
        vs.append(row)
    for j in range(rows):
        for i in range(n):
            if j>9 and mn.noise(Vector((i*.45,j*.10,seed)))>.40-(j-9)*.085: continue
            bm.faces.new((vs[j][i],vs[j][(i+1)%n],vs[j+1][(i+1)%n],vs[j+1][i]))
    gm=from_bm(bm); gm.shade_smooth(); parts=[o,obj('gown',gm,gown)]
    hd,tp=V('head'),V('top'); up=(tp-V('jaw')).normalized(); face=pose in('e','f') or str(pose).startswith('g'); fw=(Vector((0,-1,0))-up*Vector((0,-1,0)).dot(up)).normalized(); sd=up.cross(fw)
    if face: # two pits and a mouth that opens too far
        blk=m_plain('pit',(.0015,.001,.001),.35)
        def blob(c,r3,mat,n=2):
            bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=n+1,radius=1); X=Matrix((sd,up,fw)).transposed()
            for v in bm.verts: v.co=c+X@Vector((v.co.x*r3[0],v.co.y*r3[1],v.co.z*r3[2]))
            me=from_bm(bm); me.shade_smooth(); parts.append(obj('b',me,mat)); return parts[-1]
        close=str(pose).startswith('g'); k=gape-1
        if not close:
            o=blob(hd+up*.005,(.082,.112,.092),skin,3); o.data.materials.clear(); o.data.materials.append(skin)
            for v in o.data.vertices:
                q=v.co-hd; x,y,z=q.dot(sd),q.dot(up),q.dot(fw)
                if z>0:
                    for ex in(-.034,.034): v.co-=fw*.050*math.exp(-(((x-ex)/.021)**2+((y-.018)/.024)**2))
                    v.co-=fw*.060*math.exp(-((x/(.022*(1+(gape-1)*.5)))**2+((y+.066)/(.034*gape))**2)); v.co+=fw*.014*math.exp(-((x/.012)**2+((y+.012)/.030)**2)); v.co-=sd*math.copysign(.012,x)*math.exp(-((y+.03)/.035)**2)
            for ex in(-.034,.034): blob(hd+sd*ex+up*.018+fw*.040,(.020,.023,.014),blk); blob(hd+sd*ex+up*.016+fw*.0555,(.0032,.0032,.002),m_plain('eye',(.8,.8,.75),.1),1)
            blob(hd-up*(.064+.010*(gape-1))+fw*.034,(.021*(1+(gape-1)*.5),.036*gape,.014),blk)
        else: # seen from a hand's breadth away: the jaw has come down much too far, and there is only a hole behind the teeth
            o=blob(hd+up*.005,(.080,.114,.094),skin,5); o.data.materials.clear(); o.data.materials.append(skin); E2=lambda x,y,a,b:math.exp(-((x/a)**2+(y/b)**2)); my=-.062-.040*k; mw,mh=.021+.007*k,.016+.040*k
            for v in o.data.vertices:
                q=v.co-hd; x,y,z=q.dot(sd),q.dot(up),q.dot(fw); dn=max(0,-.012-y); y2=y-dn*.80*k; x2=x*(1-.30*min(1,max(0,-y)/.10)); v.co+=up*(y2-y)+sd*(x2-x); x,y=x2,y2
                if z<=0: continue
                for ex in(-.033,.033): v.co-=fw*.046*E2(x-ex,y-.018,.019,.021); v.co+=fw*.010*E2(x-ex*1.1,y-.046,.022,.007)   # sockets under a brow
                v.co+=fw*(.013*E2(x,y+.014,.009,.024)+.008*E2(abs(x)-.047,y+.018,.014,.012)); v.co-=fw*.018*E2(abs(x)-.043,y+.055+.02*k,.013,.030)   # nose, cheekbones, hollow cheeks
                m=1/(1+math.exp(min(60,((x/mw)**2+((y-my)/mh)**2-1)*7))); v.co-=fw*.075*m; v.co+=fw*.006*math.exp(-(((x/mw)**2+((y-my)/mh)**2-1.25)/.35)**2)   # the hole and its lips
                v.co+=fw*(.0022*mn.noise(Vector((x*60,y*45,seed)))+.0010*mn.noise(Vector((x*190,y*120,seed))))
            for ex in(-.033,.033): blob(hd+sd*ex+up*.018+fw*.034,(.017,.018,.013),blk,3); blob(hd+sd*(ex*.97)+up*.017+fw*.0478,(.0048,.0048,.0026),m_plain('eye',(1.,1.,.95),.05),2)
            hole=m_plain('hole',(.0006,.0003,.0003),1.); blob(hd+up*my+fw*.004,(mw*1.25,mh*1.15,.012),hole,3); ivory=m_plain('ivory',(.42,.36,.22),.35,dirt=.6)
            for row,sg in((9,1),(8,-1)):
                for n in range(row):
                    a=(n/(row-1)-.5)*2; x=a*mw*.86; y=my+sg*mh*.93*math.sqrt(max(0,1-a*a*.70)); z=.050-.016*a*a-(.012*k if sg<0 else 0)
                    b=blob(hd+sd*x+up*(y-sg*.004)+fw*z,(.0026+r.uniform(-.0004,.0006),.0085+r.uniform(-.002,.003),.0022),ivory,2)
    # hair hangs whichever way is down
    for i in range(1500 if face and close else 420 if face else 260):
        q=Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized()
        if q.dot(up)<-.05: q=-q
        if face and q.dot(fw)>.25 and abs(q.dot(sd))<.55 and (close or r.random()<.93): continue
        p=hd.lerp(tp,.35)+q*(.104 if face else .094); L=r.uniform(.25,.75); out=Vector((q.x,q.y,0))*.030; P=[p-q*.01,p+q*.010+out*.4+Vector((0,0,-.02))]; cl=Vector((r.gauss(0,.004),r.gauss(0,.004),0))*(.6 if face and close else 1)
        for z in range(1,7): P.append(P[1]+out*min(1,z*.5)+cl*z*z*.5+Vector((r.gauss(0,.002),r.gauss(0,.002),-L*z/6)))
        parts.append(tube(P,r.uniform(.0004,.0010) if face and close else r.uniform(.0010,.0024) if face else r.uniform(.0018,.0040),hair,True,res=1))
    if face and close: # a few wet strands from the crown, down across the face
        for x in(-.052,-.047,-.030,.012,.017,.041,.046,.056):
            L=r.uniform(.16,.34); j=lambda:r.gauss(0,.0025); P=[hd+sd*(x*.5)+up*.112-fw*.01,hd+sd*(x*.8+j())+up*.098+fw*.045,hd+sd*(x+j())+up*.060+fw*.080]; b=r.gauss(0,.010)
            for z in range(1,5): P.append(P[2]-up*(L*z/4)+fw*.010+sd*(b*(z/4)**2+j()))
            for q in range(3): parts.append(tube([p+Vector((r.gauss(0,.0012),r.gauss(0,.0012),0)) for p in P],r.uniform(.0003,.0006),hair,True,res=2))
    return merge(parts,'figure')

# ---------- render ----------
def setup(cam_loc,pitch,groups,w,h,spp,yaw=0.,roll=0.,haze=0.,lon=60,lat=42,clampi=8,world=None,aniso=.45,box_c=None,box_s=None):
    s=bpy.context.scene; c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); s.collection.objects.link(o); s.camera=o
    o.location=cam_loc; M=Matrix.Rotation(math.radians(yaw),3,'Z')@Matrix.Rotation(math.radians(90+pitch),3,'X')@Matrix.Rotation(math.radians(roll),3,'Z'); o.rotation_euler=M.to_euler()
    s['basis']=[*M.col[0],*M.col[1],*(-M.col[2])]
    c.type='PANO'; c.panorama_type='EQUIRECTANGULAR'
    c.longitude_min=-math.radians(lon); c.longitude_max=math.radians(lon); c.latitude_min=-math.radians(lat); c.latitude_max=math.radians(lat)
    c.clip_start=.01; c.clip_end=2000
    r=s.render; r.resolution_x=w; r.resolution_y=h; r.resolution_percentage=100
    y=s.cycles; y.samples=spp; y.use_adaptive_sampling=True; y.adaptive_threshold=.012; y.use_denoising=False
    y.max_bounces=7; y.diffuse_bounces=4; y.glossy_bounces=3; y.transmission_bounces=4; y.transparent_max_bounces=12; y.volume_bounces=0
    y.sample_clamp_indirect=clampi; y.sample_clamp_direct=0; y.caustics_reflective=False; y.caustics_refractive=False; y.blur_glossy=.6
    y.use_light_tree=True
    try: y.use_auto_tile=True; y.tile_size=2048
    except Exception: pass
    vl=s.view_layers[0]
    for g in groups: vl.lightgroups.add(name=g)
    a=vl.aovs.add(); a.name='mask'; a.type='VALUE'
    vl.use_pass_z=True; vl.cycles.denoising_store_passes=True
    if world is None:
        wd=bpy.data.worlds.new('w'); s.world=wd
        try: wd.use_nodes=True
        except Exception: pass
        b=[n for n in wd.node_tree.nodes if n.type=='BACKGROUND']
        if b: b[0].inputs[1].default_value=0
    if haze:
        g=G('haze'); v=g.n('VolumeScatter',ins={'Color':(1,1,1),'Density':haze,'Anisotropy':aniso}); om=g.t.nodes.new('ShaderNodeOutputMaterial'); g.t.links.new(v.o,om.inputs['Volume'])
        obj('haze',box_me(*box_s,0),g.m,box_c)
    s.view_settings.view_transform='Standard'
    return s

def render(tag,groups,depth=True,preview=None,alpha=False):
    """One render; every light group is denoised on its own and saved as linear EXR."""
    s=bpy.context.scene; t0=time.time(); d=os.path.join(OUT,tag); os.makedirs(d,exist_ok=True)
    t=bpy.data.node_groups.new('comp','CompositorNodeTree'); s.compositing_node_group=t
    rl=t.nodes.new('CompositorNodeRLayers'); rl.scene=s
    names=[o.name for o in rl.outputs]; print('PASSES',names)
    f=t.nodes.new('CompositorNodeOutputFile'); f.directory=d; f.file_name=''; f.format.media_type='IMAGE' if hasattr(f.format,'media_type') else None
    f.format.file_format='OPEN_EXR'; f.format.color_depth='16'
    def save(name,sock,typ='RGBA'):
        f.file_output_items.new(typ,name); t.links.new(sock,f.inputs[name])
    for g in groups:
        k=t.nodes.new('CompositorNodeDenoise'); t.links.new(rl.outputs['Combined_'+g],k.inputs['Image']); t.links.new(rl.outputs['Denoising Albedo'],k.inputs['Albedo']); t.links.new(rl.outputs['Denoising Normal'],k.inputs['Normal'])
        save(g,k.outputs[0])
    save('zmask',rl.outputs['mask'],'FLOAT')
    if alpha: save('alpha',rl.outputs['Alpha'],'FLOAT')
    s.render.use_compositing=True
    bpy.ops.render.render(write_still=False)
    if depth:
        # distances come from a second, haze-free render: inside fog Cycles reports where the ray scattered, not what it reached
        for o in [o for o in s.objects if o.name.startswith('haze')]: o.hide_render=True
        q=s.cycles; q.samples=1; q.use_adaptive_sampling=False; q.max_bounces=0; s.render.filter_size=.01
        t=bpy.data.node_groups.new('comp2','CompositorNodeTree'); s.compositing_node_group=t; rl=t.nodes.new('CompositorNodeRLayers'); rl.scene=s
        f=t.nodes.new('CompositorNodeOutputFile'); f.directory=d; f.file_name=''; f.format.media_type='IMAGE' if hasattr(f.format,'media_type') else None
        f.format.file_format='OPEN_EXR'; f.format.color_depth='16'; f.file_output_items.new('FLOAT','zdepth'); t.links.new(rl.outputs['Depth'],f.inputs['zdepth']); bpy.ops.render.render(write_still=False)
    print('RENDERED',tag,round(time.time()-t0,1),os.listdir(d))

def args():
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    return {k:v for k,v in (x.split('=') for x in a)}

GL={'T':[[(0,1),(1,1)],[(.5,1),(.47,0)]],'H':[[(0,1),(.05,0)],[(1,1),(.95,0)],[(0,.5),(1,.55)]],'E':[[(.9,1),(0,.97),(.05,0),(.95,.05)],[(.03,.5),(.75,.55)]],'Y':[[(0,1),(.5,.48)],[(1,1),(.3,0)]],
 'A':[[(0,0),(.5,1),(1,0)],[(.2,.4),(.85,.38)]],'R':[[(.05,0),(0,1),(.85,.85),(.8,.6),(.1,.48),(.95,0)]],'O':[[(.5,1),(.05,.75),(.05,.25),(.5,0),(.95,.25),(.95,.75),(.45,1.02)]],'U':[[(0,1),(.05,.2),(.5,0),(.95,.2),(1,1)]],
 'N':[[(0,0),(0,1),(1,0),(1,1)]],'L':[[(0,1),(0,0),(.9,.03)]],'I':[[(.5,1),(.5,0)]],'S':[[(.95,.85),(.5,1),(.05,.75),(.9,.3),(.5,0),(0,.15)]],'D':[[(0,0),(0,1),(.9,.6),(.85,.3),(0,0)]],'G':[[(.95,.85),(.4,1),(0,.5),(.4,0),(.95,.2),(.95,.5),(.5,.48)]],'K':[[(0,1),(.02,0)],[(.9,1),(.05,.45),(.95,0)]],'F':[[(.9,1),(0,.97),(.03,0)],[(.03,.5),(.7,.52)]],'W':[[(0,1),(.25,0),(.5,.7),(.75,0),(1,1)]],'P':[[(.05,0),(0,1),(.85,.85),(.8,.6),(.1,.48)]]}
def scrawl(txt,at,u,h,mat,r=.021):
    """Words painted by hand, with runs."""
    a=Vector(at); u=Vector(u); n=Vector((0,0,1)).cross(u); x=0
    for ch in txt:
        if ch!=' ':
            for st in GL[ch]:
                P=[]
                for (p,q),(p2,q2) in zip(st,st[1:]):
                    for i in range(6): t=i/6; P.append((p+(p2-p)*t,q+(q2-q)*t))
                P.append(st[-1]); P=[a+u*(x+(p*.62+R.gauss(0,.012))*h)+Vector((0,0,(q+R.gauss(0,.012))*h)) for p,q in P]
                flat(tube(P,r*h/.3,mat,True,res=3),a.x)
                for i in range(2):
                    if R.random()<.6: p=R.choice(P); L=R.uniform(.08,.45); flat(tube([p,p+Vector((0,R.gauss(0,.004),-L*.5)),p+Vector((0,R.gauss(0,.006),-L))],r*.22,mat,True),a.x)
        x+=h*(.84 if ch!=' ' else .5)
def flat(o,x,k=.14): o.scale.x=k; o.location.x=x*(1-k); return o
def hand(at,mat):
    a=Vector(at);
    tb=lambda *q,**k: flat(tube(*q,**k),a.x); t=R.gauss(0,.5); f=lambda y,z:a+Vector((0,y*math.cos(t)-z*math.sin(t),y*math.sin(t)+z*math.cos(t)))
    for i in range(4): y=-.033+i*.022; tb([f(y*.8,.02),f(y*1.1,.095+.012*(1-abs(i-1.5)))],.0095,mat,res=2)
    tb([f(-.03,-.02),f(-.072,.035)],.0105,mat,res=2); tb([f(-.02,-.03),f(0,.0),f(.022,-.025),f(.0,-.045),f(-.02,-.03)],.017,mat,res=2)
    L=R.uniform(.1,.5)
    for i in range(4): y=-.033+i*.022; p=f(y,0); tb([p,p+Vector((0,R.gauss(0,.01),-L*R.uniform(.5,1)))],.004,mat,res=1)
