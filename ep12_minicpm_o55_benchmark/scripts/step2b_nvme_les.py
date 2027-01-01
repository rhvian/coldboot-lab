#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP12 Step 2B: Copy MiniCPM-o 5.5 to WSL2 native NVMe ext4 (/tmp) and re-run LES 2.0 (FC OFF & ON)."""
from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path("/path/to/ep12_minicpm_o55")
BIN_DIR = ROOT / "02_assets" / "llama_omni_bin_linux"
SERVER_BIN = BIN_DIR / "llama-omni-server"
SRC_MODEL_DIR = ROOT / "02_assets" / "models" / "MiniCPM-o-5_5-gguf"
NVME_MODEL_DIR = Path("/tmp/ep12_minicpm_nvme")
UNITS = ROOT / "02_assets" / "fixtures" / "units"
OUT = ROOT / "02_assets" / "bench_results"
OUT.mkdir(parents=True, exist_ok=True)

PORT = 19096
BASE = f"http://127.0.0.1:{PORT}"
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def sample_mem() -> tuple[int, int]:
    vram = 0
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True, timeout=5,
        ).strip()
        vram = int(out.splitlines()[0].strip())
    except Exception:
        pass
    ram = 0
    try:
        info = {}
        for ln in Path("/proc/meminfo").read_text().splitlines():
            k, v = ln.split(":", 1)
            info[k.strip()] = int(v.strip().split()[0])
        ram = (info.get("MemTotal", 0) - info.get("MemAvailable", 0)) // 1024
    except Exception:
        pass
    return vram, ram


