# -*- coding: utf-8 -*-
"""Re-synthesize the 35 audited beats in the ESTABLISHED channel voice.
Local CosyVoice2-0.5B zero-shot with channel_assets/host_voice_ref.wav.
CPU-only; reference prompt/speed technique follows hearing_commentary production.
Outputs work/cosy_raw/bXX.wav (24 kHz mono)."""
import json, os, subprocess, sys, time, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
COSY=r"D:\AI\CosyVoice2-0.5B"
PY=r"D:\AI\CosyVoice2-0.5B\py312\python.exe"
REF_CANDIDATES=[ROOT.parent.parent/"channel_assets"/"host_voice_ref.wav", ROOT.parent/"channel_assets"/"host_voice_ref.wav", ROOT.parent.parent.parent/"channel_assets"/"host_voice_ref.wav", ROOT/"reference"/"host_voice_ref.wav"]
REF=str(next((p for p in REF_CANDIDATES if p.exists()), REF_CANDIDATES[0]))
PLAN_CANDIDATES=[ROOT.parent.parent/"hearing_commentary"/"production"/"audio_plan_v31.json", ROOT.parent/"hearing_commentary"/"production"/"audio_plan_v31.json"]
PLAN=str(next((p for p in PLAN_CANDIDATES if p.exists()), PLAN_CANDIDATES[0]))
PROMPT_FALLBACK="打这个游文，我不是特别想跟着对线，去打这个游文，我不是特别想跟着对线的，我想玩点闲味东西"
RAW=ROOT/"work"/"cosy_raw"; LOGS=ROOT/"work"/"cosy_logs"
RAW.mkdir(parents=True,exist_ok=True); LOGS.mkdir(parents=True,exist_ok=True)
SPEED=1.10
NTHREADS=4
WORKERS=6

def load_texts():
    seg=json.loads((ROOT/"v2_segments.json").read_text(encoding="utf-8"))
    return {b["id"]:b["tts"] for b in seg["beats"]}
def plan_prompt():
    if Path(PLAN).exists():
        p=json.loads(Path(PLAN).read_text(encoding="utf-8"))
        return p["prompt_text"]
    return PROMPT_FALLBACK

def run_worker(ids):
    sys.path.insert(0,COSY); sys.path.append(os.path.join(COSY,"third_party","AcademiCodec")); sys.path.append(os.path.join(COSY,"third_party","Matcha-TTS"))
    import torch, torchaudio
    from cosyvoice.cli.cosyvoice import CosyVoice2
    from cosyvoice.utils.file_utils import load_wav
    os.chdir(COSY)
    torch.set_num_threads(int(os.environ.get("TTS_THREADS",str(NTHREADS))))
    print("WORKER_START",os.getpid(),"ids",ids,"threads",torch.get_num_threads(),flush=True)
    t0=time.time()
    tts=CosyVoice2("pretrained_models/CosyVoice2-0.5B",load_jit=False,load_onnx=False)
    print("MODEL_LOADED",round(time.time()-t0,1),"sr",tts.sample_rate,flush=True)
    ref=load_wav(REF,16000)
    prompt=plan_prompt(); texts=load_texts()
    for sid in ids:
        out=RAW/(sid+".wav"); tmp=RAW/(sid+".part.wav")
        if out.exists() and out.stat().st_size>20000:
            print("CACHED",sid,flush=True); continue
        ok=False; last=None
        for attempt in range(2):
            try:
                t1=time.time(); chunks=[]
                for j in tts.inference_zero_shot(texts[sid],prompt,ref,stream=False,speed=SPEED):
                    chunks.append(j["tts_speech"])
                wav=torch.cat(chunks,dim=-1)
                torchaudio.save(str(tmp),wav,tts.sample_rate)
                os.replace(tmp,out)
                d=wav.shape[-1]/tts.sample_rate
                print("DONE",sid,"audio_s",round(d,3),"synth_s",round(time.time()-t1,1),"elapsed",round(time.time()-t0,1),flush=True)
                ok=True; break
            except Exception as e:
                last=e; print("ATTEMPT_FAIL",sid,attempt,repr(e),flush=True); traceback.print_exc()
        if not ok:
            try: (RAW/(sid+".failed")).write_text(repr(last),encoding="utf-8")
            except Exception: pass
    print("WORKER_DONE",os.getpid(),round(time.time()-t0,1),flush=True)

def all_ids():
    seg=json.loads((ROOT/"v2_segments.json").read_text(encoding="utf-8"))
    return [b["id"] for b in seg["beats"]]
def durations():
    tl=json.loads((ROOT/"work"/"timeline_raw.json").read_text(encoding="utf-8"))
    return {b["id"]:b["end"]-b["start"] for sc in tl["timeline"] for b in sc["beats"]}

def orchestrate():
    ids=all_ids(); dur=durations()
    # LPT balanced buckets by target speech duration
    buckets=[[] for _ in range(WORKERS)]; loads=[0.0]*WORKERS
    for sid in sorted(ids,key=lambda x:-dur[x]):
        j=min(range(WORKERS),key=lambda k:loads[k]); buckets[j].append(sid); loads[j]+=dur[sid]
    print("BUCKETS",[(b,round(l,1)) for b,l in zip(buckets,loads)],flush=True)
    env=os.environ.copy(); env.update({"PYTHONIOENCODING":"utf-8","OMP_NUM_THREADS":str(NTHREADS),"MKL_NUM_THREADS":str(NTHREADS),"OPENBLAS_NUM_THREADS":str(NTHREADS),"TORCHDYNAMO_VERBOSE":"0","TTS_THREADS":str(NTHREADS)})
    t0=time.time(); roundno=0
    def missing(): return [s for s in ids if not ((RAW/(s+".wav")).exists() and (RAW/(s+".wav")).stat().st_size>20000)]
    while True:
        roundno+=1; todo=missing()
        if not todo: break
        if roundno>4: print("GIVEUP missing",todo,flush=True); sys.exit(2)
        groups=[b for b in buckets if any(x in todo for x in b)] if roundno==1 else [todo[j::WORKERS] for j in range(WORKERS)]
        groups=[g for g in groups if g]
        procs=[]
        for i,g in enumerate(groups):
            logp=LOGS/f"round{roundno}_w{i+1}.log"; log=logp.open("w",encoding="utf-8")
            p=subprocess.Popen([PY,str(Path(__file__)),"worker"]+g,stdout=log,stderr=subprocess.STDOUT,env=env)
            procs.append((i,p,log,g)); print("START round",roundno,"w",i+1,"pid",p.pid,"ids",g,"t",round(time.time()-t0,1),flush=True)
        for i,p,log,g in procs:
            rc=p.wait(); log.close(); print("EXIT round",roundno,"w",i+1,"rc",rc,"missing",missing(),"t",round(time.time()-t0,1),flush=True)
    print("ALL_DONE",len(ids),"elapsed",round(time.time()-t0,1),flush=True)
    # report actual durations
    for sid in ids:
        wav=RAW/(sid+".wav")
        try:
            import wave
            with wave.open(str(wav),"rb") as w:
                d=w.getnframes()/w.getframerate(); sr=w.getframerate()
            print(f"DUR {sid} new={d:.3f} target={dur[sid]:.3f} ratio={dur[sid]/d:.4f} sr={sr}",flush=True)
        except Exception as e: print("BAD",sid,e,flush=True)

if __name__=="__main__":
    if len(sys.argv)>=3 and sys.argv[1]=="worker": run_worker(sys.argv[2:])
    else: orchestrate()
