import hashlib
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

BASE = Path(r"<EP13_DIR>")
BIN_EXE = BASE / "02_assets" / "amafloat_bin_win_cuda" / "amafloat-run.exe"
CUDA_BIN = r"<CUDA_BIN>"

QWEN3_BF16 = BASE / "02_assets" / "models" / "Qwen3-8B-BF16"
QWEN3_AMAF = BASE / "02_assets" / "models" / "Qwen3-8B-AmaFloat-Local"
QWEN4_AMAF = Path(r"<NVME_TMP_MODELS>\Qwen4-35B-A3B-AmaFloat")
QWEN4_SSD = Path(r"<NVME_TMP_MODELS>\qwen4-35b-a3b.experts")

OUT_DIR = BASE / "02_assets" / "bench_results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PROMPT_8B = (
    "Explain clearly how bfloat16 floating-point numbers store sign, exponent, "
    "and mantissa bits, and why entropy coding can compress neural network weights losslessly."
)
PROMPT_Q4 = "Why is the sky blue? Answer in three concise paragraphs."


class WinResourceMonitor:
    def __init__(self):
        self.peak_vram_mib = 0
        self.base_ram_mib = self._read_ram_mib()
        self.peak_ram_mib = self.base_ram_mib
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)

    def _read_ram_mib(self) -> int:
        try:
            out = subprocess.check_output(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "$o=Get-CimInstance Win32_OperatingSystem; [int](($o.TotalVisibleMemorySize-$o.FreePhysicalMemory)/1024)",
                ],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).strip()
            return int(out)
        except Exception:
            return 0

    def _loop(self):
        tick = 0
        while not self._stop.is_set():
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=2,
                ).strip()
                val = int(out.splitlines()[0].strip())
                if val > self.peak_vram_mib:
                    self.peak_vram_mib = val
            except Exception:
                pass
            if tick % 4 == 0:
                ram = self._read_ram_mib()
                if ram > self.peak_ram_mib:
                    self.peak_ram_mib = ram
            tick += 1
            time.sleep(0.25)

    def start(self):
        self._t.start()

    def stop(self) -> tuple[int, int, int]:
        self._stop.set()
        self._t.join(timeout=2)
        return self.peak_vram_mib, self.peak_ram_mib, max(0, self.peak_ram_mib - self.base_ram_mib)


def run_live(cmd: list[str], extra_env: dict | None = None):
    env = os.environ.copy()
    env["PATH"] = f"{CUDA_BIN};{env.get('PATH', '')}"
    env["AMAFLOAT_HOME"] = str(BASE / "02_assets" / "amafloat_cache")
    if extra_env:
        env.update(extra_env)

    mon = WinResourceMonitor()
    mon.start()
    t0 = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    lines = []
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="", flush=True)
        lines.append(line)
    rc = proc.wait()
    dt = round(time.perf_counter() - t0, 2)
    peak_vram, peak_ram, ram_delta = mon.stop()
    return rc, "".join(lines), dt, peak_vram, peak_ram, ram_delta


def extract_output_text(raw: str) -> str:
    if "--- output ---" not in raw:
        return raw.strip()
    body = raw.split("--- output ---", 1)[1]
    # Remove trailing stats line (contains tok/s)
    lines = body.splitlines()
    while lines and (not lines[-1].strip() or "tok/s" in lines[-1] or "ms/tok" in lines[-1] or "draft" in lines[-1].lower()):
        lines.pop()
    return "\n".join(lines).strip()


def parse_stats(raw: str) -> dict:
    toks = re.findall(r"(\d+(?:\.\d+)?)\s*tok/s", raw)
    tok_s = float(toks[-1]) if toks else None
    m_diff = re.search(r"max\s*\|diff\|\s*([0-9.eE+-]+)", raw)
    m_acc = re.search(r"(\d+(?:\.\d+)?\s*%[^\n]*?(?:accept|draft)|(?:accept|draft)[^\n]*?\d+(?:\.\d+)?\s*%)", raw, re.I)
    return {
        "tok_s": tok_s,
        "all_tok_s": toks,
        "max_logit_diff": m_diff.group(1) if m_diff else None,
        "draft_accept_line": m_acc.group(1).strip() if m_acc else None,
    }


