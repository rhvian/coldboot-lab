from PIL import Image
import os, math, json, shutil
last=r'G:\mycode\ai_video_studio\lantern_time_travel\review\s6_tail_frames'
out=r'G:\mycode\ai_video_studio\lantern_time_travel\review\final_build'
for f in os.listdir(out):
    if f.startswith('blend_'): os.remove(os.path.join(out,f))
mapping=[]
for k in range(36):
    ff=684 + k - k*k/72.0
    a=int(math.floor(ff)); b=min(a+1,702); w=ff-a
    ia=Image.open(os.path.join(last,'f_%03d.png'%(a-684+1))).convert('RGB')
    ib=Image.open(os.path.join(last,'f_%03d.png'%(b-684+1))).convert('RGB')
    im=Image.blend(ia,ib,w) if w>0 else ia
    im.save(os.path.join(out,'blend_%03d.png'%k))
    mapping.append({'target':684+k,'src_a':a,'src_b':b,'w':round(w,4)})
open(os.path.join(out,'tail_frame_map.json'),'w').write(json.dumps(mapping,indent=1))
print('blended',len(mapping),'tail frames; first',mapping[:3],'last',mapping[-3:])