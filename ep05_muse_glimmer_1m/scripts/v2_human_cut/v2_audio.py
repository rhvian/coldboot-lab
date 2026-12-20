# -*- coding: utf-8 -*-
"""Assemble audited beat narration on exact timeline and synthesize an original
low-key electronic pulse bed; duck under speech; export 48k stereo WAV."""
import json, math, subprocess, wave
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/"v2_segments.json").read_text(encoding="utf-8"))
TL=json.loads((ROOT/"work"/"timeline_raw.json").read_text(encoding="utf-8"))
TOTAL=TL["total"]; SR=48000
N=int(round(TOTAL*SR))
BEATDIR=ROOT/"audio_beats"
WORK=ROOT/"work"; WORK.mkdir(exist_ok=True)

def decode(path):
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-f","s16le","-ac","1","-ar",str(SR),"-"])
    return np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768.0

voice=np.zeros(N,dtype=np.float32)
for sc in TL["timeline"]:
    for b in sc["beats"]:
        a=decode(BEATDIR/(b["id"]+".mp3"))
        st=int(round(b["start"]*SR)); en=min(N,st+len(a))
        voice[st:en]+=a[:en-st]
print("voice raw peak",float(np.max(np.abs(voice))),"rms",float(np.sqrt(np.mean(voice**2))),flush=True)
# normalize voice conservatively to a clean speech level
vpeak=float(np.max(np.abs(voice)))
voice*=min(0.93/vpeak,3.0)
print("voice normalized peak",float(np.max(np.abs(voice))),"rms",float(np.sqrt(np.mean(voice**2))),flush=True)
# save narration only
def write_wav(path,stereo):
    x=np.clip(stereo,-1,1); ints=(x*32767.0).astype(np.int16)
    with wave.open(str(path),"wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(ints.tobytes())

write_wav(WORK/"narration_only.wav",np.stack([voice,voice],axis=1))

# ---------------- procedural original score ----------------
SRf=float(SR)
music=np.zeros((N,2),dtype=np.float32)
rng=np.random.default_rng(20261220)
BPM=96.0; beat=60.0/BPM; bar=4*beat; chord_len=2*bar  # each chord 5s
prog=[[50,57,62,65],[46,53,58,62],[41,48,53,57],[48,55,60,64]] # Dm, Bb, F, C
def midi(n): return 440.0*2**((n-69)/12.0)
# pads, one chord block at a time
idx=0; t0=0.0
while t0<TOTAL:
    dur=min(chord_len,TOTAL-t0); m=int(round(dur*SRf)); st=int(round(t0*SRf)); en=min(N,st+m)
    if en<=st: break
    tt=np.arange(en-st,dtype=np.float32)/SRf
    seg=np.zeros((en-st,2),dtype=np.float32)
    notes=prog[idx%len(prog)]
    for k,nn in enumerate(notes):
        f=midi(nn)
        # soft detuned voices with gentle harmonics
        for side,det in [(0,0.9985),(1,1.0015)]:
            ph=2*math.pi*f*det*tt + k*0.7
            w=np.sin(ph)+0.23*np.sin(2*ph+0.4)+0.08*np.sin(3*ph)
            seg[:,side]+=w.astype(np.float32)*(0.042 if k==0 else 0.028)
    # envelopes fade .6s in/out (except start handled)
    n=len(tt); fi=int(0.65*SRf); fo=int(0.85*SRf)
    env=np.ones(n,dtype=np.float32)
    if n>fi+10: env[:fi]=np.linspace(0,1,fi,dtype=np.float32)**1.5
    if n>fo+10: env[-fo:]=np.linspace(1,0,fo,dtype=np.float32)**1.2
    music[st:en]+=seg*env[:,None]
    t0+=dur; idx+=1
# sub bass / soft heartbeat on beat grid (2-beat pulse)
nbeats=int(TOTAL/beat)+1
for bi in range(nbeats):
    tb=bi*beat; st=int(round(tb*SRf))
    if st>=N: break
    # positive root/sub pulse every 2 beats; lower amplitude on alternate
    if bi%2==0:
        dur=0.9; m=int(dur*SRf); en=min(N,st+m); tt=np.arange(en-st,dtype=np.float32)/SRf
        f=midi(38 if (bi//8)%2==0 else 36)  # D2 / C2
        w=np.sin(2*math.pi*f*tt)*np.exp(-tt/0.32)*np.minimum(tt/0.02,1.0)
        music[st:en,0]+=w.astype(np.float32)*0.075; music[st:en,1]+=w.astype(np.float32)*0.075
    # soft kick heartbeat
    if bi%2==0:
        dur=0.35; m=int(dur*SRf); en=min(N,st+m); tt=np.arange(en-st,dtype=np.float32)/SRf
        # pitch drop 90 -> 45
        phase=2*math.pi*(45*tt+45*0.045*(1-np.exp(-tt/0.045)))
        w=np.sin(phase)*np.exp(-tt/0.11)*np.minimum(tt/0.004,1.0)
        music[st:en,0]+=w.astype(np.float32)*0.10; music[st:en,1]+=w.astype(np.float32)*0.10
# gentle arpeggio at eighth-note grid
eighth=beat/2
seqi=[0,2,1,3,2,1,3,2]
ne=int(TOTAL/eighth)+1
for k in range(ne):
    tk=k*eighth; st=int(round(tk*SRf))
    if st>=N: break
    ci=int(tk/chord_len)%len(prog); notes=prog[ci]
    mid='low' if k%8 in [0,7] else 'hi'
    # occasional rest to keep airy
    if k%16 in [5,11,14]: continue
    nn=notes[seqi[k%len(seqi)]]+12
    f=midi(nn)
    dur=0.55; m=int(dur*SRf); en=min(N,st+m); tt=np.arange(en-st,dtype=np.float32)/SRf
    w=(np.sin(2*math.pi*f*tt)+0.3*np.sin(4*math.pi*f*tt))*np.exp(-tt/0.16)*np.minimum(tt/0.008,1.0)
    amp=0.026 if k%2==0 else 0.017
    pan=0.25 if k%2==0 else 0.75
    music[st:en,0]+=w.astype(np.float32)*amp*(1-pan)*1.4
    music[st:en,1]+=w.astype(np.float32)*amp*pan*1.4
# high shimmer noise ticks at bar starts, quiet air-rise
for bi in range(0,int(TOTAL/bar)+1):
    st=int(round(bi*bar*SRf))
    if st>=N: break
    dur=0.22; m=int(dur*SRf); en=min(N,st+m); tt=np.arange(en-st,dtype=np.float32)/SRf
    nz=rng.standard_normal(en-st).astype(np.float32)
    # simple high-pass by differencing
    hp=np.diff(nz,prepend=nz[0])
    w=hp*np.exp(-tt/0.055)*np.minimum(tt/0.004,1.0)
    music[st:en,0]+=w*0.016; music[st:en,1]+=w*0.016
# global fades music in/out
fi=int(1.2*SRf); fo=int(3.0*SRf)
music[:fi]*=np.linspace(0,1,fi,dtype=np.float32)[:,None]
music[-fo:]*=np.linspace(1,0,fo,dtype=np.float32)[:,None]
print("music raw peak",float(np.max(np.abs(music))),"rms",float(np.sqrt(np.mean(music**2))),flush=True)
# ducking from voice smoothed RMS
win=int(0.26*SRf)
sq=voice.astype(np.float64)**2
cs=np.cumsum(np.concatenate([np.zeros(1),sq]))
rms=np.sqrt(np.maximum(0,(cs[win:]-cs[:-win])/win)/1.0)
# pad to length N
pad=np.concatenate([np.zeros(win//2),rms,np.zeros(N-win//2-len(rms))])[:N]
g=np.clip(pad/0.035,0,1)
g=np.convolve(g,np.ones(int(0.12*SRf))/int(0.12*SRf),mode='same')
duck=1.0-0.50*g
# target music bed relative to voice; adjust gain
v_rms=float(np.sqrt(np.mean(voice**2)))
m_rms=float(np.sqrt(np.mean(music**2)))
desired_m_under=0.17*v_rms  # music under speech ~ -15dB relative
mg=desired_m_under/max(m_rms,1e-6)
# during no speech duck~1, so music raises to 2x under target; fine
music*=mg
music*=duck[:,None]
print("music mixed peak",float(np.max(np.abs(music))), "bed rms",float(np.sqrt(np.mean(music**2))), "gain",mg,flush=True)
mix=np.stack([voice,voice],axis=1)+music
# safety soft clip / normalize if needed
peak=float(np.max(np.abs(mix)))
print("MIX peak",peak,"rms",float(np.sqrt(np.mean(mix**2))),flush=True)
if peak>0.985:
    mix*=0.985/peak
write_wav(WORK/"mix_full_48k_stereo.wav",mix)
write_wav(WORK/"music_bed_only.wav",music)
print("WROTE",WORK/"mix_full_48k_stereo.wav","seconds",N/SR,flush=True)
