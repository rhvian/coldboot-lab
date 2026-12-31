# -*- coding: utf-8 -*-
"""Prepare EP11 TinyASR 16kHz mono float32 PCM audio fixtures and ground-truth reference."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"<EP11_ROOT>")
INBOX = ROOT / "00_inbox" / "tinyasr-test"
FIX = ROOT / "02_assets" / "fixtures"
FIX.mkdir(parents=True, exist_ok=True)

HOST_REF = Path(r"<CHANNEL_ASSETS>\host_voice_ref.wav")
EP10_WAV = Path(r"<EP10_ROOT>\03_audio\ep10_narration_master.wav")
EP10_TL = Path(r"<EP10_ROOT>\03_audio\timeline_report.json")


def to_raw(src: Path, dst: Path, limit_s: float | None = None) -> None:
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if limit_s is not None:
        cmd += ["-t", str(limit_s)]
    cmd += ["-i", str(src), "-ar", "16000", "-ac", "1", "-f", "f32le", str(dst)]
    subprocess.run(cmd, check=True)


# 1. Copy original inbox raw files
for fn in ("real6.raw", "tts60.raw"):
    shutil.copy2(INBOX / fn, FIX / fn)

# 2. Convert host_voice_ref.wav (real human voice)
if HOST_REF.exists():
    to_raw(HOST_REF, FIX / "host_ref.raw")

# 3. Convert EP10 IndexTTS-2 master (60s slice + full 363s)
if EP10_WAV.exists():
    to_raw(EP10_WAV, FIX / "ep10_indextts60.raw", limit_s=60.0)
    to_raw(EP10_WAV, FIX / "ep10_indextts_full.raw")

# 4. Extract exact ground-truth transcript for EP10 first 60s and full
if EP10_TL.exists():
    tl = json.loads(EP10_TL.read_text(encoding="utf-8"))["timeline"]
    gt_60 = "".join(x["sub_text"] for x in tl if float(x["end_s"]) <= 60.5)
    gt_full = "".join(x["sub_text"] for x in tl)
    (FIX / "ep10_gt_60s.txt").write_text(gt_60, encoding="utf-8")
    (FIX / "ep10_gt_full.txt").write_text(gt_full, encoding="utf-8")

for f in sorted(FIX.glob("*")):
    if f.suffix == ".raw":
        dur = f.stat().st_size / 4 / 16000.0
        print(f"FIXTURE: {f.name:24s} | {dur:6.2f}s | {f.stat().st_size/1e6:5.2f} MB")
    else:
        print(f"REF_TXT: {f.name:24s} | {len(f.read_text(encoding='utf-8'))} chars")