def post_json(path: str, payload: dict, timeout: int = 300) -> dict:
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with DIRECT.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def post_sse_decode(debug_dir: str, timeout: int = 180) -> dict:
    req = urllib.request.Request(
        f"{BASE}/v1/stream/decode",
        data=json.dumps({"stream": True, "debug_dir": debug_dir}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    ttft = None
    chunks, n_tok, is_listen, end_of_turn = [], 0, False, False
    with DIRECT.open(req, timeout=timeout) as r:
        for raw in r:
            ln = raw.decode("utf-8", errors="ignore").strip()
            if not ln.startswith("data:"):
                continue
            body = ln[5:].strip()
            if body == "[DONE]":
                break
            try:
                ev = json.loads(body)
            except Exception:
                continue
            if ttft is None:
                ttft = round((time.perf_counter() - t0) * 1000, 1)
            c = ev.get("content", "")
            if c:
                chunks.append(c)
                n_tok += 1
            if ev.get("is_listen"):
                is_listen = True
            if ev.get("end_of_turn"):
                end_of_turn = True
    return {
        "decode_s": round(time.perf_counter() - t0, 3),
        "ttft_ms": ttft,
        "tokens": n_tok,
        "is_listen": is_listen,
        "end_of_turn": end_of_turn,
        "text": "".join(chunks),
    }


def run_nvme_group(tag: str, model_gguf: Path, fc_mode: bool) -> dict:
    print("\n" + "=" * 78, flush=True)
    print(f"  NVME EXT4 GROUP: {tag} | fc_mode={fc_mode} | LES 2.0 (256 / 48)", flush=True)
    print("=" * 78, flush=True)

    out_dir = OUT / f"tts_{tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = OUT / f"server_{tag}.log"

    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = f"{BIN_DIR}:/usr/local/cuda-12.8/lib64:{env.get('LD_LIBRARY_PATH', '')}"
    env.update({
        "OMNI_TTS_RETRY_FIRST": "1",
        "OMNI_O5_EAGER_PCM": "1",
        "OMNI_O5_AUDIO_GRACE_MS": "120",
        "OMNI_O5_REQUIRE_PROMPT_CACHE": "1",
        "LLAMA_MOE_KEEP_DECODE": "1",
        "LLAMA_MOE_LOOKAHEAD_PREFETCH": "1",
        "LLAMA_MOE_LOOKAHEAD_PREFETCH_DEPTH": "8",
        "LLAMA_MOE_IO_THREADS": "8",
        "LLAMA_MOE_F_NOCACHE": "0",
    })

    cmd = [
        str(SERVER_BIN),
        "-m", str(model_gguf),
        "--moe-slot-bank", "256", "--moe-decode-window", "48",
        "-ngl", "99", "-c", "16384", "-b", "2048", "-ub", "512",
        "-t", "8", "--seed", "123",
        "--host", "127.0.0.1", "--port", str(PORT),
    ]

    res: dict = {"tag": tag, "storage": "WSL2_NVMe_ext4", "fc_mode": fc_mode, "status": "ok"}
    t_start = time.perf_counter()
    with open(log_path, "wb") as lf:
        proc = subprocess.Popen(cmd, env=env, stdout=lf, stderr=subprocess.STDOUT)

    peak_vram, peak_ram = 0, 0

    def track() -> tuple[int, int]:
        nonlocal peak_vram, peak_ram
        v, m = sample_mem()
        peak_vram = max(peak_vram, v)
        peak_ram = max(peak_ram, m)
        return v, m

    try:
        while time.perf_counter() - t_start < 180:
            if proc.poll() is not None:
                res["status"] = f"crashed_exit_{proc.returncode}"
                return res
            try:
                with DIRECT.open(f"{BASE}/health", timeout=3) as r:
                    if r.status == 200:
                        break
            except Exception:
                pass
            track()
            time.sleep(2)

        t_init = time.perf_counter()
        init_resp = post_json("/v1/stream/omni_init", {
            "media_type": 2, "duplex_mode": True, "use_tts": True, "fc_mode": fc_mode,
            "vision_backend": "", "vision_coreml_model_path": "", "output_dir": str(out_dir),
        }, timeout=360)
        init_s = round(time.perf_counter() - t_init, 2)
        v1, m1 = track()
        print(f"  [OMNI_INIT] ok={init_resp.get('success')} in {init_s}s | VRAM={v1} MiB | RAM={m1} MiB", flush=True)
        res["omni_init_s"] = init_s

        units_log = []
        for idx in range(1, 11):
            wav_p = str(UNITS / f"u{idx:02d}.wav")
            img_p = str(UNITS / ("frame_a.jpg" if idx <= 6 else "frame_b.jpg"))
            tu0 = time.perf_counter()
            post_json("/v1/stream/prefill", {"audio_path_prefix": wav_p, "img_path_prefix": img_p, "cnt": idx}, timeout=120)
            dec = post_sse_decode(str(out_dir), timeout=180)
            unit_total_s = round(time.perf_counter() - tu0, 3)
            vu, mu = track()
            units_log.append({
                "cnt": idx, "unit_total_s": unit_total_s, "decode_s": dec["decode_s"],
                "ttft_ms": dec["ttft_ms"], "tokens": dec["tokens"],
                "is_listen": dec["is_listen"], "vram_mib": vu, "ram_mib": mu, "text": dec["text"],
            })
            flag = "LISTEN" if dec["is_listen"] else f"SPEAK({dec['tokens']}tok)"
            print(f"  [UNIT {idx:02d}] TOTAL={unit_total_s:5.2f}s/1s | VRAM={vu:5d}MiB | {flag} | {dec['text'][:36]}", flush=True)

        totals = [u["unit_total_s"] for u in units_log]
        res["units"] = units_log
        res["peak_vram_mib"] = peak_vram
        res["peak_ram_mib"] = peak_ram
        res["median_sec_per_1s_input"] = round(statistics.median(totals), 3)
        res["mean_sec_per_1s_input"] = round(statistics.mean(totals), 3)
        res["tts_wavs_generated"] = len(list(out_dir.rglob("*.wav")))
        print(
            f"  >>> NVME SUMMARY [{tag}]: median={res['median_sec_per_1s_input']}s/1s (redline 1.25s) | "
            f"peak_VRAM={peak_vram} MiB | wavs={res['tts_wavs_generated']}",
            flush=True,
        )
        return res
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
        time.sleep(2)


def main() -> None:
    print("=" * 78, flush=True)
    print("  EP12 Step 2B: Copying 24.66 GB to WSL2 native NVMe ext4 (/tmp) ...", flush=True)
    print("=" * 78, flush=True)
    t0 = time.perf_counter()
    if NVME_MODEL_DIR.exists():
        shutil.rmtree(NVME_MODEL_DIR)
    shutil.copytree(SRC_MODEL_DIR, NVME_MODEL_DIR)
    print(f"  -> Copied to {NVME_MODEL_DIR} in {time.perf_counter()-t0:.1f}s", flush=True)

    dst = OUT / "bench_minicpm_o55_nvme.json"
    out_data: dict = {"gpu": "RTX 2080 Ti 22GB", "storage": "WSL2_NVMe_ext4", "groups": {}}
    try:
        gguf = NVME_MODEL_DIR / "LCO-MiniCPM-o-5_5-Q4_K_M.gguf"
        out_data["groups"]["B_nvme_les2_fc_off"] = run_nvme_group("B_nvme_les2_fc_off", gguf, fc_mode=False)
        dst.write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")

        out_data["groups"]["C_nvme_les2_fc_on"] = run_nvme_group("C_nvme_les2_fc_on", gguf, fc_mode=True)
        dst.write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        print("\nCleaning up temporary NVMe copy /tmp/ep12_minicpm_nvme ...", flush=True)
        shutil.rmtree(NVME_MODEL_DIR, ignore_errors=True)
        print(f"ALL STEP 2B NVME BENCHMARKS COMPLETE -> {dst}", flush=True)


if __name__ == "__main__":
    main()
