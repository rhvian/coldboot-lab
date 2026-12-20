# -*- coding: utf-8 -*-
import os, subprocess, sys, time, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
CLIPS=ROOT/"clips"; CLIPS.mkdir(exist_ok=True)
LOGS=ROOT/"work"/"render_logs"; LOGS.mkdir(parents=True,exist_ok=True)

def ensure_demo_frames():
    frames=ROOT/"work"/"demo_frames"
    if frames.exists() and any(frames.glob("f_*.png")): return
    frames.mkdir(parents=True,exist_ok=True)
    for cand in [ROOT.parent/"materials"/"final"/"demo.mp4", ROOT.parent.parent/"materials"/"final"/"demo.mp4", ROOT.parent/"materials"/"final"/"demo.mp4"]:
        if cand.exists():
            subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(cand),"-vf","fps=30",str(frames/"f_%05d.png")],check=True)
            return
    raise RuntimeError("materials/final/demo.mp4 not found; cannot extract demo_frames")

def render(n):
    import v2_motion as m
    sc=m.SC[n]; fs=int(round(sc["start"]*30)); fe=int(round(sc["end"]*30)); nf=fe-fs
    out=CLIPS/f"s{n}.mp4"
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080","-r","30","-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-threads","4","-movflags","+faststart",str(out)]
    log=(LOGS/f"s{n}.ffmpeg.log").open("w",encoding="utf-8")
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
    fn=getattr(m,f"scene{n}"); t0=time.time()
    try:
        for i in range(nf):
            t=i/30.0
            img=fn(t)
            if img is None: raise RuntimeError(f"scene{n} returned None at t={t}")
            if img.mode!="RGB": img=img.convert("RGB")
            proc.stdin.write(img.tobytes())
            if i and i%150==0: print(f"[S{n}] {i}/{nf} t={t:.1f} elapsed={time.time()-t0:.1f}s",flush=True)
        proc.stdin.close()
        rc=proc.wait()
        if rc!=0: raise RuntimeError(f"ffmpeg rc={rc}>")
        el=time.time()-t0
        size=out.stat().st_size
        print(f"[S{n}] DONE frames={nf} dur={nf/30:.3f}s elapsed={el:.1f}s size={size}",flush=True)
        (LOGS/f"s{n}.done").write_text(f"{nf} {el:.2f} {size}\n")
    except Exception as e:
        traceback.print_exc()
        try: proc.stdin.close()
        except Exception: pass
        try: proc.wait(timeout=3)
        except Exception: proc.kill()
        raise

if __name__=="__main__":
    if len(sys.argv)>=3 and sys.argv[1]=="scene":
        ensure_demo_frames()
        render(int(sys.argv[2]))
    elif len(sys.argv)>=2 and sys.argv[1]=="all":
        # clean old markers
        ensure_demo_frames()
        for f in LOGS.glob("*.done"): f.unlink()
        procs=[]
        for n in range(1,9):
            log=(LOGS/f"s{n}.stdout.log").open("w",encoding="utf-8")
            p=subprocess.Popen([sys.executable,"-u",str(Path(__file__).resolve()),"scene",str(n)],stdout=log,stderr=subprocess.STDOUT)
            procs.append((n,p,log))
        rc=0
        for n,p,log in procs:
            r=p.wait(); log.close(); print(f"scene {n} exit {r}",flush=True)
            if r!=0: rc=1
        sys.exit(rc)