def main():
    if not BIN_EXE.exists():
        raise FileNotFoundError(f"Windows CUDA binary not found: {BIN_EXE}")

    print("=" * 78, flush=True)
    print("  EP13 AmaFloat v0.4.0 - Windows Native CUDA Final Benchmarks", flush=True)
    print("  [1] Qwen3-8B: BF16 vs --hz vs --bit-split (400 tokens greedy)", flush=True)
    print("  [2] Qwen4-35B-A3B (114GB): 22GB --expert-cache vs 4GB NVMe SSD Streaming", flush=True)
    print("=" * 78, flush=True)

    ref_logits = OUT_DIR / "win_cuda_qwen3_8b_ref_logits.bin"
    results = {"qwen3_8b_win_cuda": {}, "qwen4_35b_win_cuda": {}}

    # ---- PART 1: Qwen3-8B ----
    q8_runs = [
        (
            "bf16",
            "Win CUDA BF16 (Baseline)",
            [
                str(BIN_EXE), "--model", str(QWEN3_BF16),
                "--ctx", "2048", "--chat", "--max-tokens", "400", "--ignore-eos",
                "--dump-logits", str(ref_logits), "--prompt", PROMPT_8B,
            ],
        ),
        (
            "hz",
            "Win CUDA --hz (Lossless Huffman)",
            [
                str(BIN_EXE), "--model", str(QWEN3_BF16), "--weights", str(QWEN3_AMAF),
                "--hz", "--ctx", "2048", "--chat", "--max-tokens", "400", "--ignore-eos",
                "--ref-logits", str(ref_logits), "--prompt", PROMPT_8B,
            ],
        ),
        (
            "bitsplit",
            "Win CUDA --bit-split (v0.4.0 Half VRAM)",
            [
                str(BIN_EXE), "--model", str(QWEN3_BF16), "--weights", str(QWEN3_AMAF),
                "--bit-split", "--ctx", "2048", "--chat", "--max-tokens", "400", "--ignore-eos",
                "--ref-logits", str(ref_logits), "--prompt", PROMPT_8B,
            ],
        ),
    ]

    ref_8b_text = ""
    for key, label, cmd in q8_runs:
        print(f"\n>>> [Qwen3-8B / {key}] {label}", flush=True)
        rc, out, dt, peak_vram, peak_ram, ram_delta = run_live(cmd)
        log_p = OUT_DIR / f"win_cuda_qwen3_8b_{key}_raw.txt"
        log_p.write_text(out, encoding="utf-8")
        st = parse_stats(out)
        gen = extract_output_text(out)
        if key == "bf16":
            ref_8b_text = gen
        exact = (gen == ref_8b_text) if ref_8b_text else False
        results["qwen3_8b_win_cuda"][key] = {
            "label": label,
            "rc": rc,
            "elapsed_s": dt,
            "peak_vram_mib": peak_vram,
            "peak_host_ram_mib": peak_ram,
            "host_ram_delta_mib": ram_delta,
            "tok_s": st["tok_s"],
            "max_logit_diff": st["max_logit_diff"],
            "draft_accept_line": st["draft_accept_line"],
            "exact_match_vs_bf16": exact,
            "text_sha256": hashlib.sha256(gen.encode("utf-8")).hexdigest()[:16],
            "raw_log": str(log_p),
        }
        print(
            f"<<< [Qwen3-8B / {key}] rc={rc} | tok/s={st['tok_s']} | VRAM={peak_vram} MiB | "
            f"RAM+={ram_delta} MiB | exact={exact}",
            flush=True,
        )

    # ---- PART 2: Qwen4-35B-A3B ----
    q4_runs = [
        (
            "mode_a_22gb_expert_cache",
            "Qwen4-35B-A3B 22GB Practical (--hz --expert-cache, ctx=4096)",
            [
                str(BIN_EXE), "--model", str(QWEN4_AMAF), "--weights", str(QWEN4_AMAF),
                "--hz", "--expert-cache", "--ctx", "4096", "--chat",
                "--max-tokens", "128", "--ignore-eos", "--prompt", PROMPT_Q4,
            ],
            None,
        ),
        (
            "mode_b_4gb_nvme_ssd",
            "Qwen4-35B-A3B ~4GB Laptop Sim (NVMe SSD, RAM=8000, VRAM=400, ctx=1024)",
            [
                str(BIN_EXE), "--model", str(QWEN4_AMAF), "--weights", str(QWEN4_AMAF),
                "--hz", "--ctx", "1024", "--chat",
                "--max-tokens", "128", "--ignore-eos", "--prompt", PROMPT_Q4,
            ],
            {
                "AMAF_Q4_EMBED_HOST": "1",
                "AMAF_Q4_SSD": str(QWEN4_SSD),
                "AMAF_Q4_SSD_RAM": "8000",
                "AMAF_Q4_SSD_VRAM": "400",
            },
        ),
    ]

    ref_q4_text = ""
    for key, label, cmd, xenv in q4_runs:
        print(f"\n>>> [Qwen4-35B / {key}] {label}", flush=True)
        rc, out, dt, peak_vram, peak_ram, ram_delta = run_live(cmd, extra_env=xenv)
        log_p = OUT_DIR / f"win_cuda_qwen4_35b_{key}_raw.txt"
        log_p.write_text(out, encoding="utf-8")
        st = parse_stats(out)
        gen = extract_output_text(out)
        if key == "mode_a_22gb_expert_cache":
            ref_q4_text = gen
        exact = (gen == ref_q4_text) if ref_q4_text else False
        results["qwen4_35b_win_cuda"][key] = {
            "label": label,
            "rc": rc,
            "elapsed_s": dt,
            "peak_vram_mib": peak_vram,
            "peak_host_ram_mib": peak_ram,
            "host_ram_delta_mib": ram_delta,
            "tok_s": st["tok_s"],
            "exact_match_vs_mode_a": exact,
            "text_sha256": hashlib.sha256(gen.encode("utf-8")).hexdigest()[:16],
            "raw_log": str(log_p),
        }
        print(
            f"<<< [Qwen4-35B / {key}] rc={rc} | tok/s={st['tok_s']} | VRAM={peak_vram} MiB | "
            f"RAM+={ram_delta} MiB | exact={exact}",
            flush=True,
        )

    out_json = OUT_DIR / "bench_win_cuda_final.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 78, flush=True)
    print("  WINDOWS NATIVE CUDA FINAL SUMMARY", flush=True)
    for k, v in results["qwen3_8b_win_cuda"].items():
        print(f"  Qwen3-8B  [{k:<10}] rc={v['rc']} | tok/s={str(v['tok_s']):<6} | VRAM={v['peak_vram_mib']:>5} MiB | RAM+={v['host_ram_delta_mib']:>5} MiB | exact={v['exact_match_vs_bf16']}", flush=True)
    for k, v in results["qwen4_35b_win_cuda"].items():
        print(f"  Qwen4-35B [{k:<24}] rc={v['rc']} | tok/s={str(v['tok_s']):<6} | VRAM={v['peak_vram_mib']:>5} MiB | RAM+={v['host_ram_delta_mib']:>5} MiB | exact={v['exact_match_vs_mode_a']}", flush=True)
    print(f"  SAVED -> {out_json}", flush=True)
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
