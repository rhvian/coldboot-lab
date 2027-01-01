#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP12 Step 2: 22GB VRAM Showdown — Default Offload vs LES 2.0 on RTX 2080 Ti (WSL2 CUDA)."""
from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path("/path/to/ep12_minicpm_o55")
BIN_DIR = ROOT / "02_assets" / "llama_omni_bin_linux"
SERVER_BIN = BIN_DIR / "llama-omni-server"
MODEL_GGUF = ROOT / "02_assets" / "models" / "MiniCPM-o-5_5-gguf" / "LCO-MiniCPM-o-5_5-Q4_K_M.gguf"
UNITS = ROOT / "02_assets" / "fixtures" / "units"
OUT = ROOT / "02_assets" / "bench_results"
OUT.mkdir(parents=True, exist_ok=True)

PORT = 19095
BASE = f"http://127.0.0.1:{PORT}"
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def sample_mem() -> tuple[int, int]:
    """Return (gpu_vram_mib, host_ram_used_mib)."""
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
    chunks = []
    n_tok = 0
    is_listen = False
    end_of_turn = False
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
    dt = round(time.perf_counter() - t0, 3)
    return {
        "decode_s": dt,
        "ttft_ms": ttft,
        "tokens": n_tok,
        "is_listen": is_listen,
        "end_of_turn": end_of_turn,
        "text": "".join(chunks),
    }


def run_config(tag: str, extra_args: list[str], extra_env: dict[str, str], fc_mode: bool = False) -> dict:
    print("\n" + "=" * 78, flush=True)
    print(f"  GROUP: {tag} | fc_mode={fc_mode} | args={' '.join(extra_args)}", flush=True)
    print("=" * 78, flush=True)

    out_dir = OUT / f"tts_{tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = OUT / f"server_{tag}.log"

    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = f"{BIN_DIR}:/usr/local/cuda-12.8/lib64:{env.get('LD_LIBRARY_PATH', '')}"
    env.update(extra_env)

    cmd = [
        str(SERVER_BIN),
        "-m", str(MODEL_GGUF),
        "-ngl", "99", "-c", "16384", "-b", "2048", "-ub", "512",
        "-t", "8", "--seed", "123",
        "--host", "127.0.0.1", "--port", str(PORT),
    ] + extra_args

    res: dict = {"tag": tag, "fc_mode": fc_mode, "extra_args": extra_args, "status": "ok"}
    t_start = time.perf_counter()
    with open(log_path, "wb") as lf:
        proc = subprocess.Popen(cmd, env=env, stdout=lf, stderr=subprocess.STDOUT)

    peak_vram = 0
    peak_ram = 0

    def track() -> tuple[int, int]:
        nonlocal peak_vram, peak_ram
        v, m = sample_mem()
        peak_vram = max(peak_vram, v)
        peak_ram = max(peak_ram, m)
        return v, m

    try:
        # 1. Wait for /health
        ready = False
        while time.perf_counter() - t_start < 180:
            if proc.poll() is not None:
                res["status"] = f"crashed_exit_{proc.returncode}"
                print(f"  [ERROR] Server exited early with code {proc.returncode}! Check {log_path}", flush=True)
                return res
            try:
                with DIRECT.open(f"{BASE}/health", timeout=3) as r:
                    if r.status == 200:
                        ready = True
                        break
            except Exception:
                pass
            track()
            time.sleep(2)
        if not ready:
            res["status"] = "health_timeout"
            return res

        server_boot_s = round(time.perf_counter() - t_start, 2)
        v0, m0 = track()
        print(f"  [HEALTH] Server up in {server_boot_s}s | VRAM={v0} MiB | RAM={m0} MiB", flush=True)

        # 2. Call /v1/stream/omni_init (loads full omni stack + KV cache)
        t_init = time.perf_counter()
        init_payload = {
            "media_type": 2,
            "duplex_mode": True,
            "use_tts": True,
            "fc_mode": fc_mode,
            "vision_backend": "",
            "vision_coreml_model_path": "",
            "output_dir": str(out_dir),
        }
        init_resp = post_json("/v1/stream/omni_init", init_payload, timeout=360)
        init_s = round(time.perf_counter() - t_init, 2)
        v1, m1 = track()
        print(f"  [OMNI_INIT] ok={init_resp.get('success')} in {init_s}s | VRAM={v1} MiB | RAM={m1} MiB", flush=True)
        res["server_boot_s"] = server_boot_s
        res["omni_init_s"] = init_s
        res["init_vram_mib"] = v1
        res["init_ram_mib"] = m1

        # 3. Feed 10x 1.0s omni units (audio + image frame) and measure per-unit compute time
        units_log = []
        for idx in range(1, 11):
            wav_p = str(UNITS / f"u{idx:02d}.wav")
            img_p = str(UNITS / ("frame_a.jpg" if idx <= 6 else "frame_b.jpg"))
            tu0 = time.perf_counter()
            post_json("/v1/stream/prefill", {
                "audio_path_prefix": wav_p,
                "img_path_prefix": img_p,
                "cnt": idx,
            }, timeout=120)
            prefill_s = round(time.perf_counter() - tu0, 3)

            dec = post_sse_decode(str(out_dir), timeout=180)
            unit_total_s = round(time.perf_counter() - tu0, 3)
            vu, mu = track()
            row = {
                "cnt": idx,
                "prefill_s": prefill_s,
                "decode_s": dec["decode_s"],
                "unit_total_s": unit_total_s,
                "ttft_ms": dec["ttft_ms"],
                "tokens": dec["tokens"],
                "is_listen": dec["is_listen"],
                "end_of_turn": dec["end_of_turn"],
                "vram_mib": vu,
                "ram_mib": mu,
                "text": dec["text"],
            }
            units_log.append(row)
            status_flag = "LISTEN" if dec["is_listen"] else f"SPEAK({dec['tokens']}tok)"
            print(
                f"  [UNIT {idx:02d}] prefill={prefill_s:5.2f}s | decode={dec['decode_s']:5.2f}s | "
                f"TOTAL={unit_total_s:5.2f}s/1s | VRAM={vu:5d}MiB | {status_flag} | {dec['text'][:32]}",
                flush=True,
            )

        # 4. Measure /v1/stream/break latency
        tb0 = time.perf_counter()
        try:
            brk = post_json("/v1/stream/break", {}, timeout=30)
            brk_ms = round((time.perf_counter() - tb0) * 1000, 1)
            print(f"  [BREAK] interrupt latency = {brk_ms} ms | resp={brk}", flush=True)
            res["break_ms"] = brk_ms
        except Exception as e:
            print(f"  [BREAK] note: {e}", flush=True)

        totals = [u["unit_total_s"] for u in units_log]
        res["units"] = units_log
        res["peak_vram_mib"] = peak_vram
        res["peak_ram_mib"] = peak_ram
        res["median_sec_per_1s_input"] = round(statistics.median(totals), 3)
        res["mean_sec_per_1s_input"] = round(statistics.mean(totals), 3)
        res["tts_wavs_generated"] = len(list(out_dir.rglob("*.wav")))
        print(
            f"  >>> SUMMARY [{tag}]: median={res['median_sec_per_1s_input']}s/1s (redline 1.25s) | "
            f"peak_VRAM={peak_vram} MiB | peak_RAM={peak_ram} MiB | wavs={res['tts_wavs_generated']}",
            flush=True,
        )
        return res
    except Exception as e:
        res["status"] = f"error: {type(e).__name__}: {e}"
        print(f"  [ERROR] {tag}: {res['status']}", flush=True)
        return res
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
        time.sleep(3)


