# -*- coding: utf-8 -*-
"""V2 Human Cut narration: local Edge-TTS per beat, audited script."""
import asyncio, json, subprocess, sys, time
from pathlib import Path
import edge_tts

ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/"v2_segments.json").read_text(encoding="utf-8"))
OUT=ROOT/"audio_beats"; OUT.mkdir(exist_ok=True)
VOICE=DATA.get("voice","zh-CN-YunjianNeural"); RATE=DATA.get("rate","-4%")
DURS=ROOT/"v2_audio_durations.json"

def probe(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(p)],text=True).strip())

async def synth(b):
    p=OUT/(b["id"]+".mp3")
    if p.exists() and p.stat().st_size>2000:
        return probe(p)
    last=None
    for attempt in range(4):
        try:
            c=edge_tts.Communicate(b["tts"],VOICE,rate=RATE)
            await c.save(str(p))
            if p.exists() and p.stat().st_size>2000:
                return probe(p)
        except Exception as e:
            last=e; await asyncio.sleep(2+attempt*2)
    raise RuntimeError(f"{b['id']} failed: {last}")

async def main():
    t0=time.time(); rows=[]; total=0.0
    for b in DATA["beats"]:
        d=await synth(b); total+=d
        rows.append({"id":b["id"],"scene":b["scene"],"duration":round(d,4),"pause_after":b["pause_after"],"chars":len(b["tts"]),"chars_per_s":round(len(b["tts"])/d,2)})
        print(f"{b['id']} S{b['scene']} {d:6.2f}s  {len(b['tts'])}ch {len(b['tts'])/d:.2f}ch/s | {b['tts'][:28]}",flush=True)
    DURS.write_text(json.dumps({"voice":VOICE,"rate":RATE,"rows":rows,"total_voice_s":round(total,3)},ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"TTS_TOTAL voice={total:.2f}s elapsed={time.time()-t0:.1f}s",flush=True)

if __name__=="__main__": asyncio.run(main())
