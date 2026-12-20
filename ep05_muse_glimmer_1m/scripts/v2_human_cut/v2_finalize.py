# -*- coding: utf-8 -*-
import json, subprocess, sys, re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CLIPS=ROOT/"clips"; WORK=ROOT/"work"; EXP=ROOT/"export"; EXP.mkdir(exist_ok=True)
TL=json.loads((WORK/"timeline_raw.json").read_text(encoding="utf-8"))
# check clips
lst=WORK/"concat_v2.txt"; lines=[]
for n in range(1,9):
    p=CLIPS/f"s{n}.mp4"
    if not p.exists(): raise SystemExit(f"missing {p}")
    lines.append(f"file '{(p).as_posix()}'")
lst.write_text("\n".join(lines),encoding="utf-8")
master=EXP/"EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4"
cmd=["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(lst),"-i",str(WORK/"mix_full_48k_stereo.wav"),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",str(master)]
subprocess.run(cmd,check=True)
print("MASTER",master,master.stat().st_size)
probe=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration,size,bit_rate:stream=index,codec_name,codec_type,width,height,r_frame_rate,avg_frame_rate,pix_fmt,sample_rate,channels,bit_rate,nb_frames,duration","-of","json",str(master)],text=True)
(WORK/"probe_v2.json").write_text(probe,encoding="utf-8")
print(probe)
