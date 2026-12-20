# -*- coding: utf-8 -*-
import json, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
# 1) segments metadata
segp=ROOT/"v2_segments.json"; seg=json.loads(segp.read_text(encoding="utf-8"))
seg["voice"]="CosyVoice2-0.5B zero-shot (established channel reference: channel_assets/host_voice_ref.wav)"
seg["rate"]="speed=1.10; per-beat pitch-preserving fit to audited windows (atempo 0.743-1.250)"
seg["voice_reference"]="channel_assets/host_voice_ref.wav (sha256 78547901db2c042824c27739e217fcad1fc88d542bedf816a1603202c73051be, 6.05s)"
seg["voice_engine"]=r"D:\AI\CosyVoice2-0.5B (py312 CPU), pretrained_models/CosyVoice2-0.5B, zero-shot"
seg["voice_note"]="v2 initial Edge-TTS draft rejected by user; restored established channel reference voice. sub_text unchanged from Gemini PASS V4."
segp.write_text(json.dumps(seg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
# 2) durations metadata
ret=json.loads((ROOT/"work"/"cosy_retime_report.json").read_text(encoding="utf-8")); rmap={r["id"]:r for r in ret}
oldp=ROOT/"v2_audio_durations.json"; old=json.loads(oldp.read_text(encoding="utf-8"))
rows=[]
for r in old["rows"]:
    sid=r["id"]; rr=rmap[sid]; fitted=rr["fitted_s"]
    rows.append({"id":sid,"scene":r["scene"],"raw_cosy_s":rr["raw_s"],"duration":fitted,"tempo":rr["tempo"],"pause_after":r["pause_after"],"chars":r["chars"],"chars_per_s":round(r["chars"]/fitted,2)})
new={"voice":seg["voice"],"rate":seg["rate"],"reference":seg["voice_reference"],"rows":rows,"total_raw_cosy_s":round(sum(r["raw_s"] for r in ret),3),"total_voice_s":round(sum(r["fitted_s"] for r in ret),3),"note":"Fitted durations equal audited beat windows; timeline/pause/visual timing unchanged."}
oldp.write_text(json.dumps(new,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("updated segments and durations; total raw",new["total_raw_cosy_s"],"fitted",new["total_voice_s"])
