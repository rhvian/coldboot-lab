from pathlib import Path
from PIL import Image
import subprocess
ROOT=Path(__file__).resolve().parent
master=ROOT/"export"/"EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4"
out=ROOT/"work"/"qa_final"; out.mkdir(parents=True,exist_ok=True)
times=[1.2,8.8,15.6,20.6,35.0,38.6,47.0,56.0,67.0,89.5,101.5,110.5,123.5,130.0,136.0,143.5,150.0,161.5,170.8,183.0,188.2,192.2,204.0,214.0,226.0,239.0,249.5,258.5,267.0,276.5,295.0,299.0,304.0,312.0,320.0,323.0]
tiles=[]
for i,t in enumerate(times):
    p=out/f"f{i+1:02d}_{t}.jpg"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-ss",f"{t:.2f}","-i",str(master),"-frames:v","1","-q:v","2",str(p)],check=True)
    tiles.append(Image.open(p).convert("RGB").resize((640,360),Image.Resampling.LANCZOS))
for si in range(3):
    sheet=Image.new("RGB",(1920,1440),(0,0,0))
    chunk=tiles[si*12:(si+1)*12]
    for j,im in enumerate(chunk):
        sheet.paste(im,((j%3)*640,(j//3)*360))
    sp=out/f"sheet_{si+1}.jpg"; sheet.save(sp,quality=88); print(sp)
