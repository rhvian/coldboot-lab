# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image
import sys, time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import v2_motion as m
args=sys.argv[1:]
n=int(args[0]); times=[float(x) for x in args[1].split(',')]
outdir=m.WORK/'previews'; outdir.mkdir(exist_ok=True)
fn=getattr(m,f"scene{n}")
frames=[]; t0=time.time()
for t in times:
    im=fn(t).convert('RGB').resize((640,360),Image.Resampling.LANCZOS); frames.append(im)
cols=3; rows=(len(frames)+cols-1)//cols
sheet=Image.new('RGB',(cols*640,rows*360),(0,0,0))
for i,im in enumerate(frames): sheet.paste(im,((i%cols)*640,(i//cols)*360))
p=outdir/f"s{n}_preview.jpg"; sheet.save(p,quality=88)
print(p, 'render_s',round(time.time()-t0,2))
