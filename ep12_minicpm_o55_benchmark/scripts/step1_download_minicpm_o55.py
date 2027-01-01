# -*- coding: utf-8 -*-
"""EP12 Step 1: 8-thread ModelScope downloader for MiniCPM-o 5.5 LCO Q4_K_M full stack (24.66 GB)."""
from __future__ import annotations

import concurrent.futures
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(r"<WORKSPACE>")
MODEL_DIR = ROOT / "02_assets" / "models" / "MiniCPM-o-5_5-gguf"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = "https://modelscope.cn/models/OpenBMB/MiniCPM-o-5_5-gguf/resolve/master"
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
THREADS = 8
CHUNK_MB = 16

FILES = [
    "audio/MiniCPM-o-5_5-audio-F16.gguf",
    "vision/MiniCPM-o-5_5-vision-F16.gguf",
    "tts/MiniCPM-o-5_5-tts-F16.gguf",
    "tts/MiniCPM-o-5_5-projector-F16.gguf",
    "token2wav-gguf/encoder.gguf",
    "token2wav-gguf/flow_matching.gguf",
    "token2wav-gguf/flow_extra.gguf",
    "token2wav-gguf/causal_hift.gguf",
    "token2wav-gguf/prompt_cache.gguf",
    "LCO-MiniCPM-o-5_5-Q4_K_M.gguf",
]


def head_size(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "coldboot-lab/1.0"})
    with DIRECT.open(req, timeout=30) as r:
        return int(r.headers.get("Content-Length", "0"))


def download_range(url: str, start: int, end: int) -> bytes:
    for attempt in range(6):
        try:
            req = urllib.request.Request(
                url,
                headers={"Range": f"bytes={start}-{end}", "User-Agent": "coldboot-lab/1.0"},
            )
            with DIRECT.open(req, timeout=60) as r:
                data = r.read()
            if len(data) == (end - start + 1):
                return data
        except Exception as e:
            if attempt == 5:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Range download failed: {start}-{end}")


def download_file(rel: str) -> None:
    url = f"{BASE_URL}/{rel}"
    dst = MODEL_DIR / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    total = head_size(url)
    if dst.exists() and dst.stat().st_size == total and total > 0:
        print(f"  [SKIP] {rel} ({total/1e9:.2f} GB already complete)", flush=True)
        return

    print(f"\n>>> DOWNLOADING {rel} ({total/1e9:.3f} GB) from ModelScope ({THREADS} threads) ...", flush=True)
    part = dst.with_suffix(dst.suffix + ".part")
    chunk_bytes = CHUNK_MB * 1024 * 1024

    if total <= chunk_bytes:
        t0 = time.perf_counter()
        req = urllib.request.Request(url, headers={"User-Agent": "coldboot-lab/1.0"})
        with DIRECT.open(req, timeout=120) as r:
            data = r.read()
        part.write_bytes(data)
        part.replace(dst)
        dt = max(0.01, time.perf_counter() - t0)
        print(f"  [DONE] {rel} | {len(data)/1e6:.1f} MB in {dt:.1f}s ({len(data)/1e6/dt:.1f} MB/s)", flush=True)
        return

    ranges = [(s, min(total - 1, s + chunk_bytes - 1)) for s in range(0, total, chunk_bytes)]
    # Pre-allocate file
    with open(part, "wb") as f:
        f.truncate(total)

    done_bytes = 0
    t0 = time.perf_counter()
    last_print = 0.0

    with open(part, "r+b") as fp, concurrent.futures.ThreadPoolExecutor(max_workers=THREADS) as ex:
        futs = {ex.submit(download_range, url, s, e): (s, e) for s, e in ranges}
        for fut in concurrent.futures.as_completed(futs):
            s, e = futs[fut]
            buf = fut.result()
            fp.seek(s)
            fp.write(buf)
            done_bytes += len(buf)
            now = time.perf_counter()
            if now - last_print >= 1.5 or done_bytes == total:
                spd = done_bytes / 1e6 / max(0.01, now - t0)
                pct = done_bytes * 100.0 / total
                eta = (total - done_bytes) / 1e6 / max(0.1, spd)
                warn = "  [WARN <10MB/s]" if (now - t0 > 15 and spd < 10.0) else ""
                print(
                    f"  {rel:34s} | {pct:5.1f}% | {done_bytes/1e9:5.2f}/{total/1e9:5.2f} GB | {spd:5.1f} MB/s | ETA {eta:4.0f}s{warn}",
                    flush=True,
                )
                last_print = now

    part.replace(dst)
    dt = max(0.01, time.perf_counter() - t0)
    print(f"  [DONE] {rel} | {total/1e9:.2f} GB in {dt:.1f}s (avg {total/1e6/dt:.1f} MB/s)", flush=True)


def main() -> None:
    print("=" * 78, flush=True)
    print("  EP12 Step 1: MiniCPM-o 5.5 LCO Full-Stack Download (ModelScope 8T)", flush=True)
    print(f"  Target: {MODEL_DIR}", flush=True)
    print("=" * 78, flush=True)
    t_all = time.perf_counter()
    for rel in FILES:
        download_file(rel)
    tot_gb = sum((MODEL_DIR / rel).stat().st_size for rel in FILES) / 1e9
    print("\n" + "=" * 78, flush=True)
    print(f"  ALL 10 FILES READY | Total = {tot_gb:.2f} GB in {time.perf_counter()-t_all:.1f}s", flush=True)
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
