import hashlib
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

BASE = Path(r"<EP13_DIR>")
MODEL_WIN = BASE / "02_assets" / "models" / "Qwen3-8B-BF16"
MODEL_WSL = "<EP13_DIR_WSL>/02_assets/models/Qwen3-8B-BF16"
AMAF_WIN = BASE / "02_assets" / "models" / "Qwen3-8B-AmaFloat-Local"
AMAF_WSL = "<EP13_DIR_WSL>/02_assets/models/Qwen3-8B-AmaFloat-Local"
BIN_WSL = "<EP13_DIR_WSL>/02_assets/amafloat_bin_linux"
BIN_WIN = BASE / "02_assets" / "amafloat_bin_win"
OUT_DIR = BASE / "02_assets" / "bench_results"
OUT_DIR.mkdir(parents=True, exist_ok=True)
AMAF_WIN.mkdir(parents=True, exist_ok=True)

PROMPT = (
    "Explain clearly how bfloat16 floating-point numbers store sign, exponent, "
    "and mantissa bits, and why entropy coding can compress neural network weights losslessly."
)
FIXED_PARAMS = {
    "model": "Qwen/Qwen3-8B (BF16 local safetensors)",
    "ctx": 2048,
    "chat": True,
    "max_tokens": 400,
    "ignore_eos": True,
    "decoding": "greedy (temperature=0)",
    "prompt": PROMPT,
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


class ResourceMonitor:
    """Polls GPU VRAM (nvidia-smi) and Host RAM used delta (WSL / Windows)."""

    def __init__(self, is_wsl: bool):
        self.is_wsl = is_wsl
        self.peak_vram_mib = 0
        self.base_ram_mib = self._read_ram_mib()
        self.peak_ram_mib = self.base_ram_mib
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)

    def _read_ram_mib(self) -> int:
        try:
            if self.is_wsl:
                out = subprocess.check_output(
                    ["wsl", "-d", "<WSL_DISTRO>", "--", "free", "-m"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=2,
                )
                mem_line = [ln for ln in out.splitlines() if ln.startswith("Mem:")][0]
                return int(mem_line.split()[2])
            else:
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
        delta = max(0, self.peak_ram_mib - self.base_ram_mib)
        return self.peak_vram_mib, self.peak_ram_mib, delta


def run_cmd_live(cmd: list[str], is_wsl: bool, env: dict | None = None):
    mon = ResourceMonitor(is_wsl=is_wsl)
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
    dt = time.perf_counter() - t0
    peak_vram, peak_ram, ram_delta = mon.stop()
    return rc, "".join(lines), round(dt, 2), peak_vram, peak_ram, ram_delta


def parse_metrics(output: str) -> dict:
    tok_s = None
    # Match decode speed (often last tok/s line)
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*tok/s", output)
    if matches:
        tok_s = float(matches[-1])
    max_diff = None
    m2 = re.search(r"(?:max\|diff\||max_diff|max abs diff|max diff)[^\d]*(\d+(?:\.\d+)?(?:e[+-]?\d+)?)", output, re.I)
    if m2:
        max_diff = m2.group(1)
    draft_acc = None
    m3 = re.search(r"(?:accept(?:ed|ance)?|draft)[^\n%]*?(\d+(?:\.\d+)?\s*%)", output, re.I)
    if m3:
        draft_acc = m3.group(1)
    return {"tok_s": tok_s, "all_tok_s": matches, "logit_diff_raw": max_diff, "draft_accept_raw": draft_acc}


def extract_generated_text(raw_output: str) -> str:
    """Strip engine diagnostic/progress lines to isolate generated answer text."""
    lines = []
    for ln in raw_output.splitlines():
        s = ln.strip()
        if any(
            s.startswith(p)
            for p in (
                "[",
                "Loaded",
                "Model:",
                "Backend:",
                "VRAM:",
                "Prefill:",
                "Decode:",
                "bit-split",
                "ref-logits",
                "dump-logits",
                "WARNING:",
            )
        ):
            continue
        if re.search(r"\btok/s\b|\bMiB\b|\bms/tok\b", s):
            continue
        lines.append(ln)
    return "\n".join(lines).strip()


def compare_texts(ref: str, cand: str) -> dict:
    exact = ref == cand
    first_diff = -1
    if not exact:
        for i, (a, b) in enumerate(zip(ref, cand)):
            if a != b:
                first_diff = i
                break
        if first_diff == -1:
            first_diff = min(len(ref), len(cand))
    return {
        "exact_match": exact,
        "ref_len": len(ref),
        "cand_len": len(cand),
        "first_diff_char": first_diff,
        "ref_sha256": hashlib.sha256(ref.encode("utf-8")).hexdigest()[:16],
        "cand_sha256": hashlib.sha256(cand.encode("utf-8")).hexdigest()[:16],
    }


def part_a_compress_and_sha256() -> dict:
    print("=" * 78, flush=True)
    print("  PART A: Full Qwen3-8B BF16 -> .amaf Compression & Shard-1 SHA-256 Roundtrip", flush=True)
    print("=" * 78, flush=True)
    shards = sorted(MODEL_WIN.glob("*.safetensors"))
    if not shards:
        raise FileNotFoundError(f"No .safetensors found in {MODEL_WIN}")

    total_orig = 0
    total_amaf = 0
    shard_stats = []
    t_all0 = time.perf_counter()

    for idx, shard in enumerate(shards, 1):
        shard_wsl = f"{MODEL_WSL}/{shard.name}"
        amaf_win = AMAF_WIN / f"{shard.stem}.amaf"
        amaf_wsl = f"{AMAF_WSL}/{shard.stem}.amaf"
        orig_sz = shard.stat().st_size
        total_orig += orig_sz
        print(f"\n>>> [{idx}/{len(shards)}] Compressing {shard.name} ({orig_sz / 1e9:.3f} GB) ...", flush=True)
        rc, _, dt, _, _, _ = run_cmd_live(
            ["wsl", "-d", "<WSL_DISTRO>", "--", "bash", "-lc", f"{BIN_WSL}/amafloat compress '{shard_wsl}' '{amaf_wsl}'"],
            is_wsl=True,
        )
        if rc != 0:
            raise RuntimeError(f"amafloat compress failed on {shard.name} (rc={rc})")
        amaf_sz = amaf_win.stat().st_size
        total_amaf += amaf_sz
        ratio = round(amaf_sz / orig_sz * 100.0, 2)
        print(f"    -> {amaf_sz / 1e9:.3f} GB ({ratio}%) in {dt}s", flush=True)
        shard_stats.append(
            {"name": shard.name, "orig_bytes": orig_sz, "amaf_bytes": amaf_sz, "ratio_pct": ratio, "compress_s": dt}
        )

    total_comp_s = round(time.perf_counter() - t_all0, 2)
    total_ratio = round(total_amaf / total_orig * 100.0, 2)
    print(
        f"\n>>> FULL MODEL SIZE: {total_orig / 1e9:.3f} GB -> {total_amaf / 1e9:.3f} GB "
        f"({total_ratio}% of BF16, official ref: 16.382 -> 11.088 GB / 67.68%) in {total_comp_s}s",
        flush=True,
    )

    # Roundtrip SHA-256 verification on Shard 1
    s0 = shards[0]
    amaf0_wsl = f"{AMAF_WSL}/{s0.stem}.amaf"
    restored_win = OUT_DIR / f"{s0.stem}.restored.safetensors"
    restored_wsl = f"<EP13_DIR_WSL>/02_assets/bench_results/{s0.stem}.restored.safetensors"

    print(f"\n>>> SHA-256 Roundtrip Check on {s0.name} ...", flush=True)
    orig_sha = sha256_file(s0)
    print(f"    Original SHA-256 : {orig_sha}", flush=True)
    rc2, _, decomp_s, _, _, _ = run_cmd_live(
        ["wsl", "-d", "<WSL_DISTRO>", "--", "bash", "-lc", f"{BIN_WSL}/amafloat decompress '{amaf0_wsl}' '{restored_wsl}'"],
        is_wsl=True,
    )
    if rc2 != 0:
        raise RuntimeError(f"amafloat decompress failed (rc={rc2})")
    restored_sha = sha256_file(restored_win)
    match = orig_sha == restored_sha
    print(f"    Restored SHA-256 : {restored_sha}", flush=True)
    print(f"    SHA-256 MATCH    : {match} (decompress {decomp_s}s)", flush=True)

    restored_win.unlink(missing_ok=True)
    return {
        "total_orig_gb": round(total_orig / 1e9, 3),
        "total_amaf_gb": round(total_amaf / 1e9, 3),
        "total_ratio_pct": total_ratio,
        "total_compress_s": total_comp_s,
        "shards": shard_stats,
        "roundtrip_shard": s0.name,
        "orig_sha256": orig_sha,
        "restored_sha256": restored_sha,
        "sha256_match": match,
        "decompress_s": decomp_s,
    }


def part_b_5way_8b() -> dict:
    print("\n" + "=" * 78, flush=True)
    print("  PART B: Qwen3-8B 5-Way Benchmark (CUDA x3 + Windows Vulkan x2, 400 Tokens Greedy)", flush=True)
    print("=" * 78, flush=True)

    ref_logits_wsl = "<EP13_DIR_WSL>/02_assets/bench_results/qwen3_8b_bf16_ref_logits.bin"
    env_win = os.environ.copy()
    env_win["AMAFLOAT_HOME"] = str(BASE / "02_assets" / "amafloat_cache")

    runs = [
        (
            "cuda_bf16",
            "WSL2 CUDA BF16 (Baseline)",
            True,
            [
                "wsl", "-d", "<WSL_DISTRO>", "--", "bash", "-lc",
                f"{BIN_WSL}/amafloat-run --model '{MODEL_WSL}' --ctx 2048 --chat "
                f"--max-tokens 400 --ignore-eos --dump-logits '{ref_logits_wsl}' "
                f"--prompt \"{PROMPT}\"",
            ],
            None,
        ),
        (
            "cuda_hz",
            "WSL2 CUDA --hz (Lossless Huffman in VRAM)",
            True,
            [
                "wsl", "-d", "<WSL_DISTRO>", "--", "bash", "-lc",
                f"{BIN_WSL}/amafloat-run --model '{MODEL_WSL}' --weights '{AMAF_WSL}' --hz --ctx 2048 --chat "
                f"--max-tokens 400 --ignore-eos --ref-logits '{ref_logits_wsl}' "
                f"--prompt \"{PROMPT}\"",
            ],
            None,
        ),
        (
            "cuda_bitsplit",
            "WSL2 CUDA --bit-split (v0.4.0 Half VRAM + Draft/Verify)",
            True,
            [
                "wsl", "-d", "<WSL_DISTRO>", "--", "bash", "-lc",
                f"{BIN_WSL}/amafloat-run --model '{MODEL_WSL}' --weights '{AMAF_WSL}' --bit-split --ctx 2048 --chat "
                f"--max-tokens 400 --ignore-eos --ref-logits '{ref_logits_wsl}' "
                f"--prompt \"{PROMPT}\"",
            ],
            None,
        ),
        (
            "win_vulkan_bf16",
            "Windows Vulkan BF16 (Baseline)",
            False,
            [
                str(BIN_WIN / "amafloat-run.exe"),
                "--model", str(MODEL_WIN),
                "--ctx", "2048",
                "--chat",
                "--max-tokens", "400",
                "--ignore-eos",
                "--prompt", PROMPT,
            ],
            env_win,
        ),
        (
            "win_vulkan_hz",
            "Windows Vulkan --hz (pip/Release Build)",
            False,
            [
                str(BIN_WIN / "amafloat-run.exe"),
                "--model", str(MODEL_WIN),
                "--weights", str(AMAF_WIN),
                "--hz",
                "--ctx", "2048",
                "--chat",
                "--max-tokens", "400",
                "--ignore-eos",
                "--prompt", PROMPT,
            ],
            env_win,
        ),
    ]

    results = {}
    ref_text = ""
    for key, label, is_wsl, cmd, env in runs:
        print(f"\n>>> [{key}] {label}", flush=True)
        rc, out, elapsed_s, peak_vram, peak_ram, ram_delta = run_cmd_live(cmd, is_wsl=is_wsl, env=env)
        parsed = parse_metrics(out)
        txt_path = OUT_DIR / f"qwen3_8b_{key}_raw.txt"
        txt_path.write_text(out, encoding="utf-8")
        gen_text = extract_generated_text(out)
        if key == "cuda_bf16":
            ref_text = gen_text
            text_cmp = {"exact_match": True, "first_diff_char": -1}
        else:
            text_cmp = compare_texts(ref_text, gen_text)

        results[key] = {
            "label": label,
            "rc": rc,
            "elapsed_s": elapsed_s,
            "peak_vram_mib": peak_vram,
            "peak_host_ram_mib": peak_ram,
            "host_ram_delta_mib": ram_delta,
            "tok_s": parsed["tok_s"],
            "all_tok_s": parsed["all_tok_s"],
            "logit_diff_raw": parsed["logit_diff_raw"],
            "draft_accept_raw": parsed["draft_accept_raw"],
            "text_vs_cuda_bf16": text_cmp,
            "raw_log": str(txt_path),
        }
        print(
            f"<<< [{key}] rc={rc} | tok/s={parsed['tok_s']} | VRAM={peak_vram} MiB | "
            f"RAM_delta=+{ram_delta} MiB | exact_text={text_cmp['exact_match']}",
            flush=True,
        )
    return results


def main():
    summary = {
        "fixed_params": FIXED_PARAMS,
        "part_a_compress_sha256": part_a_compress_and_sha256(),
        "part_b_qwen3_8b_5way": part_b_5way_8b(),
    }
    out_json = OUT_DIR / "bench_sha256_and_8b.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 78, flush=True)
    print("  SUMMARY TABLE (Qwen3-8B 400-Token Greedy)", flush=True)
    for k, v in summary["part_b_qwen3_8b_5way"].items():
        print(
            f"  {k:<16} | tok/s={str(v['tok_s']):<6} | VRAM={v['peak_vram_mib']:>5} MiB | "
            f"RAM+={v['host_ram_delta_mib']:>5} MiB | exact={v['text_vs_cuda_bf16']['exact_match']}",
            flush=True,
        )
    print(f"  SAVED -> {out_json}", flush=True)
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
