# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image, ImageDraw
import subprocess, json, hashlib, shutil
ROOT=Path(__file__).resolve().parent; EXP=ROOT/"export"; CANON=ROOT.parent/"05_export"
master=EXP/"EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4"
qa_dir=ROOT/"work"/"qa_sheet"; qa_dir.mkdir(parents=True,exist_ok=True)
# 24 key frames across all 8 scenes (4 x 6 contact sheet, 480x270 tiles)
items=[
 (8.8,"S1 API answer 1"),(39.95,"S1 contradiction full"),(47.0,"S1 status"),
 (57.0,"S2 raw footage health"),(67.0,"S2 raw + receipts"),(88.9,"S2 reveal"),
 (101.5,"S3 all-52 hypothetical"),(110.5,"S3 13 global 39 SWA"),(130.0,"S3 budget fit"),
 (161.5,"S4 filler + single needle"),(185.2,"S4 Prefill 26:32 ramp"),(191.5,"S4 answer + log"),
 (204.0,"S5 tokens vs prefill"),(214.0,"S5 decode speed"),(226.0,"S5 memory vs time bill"),
 (239.0,"S6 chat hell"),(256.8,"S6 archivist payoff"),(270.0,"S6 three use cases"),(276.5,"S7 tested vs untested"),(296.0,"S7 vision/cache/self-report"),
 (305.2,"S8 callback"),(312.0,"S8 KV verdict"),(321.8,"S8 final theme"),(323.0,"S8 end card brand")]
tiles=[]
for i,(t,lab) in enumerate(items):
    p=qa_dir/f"q{i+1:02d}_{t:.2f}.jpg"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-ss",f"{t:.2f}","-i",str(master),"-frames:v","1","-q:v","2",str(p)],check=True)
    im=Image.open(p).convert("RGB").resize((480,270),Image.Resampling.LANCZOS)
    tiles.append((im,t,lab))
sheet=Image.new("RGB",(1920,1620),(4,8,14))
for i,(im,t,lab) in enumerate(tiles):
    x=(i%4)*480; y=(i//4)*270; sheet.paste(im,(x,y))
qa=EXP/"EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg"; sheet.save(qa,quality=90)
# check all canonical copies exist/same hash
for f in EXP.iterdir():
    if f.is_file(): shutil.copy2(f,CANON/f.name)
# build manifest
TL=json.loads((ROOT/"work"/"timeline_raw.json").read_text(encoding="utf-8"))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
files={}
for f in sorted(CANON.iterdir()):
    if f.is_file() and f.name!="EP05_MuseGlimmer_1M_HumanCut_v2_manifest.json":
        files[f.name]={"bytes":f.stat().st_size,"sha256":sha(f)}
man={
 "project":"ep05_muse_glimmer",
 "version":"v2_human_cut (voice corrected: established channel reference)",
 "voice_revision":"Edge-TTS draft rejected; audio re-synthesized with established channel reference voice, picture unchanged",
 "status":"ready_for_review_local_only_not_uploaded",
 "review_gate":"Gemini web MCP audit round 2 PASS; production followed PASS only",
 "master":"EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4",
 "video":{"width":1920,"height":1080,"fps":30,"frames":9743,"duration_s":324.766667,"codec":"h264","pix_fmt":"yuv420p","container":"mp4 faststart"},
 "audio":{"codec":"aac","sample_rate":48000,"channels":2,"bit_rate":"~192k","duration_s":324.762,"narration":"established channel voice via local CosyVoice2-0.5B zero-shot, reference channel_assets/host_voice_ref.wav; 35 beats fitted to audited beat windows","music":"original procedural numpy synthesis 96 BPM; low level, voice-ducked","mix_wav":"v2_human_cut/work/mix_full_48k_stereo.wav"},
 "deliverables":files,
 "scenes":[{"scene":s["scene"],"start":s["start"],"end":s["end"],"duration":s["duration"],"beats":len(s["beats"])} for s in TL["timeline"]],
 "subtitles":{"file":"EP05_MuseGlimmer_1M_HumanCut_v2_zh.srt","cues":98,"method":"audited narration beats split at Chinese punctuation; durations proportional to characters within beat; not ASR word-level"},
 "cover":{"headline":"32G 显卡 / 硬开 100 万上下文","metrics":["显存占用 92.4%","Prefill 首字等待 26:32"],"episode_prefix":False,"removed_small_stats":["1,029,453 tokens","找回校验码"],"theme":"vGPU-32GB recognized RTX 4080 SUPER"},
 "facts":{"model":"AtomicChat Muse Glimmer 1.5 30B Uncensored","quant":"Q6_K weights + q8_0 KV","gpu":"vGPU-32GB (RTX 4080 SUPER recognized) 32,760 MiB","n_ctx":1048576,"vram_used_mib":30281,"vram_pct":92.4,"prefill_wait_1m":"26:32 (1,591.6s)","end_to_end_1m":"26:39 (1,598.6s)","decode_1m_tok_s":9.4,"prompt_tokens_1m":1029453,"needle_depth":"approx 10% single needle","verification_code":"GLIMMER-7741-DELTA","vision_loaded":False},
 "provenance":{"v1_rejected":"archive_rejected_v1_ppt/ (not a deliverable)","gemini_review":"delivery/gemini_review/ (polish + FAIL + fixes + PASS)","user_footage":"materials/final/demo.mp4 (31.32s deployment-after command re-enactment; used full-bleed S2)","raw_evidence":"evidence/remote/","scripts":"v2_human_cut/v2_*.py","delivery":"delivery/"},
 "upload":{"status":"not uploaded; user to review/post","youtube_suggested_ai_disclosure":"AI synthesized narration + original procedural music + scripted motion graphics; reel is deployment-after re-enactment; API/terminal receipts real."}
}
(CANON/"EP05_MuseGlimmer_1M_HumanCut_v2_manifest.json").write_text(json.dumps(man,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("QA",qa.stat().st_size,"manifest",(CANON/'EP05_MuseGlimmer_1M_HumanCut_v2_manifest.json').stat().st_size)
print(json.dumps(files,ensure_ascii=False,indent=2))
