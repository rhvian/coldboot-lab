# -*- coding: utf-8 -*-
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
TL=json.loads((ROOT/"work"/"timeline_raw.json").read_text(encoding="utf-8"))
EXP=ROOT/"export"; EXP.mkdir(exist_ok=True)
OUT=EXP/"EP05_MuseGlimmer_1M_HumanCut_v2_zh.srt"

def fmt(t):
    ms=int(round(t*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def clauses(text, maxlen=25):
    # split on Chinese sentence/clause punctuation outside parentheses
    frags=[]; cur=""; depth=0; i=0
    while i<len(text):
        ch=text[i]; cur+=ch
        if ch in "（(": depth+=1
        elif ch in "）)": depth=max(0,depth-1)
        if depth==0 and ch in "，。；：！？":
            frags.append(cur.strip()); cur=""
        i+=1
    if cur.strip(): frags.append(cur.strip())
    # merge short fragments without crossing sentence enders or max length
    merged=[]; strong="。！？"
    for f in frags:
        if merged and merged[-1][-1] not in strong and len(merged[-1])+len(f)<=maxlen:
            merged[-1]+=f
        else:
            merged.append(f)
    # handle long fragments without punctuation (rare) by splitting at comma/、 already done; leave intact for exact text
    return merged

cues=[]; idx=1
for sc in TL["timeline"]:
    for b in sc["beats"]:
        parts=clauses(b["sub"])
        total=sum(len(x) for x in parts)
        cur=b["start"]
        for j,part in enumerate(parts):
            dur=(b["end"]-b["start"])*(len(part)/total)
            # display: trim trailing clause punctuation only
            disp=part.strip().rstrip("，、；： ")
            if not disp: disp=part.strip()
            cues.append((cur,cur+dur,disp)); cur+=dur
lines=[]
for i,(a,b,tx) in enumerate(cues,1):
    lines.append(f"{i}\n{fmt(a)} --> {fmt(b)}\n{tx}\n")
OUT.write_text("\n".join(lines),encoding="utf-8")
print("cues",len(cues),"last_end",round(cues[-1][1],3),"file",OUT)
for i,(a,b,tx) in enumerate(cues[:12],1): print(i,f"{a:.2f}-{b:.2f}",tx)
print('...')
for i,(a,b,tx) in enumerate(cues[-6:],len(cues)-5): print(i,f"{a:.2f}-{b:.2f}",tx)
