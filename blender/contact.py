# Looks at a render: every light on its own, and all of them together. blender -b -P contact.py -- <folder in out> <columns> <step>
import sys,os; D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
from sheet import sheet
a=sys.argv[sys.argv.index('--')+1:]; print(sheet(D+'/out/'+a[0],D+f'/out/k_{a[0]}.jpg',int(a[1]),int(a[2]))); sheet(D+'/out/'+a[0],D+f'/out/s_{a[0]}.jpg',one='sum')
