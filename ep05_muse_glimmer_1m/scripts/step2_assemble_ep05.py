from __future__ import annotations
import json, re, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import ep05_cards as cards

SEG_JSON=ROOT/"segments_ep05.json"
AUDIO_DIR=ROOT/"03_audio"
CARD_DIR=ROOT/"04_cards"
CLIP_DIR=ROOT/"04_clips"; CLIP_DIR.mkdir(exist_ok=True)
EXPORT_DIR=ROOT/"05_export"; EXPORT_DIR.mkdir(exist_ok=True)
DEMO=ROOT/"materials"/"final"/"demo.mp4"
GAP=0.45
W,H=1920,1080
BG=(11,15,23); TEXT=(240,244,250); MUTED=(148,163,184); CYAN=(56,189,248)

def run(cmd,capture=True):
    r=subprocess.run(cmd,capture_output=capture,text=True)
    if r.returncode!=0:
        sys.stderr.write("CMD_FAILED: "+" ".join(map(str,cmd))+"\n"+(r.stderr or "")[-3000:]+"\n")
        raise RuntimeError("ffmpeg failed")
    return r

def probe_duration(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(p)],text=True).strip())

def render_card(png, mp3, out_mp4):
    dur=probe_duration(mp3)+GAP
    fc="[0:v]scale=1920:1080:flags=lanczos,fps=30,setsar=1[v];[1:a]aresample=48000,apad,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","30","-i",str(png),"-i",str(mp3),
         "-filter_complex",fc,"-map","[v]","-map","[a]","-t",f"{dur:.3f}",
         "-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",str(out_mp4)])
    return dur

def render_demo_clip():
    # full terminal demo re-enactment, slightly speed-matched to the narration window
    seg=cards.SEGS["seg06"]; mp3=AUDIO_DIR/"seg06.mp3"; hud=CARD_DIR/"seg06_hud.png"; out=CLIP_DIR/"seg06.mp4"
    dur=probe_duration(mp3)+GAP; sdur=probe_duration(DEMO); factor=sdur/dur
    fc=(f"[0:v]setpts={factor:.5f}*PTS,scale=1120:792:flags=lanczos,pad=1920:1080:400:194:#0b0f17,fps=30,setsar=1[bg];"
        "[bg][1:v]overlay=0:0:format=auto[v];"
        "[2:a]aresample=48000,apad,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    run(["ffmpeg","-y","-loglevel","error","-i",str(DEMO),"-loop","1","-i",str(hud),"-i",str(mp3),
         "-filter_complex",fc,"-map","[v]","-map","[a]","-t",f"{dur:.3f}",
         "-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",str(out)])
    return dur,factor,sdur

