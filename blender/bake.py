# EXR light passes -> one grey picture per lamp, one shared colour picture, depth and screen mask.
import OpenImageIO as oi, numpy as np, os, json, sys
D=os.path.dirname(os.path.abspath(__file__)); O=D+'/out'; Wd=O+'/web'; os.makedirs(Wd,exist_ok=True)
GR={'corridor':[f't{i}' for i in range(4)]+[f'r{i}' for i in range(8)]+['crt','exit','moon','back'],'tower':[f'f{i}' for i in range(12)]+['bill','street','sky','moon','mint','pale'],'booth':[f'a{i}' for i in range(6)]+['moon','neon','end','desk']+[f'm{i}' for i in range(9)]}
def load(p): return np.nan_to_num(oi.ImageBuf(p).get_pixels(oi.FLOAT),posinf=0,neginf=0)
def save(a,p):
    a=np.clip(a*255+.5,0,255).astype(np.uint8); a=a[...,None] if a.ndim==2 else a; a=np.ascontiguousarray(a)
    b=oi.ImageBuf(oi.ImageSpec(a.shape[1],a.shape[0],a.shape[2],'uint8')); b.set_pixels(oi.ROI(),a); b.write(p)
def fill(a,hole):
    """Paint over the holes from what surrounds them, coarse to fine."""
    if min(a.shape)<4 or not hole.any(): return np.where(hole,a[~hole].mean() if (~hole).any() else 0,a)
    h,w=a.shape; H,W=(h+1)//2,(w+1)//2; p=np.pad(a,((0,H*2-h),(0,W*2-w)),'edge'); v=np.pad(~hole,((0,H*2-h),(0,W*2-w)),'edge').astype(np.float32); q=lambda x:x[::2,::2]+x[1::2,::2]+x[::2,1::2]+x[1::2,1::2]; n=q(v); c=fill(q(p*v)/np.maximum(n,1e-6),n==0)
    u=np.pad(c,1,'edge'); f=lambda dy,dx:(9*u[1:-1,1:-1]+3*u[1+dy:u.shape[0]-1+dy,1:-1]+3*u[1:-1,1+dx:u.shape[1]-1+dx]+u[1+dy:u.shape[0]-1+dy,1+dx:u.shape[1]-1+dx])/16
    o=np.empty((H*2,W*2),np.float32); o[::2,::2]=f(-1,-1); o[1::2,::2]=f(1,-1); o[::2,1::2]=f(-1,1); o[1::2,1::2]=f(1,1); return np.where(hole,o[:h,:w],a)
def grow(m,r):
    for _ in range(r): m=m|np.roll(m,1,0)|np.roll(m,-1,0)|np.roll(m,1,1)|np.roll(m,-1,1)
    return m
OWN=('crt','bill','m0','m1','m2','m3','m4','m5','m6','m7','m8')
for s in (sys.argv[sys.argv.index('--')+1:] or GR):
    d=O+'/'+s; meta=json.load(open(O+f'/{s}.json')); meta['groups']=[]; C=0
    for g,p in [(g,d+f'/{g}.exr') for g in GR[s]]:
        x=np.maximum(load(p)[...,:3],0); L=x@np.array([.25,.55,.2],np.float32)
        if g in OWN: h=grow(L>.30*L.max(),4 if L.shape[1]>2000 else 2); Z=fill(L.astype(np.float32),h); x=np.where(h[...,None],Z[...,None],x); L=Z   # the lit glass itself is drawn live; keep only the light it throws
        n=float(np.percentile(L[::3,::3],96)); e=max(n,.002)
        # log curve: keeps the faint far wall and the burning tube in the same 8 bits
        save(np.log1p(np.minimum(L,8)/e)/np.log1p(8/e),Wd+f'/{s}_{g}.png'); meta['groups'].append([g,round(e,6),round(n,6)]); M=0; C=C+x/(n+.0005)
    l=C@np.array([.25,.55,.2],np.float32); c=C/np.maximum(l,1e-6)[...,None]; h,w,_=c.shape; c=c[:h//2*2,:w//2*2]; c=(c[::2,::2]+c[1::2,::2]+c[::2,1::2]+c[1::2,1::2])/4
    save((np.clip(c,0,3)/3)**(1/2),Wd+f'/{s}_color.png')
    z=load(d+'/zdepth.exr')[...,0]; z=np.clip(z,.3,300); save(1-np.log(z/.3)/np.log(1000),Wd+f'/{s}_depth.png'); save(load(d+'/zmask.exr')[...,0],Wd+f'/{s}_mask.png')
    K={'corridor':('fig',('back','t0')),'booth':('bfig',('end','neon'))}.get(s)
    if K and os.path.exists(O+f'/{K[0]}.json'): # the figure: lit from behind | lit from above | where it stands, side by side
        F=json.load(open(O+f'/{K[0]}.json')); x0,y0,x1,y1=F['box']; E=[]
        for i in range(F['n']):
            P=[]; ee=[]
            for g in K[1]:
                L=np.maximum(load(O+f'/{K[0]}{i:02d}/{g}.exr')[...,:3],0)@np.array([.25,.55,.2],np.float32); k=max(float(np.percentile(L[::2,::2],96)),.002); P.append(np.log1p(np.minimum(L,8)/k)/np.log1p(8/k)); ee.append(round(k,6))
            P.append(load(O+f'/{K[0]}{i:02d}/zmask.exr')[...,0]); a=np.concatenate(P,1); save(a[:a.shape[0]//2*2,:a.shape[1]//2*2],Wd+f'/{K[0]}_{i:02d}.png'); E.append(ee)
        meta['fig']={'box':[x0,1-y1,x1,1-y0],'e':E}
    json.dump(meta,open(Wd+f'/{s}.json','w')); print('BAKED',s,meta['groups'],w,h)
