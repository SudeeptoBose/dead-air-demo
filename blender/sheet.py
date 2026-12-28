# contact sheet: tone-mapped groups + everything together. run with blender -b --python-expr or exec
import OpenImageIO as oi, numpy as np, os, glob
def load(p):
    b=oi.ImageBuf(p); return b.get_pixels(oi.FLOAT)
def sheet(d,out,cols=4,step=1,tints=None,one=None):
    fs=sorted(f for f in glob.glob(d+'/*.exr') if not os.path.basename(f).startswith('z')); ims=[load(f)[::step,::step,:3] for f in fs]; ims=[np.nan_to_num(i) for i in ims]
    tone=lambda x:np.clip(1-np.exp(-x*1.6),0,1)**(1/2.2)
    tot=sum(ims)
    if one=='sum': big=tone(tot*.7)
    else:
        T=[tone(tot*.7)]+[tone(i*2) for i in ims]; T=[t for t in T]; h,w,_=T[0].shape
        while len(T)%cols: T.append(np.zeros((h,w,3)))
        big=np.concatenate([np.concatenate(T[i:i+cols],1) for i in range(0,len(T),cols)],0)
    b=oi.ImageBuf(oi.ImageSpec(big.shape[1],big.shape[0],3,'uint8')); b.set_pixels(oi.ROI(),big.astype(np.float32)); b.write(out); return [os.path.basename(f) for f in fs]
