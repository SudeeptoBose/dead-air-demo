# lunge_XX.png from Blender -> webp for the page, with a wet glint added to each eye once it is close enough to see
import glob,os,sys,numpy as np
from PIL import Image
EYES={11:((491,507),(529,500),1.3),12:((477,507),(534,498),1.6),13:((410,491),(554,472),3.0)}
src,dst=sys.argv[1:3]
for d in 'ps': os.makedirs(f'{dst}/{d}',exist_ok=True)
for f in sorted(glob.glob(src+'/lunge_*.png')):
    a=np.asarray(Image.open(f).convert('RGBA')).astype(np.float32)/255;n=os.path.basename(f)[:-4];i=int(n[-2:])
    if i in EYES:
        y,x=np.mgrid[0:a.shape[0],0:a.shape[1]];*E,s=EYES[i];g=sum(np.exp(-(((x-u)**2+(y-v)**2)/(2*s*s))**2) for u,v in E)
        a=a.copy();l=a[...,:3]**2.2+g[...,None]*np.array((.34,.34,.05));a[...,:3]=np.clip(l,0,1)**(1/2.2)
    im=Image.fromarray((a*255+.5).astype(np.uint8),'RGBA')
    for d,w in(('p',896),('s',448)): Image.merge('RGBA',[c.resize((w,w),Image.LANCZOS) for c in im.split()]).save(f'{dst}/{d}/{n}.webp',quality=80,alpha_quality=80,method=6,exact=True)
