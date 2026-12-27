# -*- coding: utf-8 -*-
"""Visible foreground runner for EP09 screen recording (Agent-Venus-35BA3B vs Qwen4-35B-A3B)."""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LLAMA_SERVER = ROOT / "llama_bin" / "llama-server.exe"
BENCH_SCRIPT = ROOT / "scripts" / "run_benchmark_ep09.py"
MODELS = ROOT / "models"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)

PORT = 18080
BASE_URL = f"http://127.0.0.1:{PORT}"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

RUNS = [
    ("venus35b", MODELS / "Agent-Venus-35BA3B-Q4_K_M.gguf"),
    ("qwen4_35b", MODELS / "Qwen4-35B-A3B-Q4_K_M.gguf"),
]


def wait_server(proc: subprocess.Popen, timeout_s: int = 360) -> float:
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        if proc.poll() is not None:
            raise RuntimeError(f"llama-server exited early with code {proc.returncode}")
        try:
            with OPENER.open(f"{BASE_URL}/health", timeout=3) as r:
                if r.status == 200:
                    data = json.loads(r.read().decode("utf-8", errors="ignore"))
                    if data.get("status") == "ok":
                        return round(time.time() - t0, 2)
        except Exception:
            pass
        elapsed = int(time.time() - t0)
        print(f"  ... loading GGUF into VRAM + RAM ({elapsed}s)", flush=True)
        time.sleep(5)
    raise TimeoutError("llama-server did not become healthy in time")


def gpu_vram_mib() -> str:
    try:
        return subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.total,utilization.gpu", "--format=csv,noheader"],
            text=True,
        ).strip()
    except Exception:
        return "N/A"


def run_one(tag: str, gguf: Path) -> None:
    log_path = OUT / f"server_{tag}.log"
    cmd = [
        str(LLAMA_SERVER),
        "-m", str(gguf),
        "--host", "127.0.0.1",
        "--port", str(PORT),
        "-ngl", "99",
        "--cpu-moe",
        "-c", "16384",
        "-fa", "on",
        "-t", "12",
    ]
    print(f"\n############################################################################", flush=True)
    print(f"  EP09 LIVE RUN: {tag} | {gguf.name} ({gguf.stat().st_size/1024**3:.2f} GB)", flush=True)
    print(f"  CMD: llama-server -ngl 99 --cpu-moe -c 16384 -fa on -t 12", flush=True)
    print(f"############################################################################", flush=True)
    with open(log_path, "wb") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
    try:
        load_s = wait_server(proc)
        vram = gpu_vram_mib()
        print(f"\n>>> READY [{tag}] | Load Time = {load_s}s | GPU = {vram}\n", flush=True)
        p = subprocess.run([sys.executable, str(BENCH_SCRIPT), tag, BASE_URL, gguf.stem], timeout=1800)
        if p.returncode == 0:
            bf = OUT / f"bench_{tag}.json"
            d = json.loads(bf.read_text(encoding="utf-8"))
            d["load_time_s"] = load_s
            d["vram_snapshot"] = vram
            d["gguf_size_gb"] = round(gguf.stat().st_size / 1024**3, 2)
            bf.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
        time.sleep(3)


if __name__ == "__main__":
    for tag, gguf in RUNS:
        run_one(tag, gguf)
    print("\n============================================================================", flush=True)
    print("  ALL LOCAL BENCHMARKS COMPLETE! Results saved in 02_assets/bench_results/", flush=True)
    print("============================================================================", flush=True)
