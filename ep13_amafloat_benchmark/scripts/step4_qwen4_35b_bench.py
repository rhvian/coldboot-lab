import hashlib
import json
import re
import subprocess
import threading
import time
from pathlib import Path

BASE = Path(r"<EP13_DIR>")
BIN_WSL = "<EP13_DIR_WSL>/02_assets/amafloat_bin_linux"
MODEL_WSL = "<NVME_TMP_MODELS_WSL>/Qwen4-35B-A3B-AmaFloat"
SSD_FILE_WSL = "<NVME_TMP_MODELS_WSL>/qwen4-35b-a3b.experts"
OUT_DIR = BASE / "02_assets" / "bench_results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PROMPT = "Why is the sky blue? Answer in three concise paragraphs."


class ResourceMonitor:
    def __init__(self):
        self.peak_vram_mib = 0
        self.base_ram_mib = self._read_ram_mib()
        self.peak_ram_mib = self.base_ram_mib
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)

    def _read_ram_mib(self) -> int:
        try:
            out = subprocess.check_output(
                ["wsl", "-d", "<WSL_DISTRO>", "--", "free", "-m"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=2,
            )
            mem_line = [ln for ln in out.splitlines() if ln.startswith("Mem:")][0]
            return int(mem_line.split()[2])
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


def run_wsl_live(bash_cmd: str):
    mon = ResourceMonitor()
    mon.start()
    t0 = time.perf_counter()
    proc = subprocess.Popen(
        ["wsl", "-d", "<WSL_DISTRO>", "--", "bash", "-lc", bash_cmd],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    lines = []
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="", flush=True)
        lines.append(line)
    rc = proc.wait()
    dt = time.perf_counter() - t0
    peak_vram, peak_ram, ram_delta = mon.stop()
    return rc, "".join(lines), round(dt, 2), peak_vram, peak_ram, ram_delta


def parse_tok_s(out: str):
    ms = re.findall(r"(\d+(?:\.\d+)?)\s*tok/s", out)
    return float(ms[-1]) if ms else None


def main():
    print("=" * 78, flush=True)
    print("  EP13 AmaFloat v0.4.0 - Step 4: Qwen4-35B-A3B (114GB BF16 / 76.3GB .amaf)", flush=True)
    print("  Mode A: 2080 Ti 22GB --hz --expert-cache (Practical 22GB VRAM Budget)", flush=True)
    print("  Mode B: 4GB GPU + 8GB RAM NVMe SSD Streaming Budget (Author Laptop Config)", flush=True)
    print("=" * 78, flush=True)

    runs = [
        (
            "mode_a_22gb_practical",
            "2080 Ti 22GB --hz --expert-cache (ctx=4096)",
            f"{BIN_WSL}/amafloat-run --model '{MODEL_WSL}' --weights '{MODEL_WSL}' "
            f"--hz --expert-cache --ctx 4096 --chat --max-tokens 128 --ignore-eos --prompt \"{PROMPT}\"",
        ),
        (
            "mode_b_4gb_nvme_budget",
            "~4GB VRAM Budget (AMAF_Q4_SSD_RAM=8000, VRAM=400, NVMe C:, ctx=1024)",
            f"AMAF_Q4_EMBED_HOST=1 AMAF_Q4_SSD='{SSD_FILE_WSL}' AMAF_Q4_SSD_RAM=8000 AMAF_Q4_SSD_VRAM=400 "
            f"{BIN_WSL}/amafloat-run --model '{MODEL_WSL}' --weights '{MODEL_WSL}' "
            f"--hz --ctx 1024 --chat --max-tokens 128 --ignore-eos --prompt \"{PROMPT}\"",
        ),
    ]

    summary = {"prompt": PROMPT, "max_tokens": 128}
    for key, label, cmd in runs:
        print(f"\n>>> [{key}] {label}", flush=True)
        rc, out, elapsed_s, peak_vram, peak_ram, ram_delta = run_wsl_live(cmd)
        tok_s = parse_tok_s(out)
        log_path = OUT_DIR / f"qwen4_35b_{key}_raw.txt"
        log_path.write_text(out, encoding="utf-8")
        summary[key] = {
            "label": label,
            "rc": rc,
            "elapsed_s": elapsed_s,
            "peak_vram_mib": peak_vram,
            "peak_host_ram_mib": peak_ram,
            "host_ram_delta_mib": ram_delta,
            "tok_s": tok_s,
            "output_sha256": hashlib.sha256(out.encode("utf-8")).hexdigest()[:16],
            "raw_log": str(log_path),
        }
        print(
            f"<<< [{key}] rc={rc} | tok/s={tok_s} | VRAM={peak_vram} MiB | RAM+={ram_delta} MiB | elapsed={elapsed_s}s",
            flush=True,
        )

    out_json = OUT_DIR / "bench_qwen4_35b.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + "=" * 78, flush=True)
    print(f"  STEP 4 COMPLETE -> {out_json}", flush=True)
    print("  REMINDER: Run 05_清理C盘临时模型.bat now to reclaim ~120 GB on C:!", flush=True)
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
