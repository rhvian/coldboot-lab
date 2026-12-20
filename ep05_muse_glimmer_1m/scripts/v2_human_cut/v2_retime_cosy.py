# -*- coding: utf-8 -*-
"""Fit each CosyVoice2 established-voice beat onto the audited video's original beat
window using pitch-preserving ffmpeg atempo; write exact-length 48k WAV + MP3."""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
SR=48000
RAW=ROOT/"work"/"cosy_raw"; RET=ROOT/"work"/"cosy_retimed"; RET.mkdir(parents=True,exist_ok=True)
TL=json.loads((ROOT/"work"/"timeline_raw.json").read_text(encoding="utf-8"))
SEG=json.loads((ROOT/"v2_segments.json").read_text(encoding="utf-8"))
targets={b["id"]:b["end"]-b["start"] for sc in TL["timeline"] for b in sc["beats"]}
# backup old wrong-voice beats once
old=ROOT/"audio_beats"; back=ROOT.parent/"archive_rejected_edge_voice"/"audio_beats_edge"
if old.exists() and not back.exists():
    back.parent.mkdir(exist_ok=True); import shutil; shutil.copytree(old,back)
OLDRAW=ROOT/"work"/"audio_beats_edge_raw"
if old.exists() and not OLDRAW.exists():
    OLDRAW.mkdir(); [shutil.copy2(f,OLDRAW/f.name) for f in old.glob("*.mp3")]
outdir=ROOT/"audio_beats"; outdir.mkdir(exist_ok=True)
report=[]
for b in SEG["beats"]:
    sid=b["id"]; raw=RAW/(sid+".wav"); tgt=targets[sid]
    if not raw.exists(): raise SystemExit(f"missing {raw}")
    nd=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nokey=1",str(raw)],text=True).strip())
    tempo=nd/tgt
    # ffmpeg atempo is pitch-preserving; support outside .5-2 by chain (not expected)
    chain=[]
    t=tempo
    while t>2.0: chain.append("atempo=2.0"); t/=2.0
    while t<0.5: chain.append("atempo=0.5"); t/=0.5
    chain.append(f"atempo={t:.8f}")
    filt=",".join(chain)+",aresample=48000"
    proc=subprocess.run(["ffmpeg","-v","error","-i",str(raw),"-af",filt,"-ac","1","-ar","48000","-f","f32le","pipe:1"],stdout=subprocess.PIPE,check=True)
    x=np.frombuffer(proc.stdout,dtype=np.float32).astype(np.float32).copy()
    need=int(round(tgt*SR))
    if len(x)>need: x=x[:need]
    elif len(x)<need: x=np.concatenate([x,np.zeros(need-len(x),dtype=np.float32)])
    # tiny edge fades (5 ms) to prevent clicks; keep all speech intact
    fi=int(0.004*SR); fo=int(0.018*SR)
    if len(x)>fi+fo:
        x[:fi]*=np.linspace(0,1,fi,dtype=np.float32); x[-fo:]*=np.linspace(1,0,fo,dtype=np.float32)
    wavp=RET/(sid+".wav")
    with wave.open(str(wavp),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes())
    mp3=outdir/(sid+".mp3")
    subprocess.run(["ffmpeg","-y","-v","error","-i",str(wavp),"-c:a","libmp3lame","-b:a","192k",str(mp3)],check=True)
    report.append({"id":sid,"raw_s":round(nd,3),"target_s":round(tgt,3),"tempo":round(tempo,4),"fitted_s":round(len(x)/SR,3)})
    print(f"{sid} raw={nd:.2f}s target={tgt:.2f}s tempo={tempo:.3f} -> {len(x)/SR:.3f}s",flush=True)
(ROOT/"work"/"cosy_retime_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("RETIME_DONE",len(report),"tempo range",min(r["tempo"] for r in report),max(r["tempo"] for r in report))