def fmt_srt_time(sec):
    ms=int(round(sec*1000)); hh,rem=divmod(ms,3600000); mm,rem=divmod(rem,60000); ss,ms=divmod(rem,1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"

def split_sub_clauses(text):
    # split only on Chinese punctuation outside parentheses; keep decimal/thousand commas intact
    frags=[]; cur=""; depth=0
    for ch in text:
        cur+=ch
        if ch in "（(": depth+=1
        elif ch in "）)": depth=max(0,depth-1)
        elif depth==0 and ch in "，。；：！？、":
            frags.append(cur.strip()); cur=""
    if cur.strip(): frags.append(cur.strip())
    merged=[]
    strong_end="。！？；："
    for f in frags:
        if merged and (merged[-1][-1] not in strong_end) and len(merged[-1])+len(f)<=30:
            merged[-1]+=" "+f if (merged[-1][-1].isascii() and merged[-1][-1].isalnum() and f[0].isascii() and f[0].isalnum()) else f
        else:
            merged.append(f)
    # ensure no whitespace doubled and trim terminal display punctuation
    return [re.sub(r"\s+"," ",x).strip() for x in merged]

def write_srt(timeline,out_srt):
    cues=[]; idx=1
    for seg,t0,_ in timeline:
        speech=probe_duration(AUDIO_DIR/(seg["id"]+".mp3"))
        clauses=split_sub_clauses(seg["sub_text"])
        tot=max(sum(len(c) for c in clauses),1)
        cur=t0
        for c in clauses:
            cd=speech*(len(c)/tot)
            cues.append(f"{idx}\n{fmt_srt_time(cur)} --> {fmt_srt_time(cur+cd)}\n{c.rstrip('，。；：、— ')}\n")
            cur+=cd; idx+=1
    out_srt.write_text("\n".join(cues),encoding="utf-8")
    return len(cues)

def make_qa(master,total,out_jpg,timeline):
    tmp=CARD_DIR/"_qa_ep05"; tmp.mkdir(exist_ok=True)
    # one midpoint frame from every segment, including the terminal replay
    tiles=[]
    for i,(seg,t0,d) in enumerate(timeline):
        t=t0+d*0.55; tp=tmp/f"qa_{i}.jpg"
        run(["ffmpeg","-y","-loglevel","error","-ss",f"{t:.2f}","-i",str(master),"-frames:v","1","-q:v","2",str(tp)])
        tiles.append(Image.open(tp).convert("RGB").resize((640,360),Image.Resampling.LANCZOS))
    rows=(len(tiles)+2)//3
    sheet=Image.new("RGB",(1920,rows*360),BG)
    for i,im in enumerate(tiles):
        r,c=divmod(i,3); sheet.paste(im,(c*640,r*360))
    sheet.save(out_jpg,quality=92)

def main():
    t_all=time.time(); segs=json.loads(SEG_JSON.read_text(encoding="utf-8"))
    cards.build_all_cards()
    timeline=[]; t_cur=0.0
    for idx,seg in enumerate(segs):
        sid=seg["id"]; vis=seg["visual"]; mp3=AUDIO_DIR/(sid+".mp3"); out=CLIP_DIR/(sid+".mp4")
        if not mp3.exists(): raise RuntimeError("missing audio "+sid)
        if vis=="demo_replay":
            dur,factor,sdur=render_demo_clip()
            print(f"[CLIP] {sid} demo_replay source={sdur:.2f}s speed={factor:.3f}x -> {dur:.2f}s",flush=True)
        else:
            png=CARD_DIR/(sid+".png")
            if not png.exists(): raise RuntimeError("missing card "+sid)
            dur=render_card(png,mp3,out)
            print(f"[CLIP] {sid} {vis} -> {dur:.2f}s",flush=True)
        timeline.append((seg,t_cur,dur)); t_cur+=dur
    # concat with stream copy
    concat=CLIP_DIR/"concat_ep05.txt"
    concat.write_text("\n".join(f"file '{(CLIP_DIR/(s['id']+'.mp4')).as_posix()}'" for s in segs),encoding="utf-8")
    master=EXPORT_DIR/"EP05_MuseGlimmer_1M_1080p30_Clean.mp4"
    run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(concat),"-c","copy","-movflags","+faststart",str(master)])
    srt=EXPORT_DIR/"EP05_MuseGlimmer_1M_zh.srt"; n=write_srt(timeline,srt)
    qa=EXPORT_DIR/"EP05_MuseGlimmer_1M_QA.jpg"; make_qa(master,t_cur,qa,timeline)
    info={"master":str(master),"duration":t_cur,"duration_hms":f"{int(t_cur//60)}:{int(t_cur%60):02d}","srt":str(srt),"srt_cues":n,"qa":str(qa),"segments":[{"id":s["id"],"title":s["chapter"],"visual":s["visual"],"start":t0,"duration":d,"audio":probe_duration(AUDIO_DIR/(s["id"]+".mp3"))} for s,t0,d in timeline]}
    (EXPORT_DIR/"EP05_build_manifest.json").write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"[OK] Master {master.name} {t_cur:.2f}s = {t_cur/60:.2f} min; {master.stat().st_size} bytes",flush=True)
    print(f"[OK] SRT {srt.name} {n} cues; QA {qa.name}; build {time.time()-t_all:.1f}s",flush=True)

if __name__=="__main__": main()
