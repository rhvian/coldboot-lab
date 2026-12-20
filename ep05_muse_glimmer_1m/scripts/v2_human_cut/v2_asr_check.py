# -*- coding: utf-8 -*-
import os,sys,json,time
from pathlib import Path
from faster_whisper import WhisperModel
ROOT=Path(__file__).resolve().parent
MODELS=ROOT.parent.parent/"hearing_commentary"/"vendor"/"whisper_models"
snap=MODELS/"models--Systran--faster-whisper-small"/"snapshots"/"536b0662742c02347bc0e980a01041f333bce120"
wav=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"work"/"narration_only.wav"
outp=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/"work"/"asr_cosy.json"
model=WhisperModel(str(snap),device="cpu",compute_type="int8")
t0=time.time()
segs,info=model.transcribe(str(wav),language="zh",beam_size=5,vad_filter=True,condition_on_previous_text=True)
out={"file":str(wav),"language":info.language,"language_probability":info.language_probability,"duration":info.duration,"elapsed_s":0,"segments":[]}
for s in segs:
    out["segments"].append({"start":round(s.start,2),"end":round(s.end,2),"text":s.text})
out["elapsed_s"]=round(time.time()-t0,1)
outp.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("ASR_DONE",len(out["segments"]),out["elapsed_s"],flush=True)
