# baked PNGs -> webp for the site. pack.py <png dir> <site dir>
import sys,os,json,glob
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
src,site=sys.argv[1:3]; meta=json.load(open(site+'/scenes.json')) if os.path.exists(site+'/scenes.json') else {}
for d in 'ps': os.makedirs(f'{site}/{d}',exist_ok=True)
for s in('corridor','tower','booth'):
  if os.path.exists(f'{src}/{s}.json'): meta[s]=json.load(open(f'{src}/{s}.json'))
def one(p):
    n=os.path.basename(p)[:-4]; im=Image.open(p); im=im.convert('RGB'); full=im.width
    for d,w in(('p',full),('s',full//2)):
        w=min(w,im.width); i=im.resize((w,round(im.height*w/im.width)),Image.NEAREST if n.endswith('_depth') else Image.LANCZOS) if w!=im.width else im
        i.save(f'{site}/{d}/{n}.webp',lossless=n.endswith('_depth'),quality=92 if n.endswith(('_depth','_mask')) else 84 if d=='p' else 82,method=5)
with ThreadPoolExecutor(4) as ex: list(ex.map(one,glob.glob(src+'/*.png')))
json.dump(meta,open(site+'/scenes.json','w'),separators=(',',':'))
for d in'ps': print(d,round(sum(os.path.getsize(f) for f in glob.glob(f'{site}/{d}/*'))/1e6,1),'MB')