def main() -> None:
    if not MODEL_GGUF.exists():
        print(f"MISSING MODEL: {MODEL_GGUF}", flush=True)
        sys.exit(1)

    base_env = {
        "OMNI_TTS_RETRY_FIRST": "1",
        "OMNI_O5_EAGER_PCM": "1",
        "OMNI_O5_AUDIO_GRACE_MS": "120",
        "OMNI_O5_REQUIRE_PROMPT_CACHE": "1",
    }
    les_env = {
        **base_env,
        "LLAMA_MOE_KEEP_DECODE": "1",
        "LLAMA_MOE_LOOKAHEAD_PREFETCH": "1",
        "LLAMA_MOE_LOOKAHEAD_PREFETCH_DEPTH": "8",
        "LLAMA_MOE_IO_THREADS": "8",
        "LLAMA_MOE_F_NOCACHE": "0",
    }

    dst = OUT / "bench_minicpm_o55.json"
    all_res: dict = {"gpu": "RTX 2080 Ti 22GB", "ctx_size": 16384, "groups": {}}

    # Group A: Default offload (NO --moe-slot-bank)
    all_res["groups"]["A_default_offload"] = run_config("A_default_offload", [], base_env, fc_mode=False)
    dst.write_text(json.dumps(all_res, ensure_ascii=False, indent=2), encoding="utf-8")

    # Group B: LES 2.0 (--moe-slot-bank 256 --moe-decode-window 48, fc_mode=False)
    all_res["groups"]["B_les2_fc_off"] = run_config(
        "B_les2_fc_off", ["--moe-slot-bank", "256", "--moe-decode-window", "48"], les_env, fc_mode=False
    )
    dst.write_text(json.dumps(all_res, ensure_ascii=False, indent=2), encoding="utf-8")

    # Group C: LES 2.0 + FC tool-calling ON (contrast vs 1.25s redline!)
    all_res["groups"]["C_les2_fc_on"] = run_config(
        "C_les2_fc_on", ["--moe-slot-bank", "256", "--moe-decode-window", "48"], les_env, fc_mode=True
    )
    dst.write_text(json.dumps(all_res, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 78, flush=True)
    print(f"  ALL EP12 22GB BENCHMARKS COMPLETE -> {dst}", flush=True)
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
