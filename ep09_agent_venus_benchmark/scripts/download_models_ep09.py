# -*- coding: utf-8 -*-
"""Resumable multi-threaded direct downloader (no proxy) for EP09 GGUF models on G:."""
from __future__ import annotations

import concurrent.futures
import json
import os
import threading
import time
import urllib.request
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

TARGETS = [
    (
        "Agent-Venus-35BA3B-Q4_K_M.gguf",
        "https://hf-mirror.com/bartowski/Agent-Venus-35BA3B-GGUF/resolve/main/Agent-Venus-35BA3B-Q4_K_M.gguf",
    ),
    (
        "Qwen4-35B-A3B-Q4_K_M.gguf",
        "https://hf-mirror.com/bartowski/Qwen4-35B-A3B-GGUF/resolve/main/Qwen4-35B-A3B-Q4_K_M.gguf",
    ),
]

CHUNK_SIZE = 16 * 1024 * 1024  # 16 MiB chunks
WORKERS = 8
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def head_size(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "curl/8.0"})
    with OPENER.open(req, timeout=20) as r:
        return int(r.headers["Content-Length"])


def download_file(name: str, url: str) -> None:
    final_path = MODELS_DIR / name
    part_path = MODELS_DIR / f"{name}.part"
    state_path = MODELS_DIR / f"{name}.state.json"

    total = head_size(url)
    if final_path.exists() and final_path.stat().st_size == total:
        print(f"ALREADY_DONE {name} ({total / 1024**3:.2f} GB)", flush=True)
        return

    num_chunks = (total + CHUNK_SIZE - 1) // CHUNK_SIZE
    done_set: set[int] = set()
    if state_path.exists() and part_path.exists() and part_path.stat().st_size == total:
        done_set = set(json.loads(state_path.read_text(encoding="utf-8")).get("done", []))
    else:
        with open(part_path, "wb") as f:
            f.truncate(total)
        state_path.write_text(json.dumps({"total": total, "done": []}), encoding="utf-8")

    pending = [i for i in range(num_chunks) if i not in done_set]
    print(
        f"START {name} | size={total/1024**3:.2f} GB | chunks={num_chunks} | resume_done={len(done_set)} | pending={len(pending)} | workers={WORKERS}",
        flush=True,
    )

    lock = threading.Lock()
    bytes_dl = 0
    t0 = time.time()
    last_log = t0

    def fetch_chunk(idx: int) -> None:
        nonlocal bytes_dl, last_log
        s = idx * CHUNK_SIZE
        e = min(total - 1, s + CHUNK_SIZE - 1)
        expected = e - s + 1
        for attempt in range(8):
            try:
                req = urllib.request.Request(
                    url, headers={"Range": f"bytes={s}-{e}", "User-Agent": "curl/8.0"}
                )
                with OPENER.open(req, timeout=45) as r:
                    data = r.read()
                if len(data) != expected:
                    raise IOError(f"short read {len(data)} != {expected}")
                with lock:
                    with open(part_path, "r+b") as f:
                        f.seek(s)
                        f.write(data)
                    done_set.add(idx)
                    bytes_dl += expected
                    now = time.time()
                    if len(done_set) % 8 == 0 or now - last_log >= 20 or len(done_set) == num_chunks:
                        state_path.write_text(
                            json.dumps({"total": total, "done": sorted(done_set)}), encoding="utf-8"
                        )
                        spd = bytes_dl / 1024**2 / max(0.1, now - t0)
                        pct = len(done_set) * 100.0 / num_chunks
                        rem_mb = (num_chunks - len(done_set)) * CHUNK_SIZE / 1024**2
                        eta_m = (rem_mb / max(0.1, spd)) / 60.0
                        print(
                            f"  [{name}] {pct:5.1f}% ({len(done_set)}/{num_chunks}) | {spd:5.1f} MB/s | ETA {eta_m:4.1f} min",
                            flush=True,
                        )
                        last_log = now
                return
            except Exception as ex:
                wait = min(15, 2 ** attempt)
                if attempt >= 5:
                    print(f"  WARN chunk {idx} attempt {attempt+1}: {ex}", flush=True)
                time.sleep(wait)
        raise RuntimeError(f"Failed chunk {idx} after 8 attempts")

    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(fetch_chunk, i) for i in pending]
        for fut in concurrent.futures.as_completed(futs):
            fut.result()

    assert len(done_set) == num_chunks
    os.replace(part_path, final_path)
    if state_path.exists():
        state_path.unlink()
    dt = time.time() - t0
    print(
        f"DONE {name} | size={total/1024**3:.2f} GB | wall={dt/60:.1f} min | avg={bytes_dl/1024**2/max(1,dt):.1f} MB/s",
        flush=True,
    )


if __name__ == "__main__":
    for name, url in TARGETS:
        download_file(name, url)
    print("ALL_MODELS_DOWNLOADED", flush=True)
