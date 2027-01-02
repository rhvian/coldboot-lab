import os
import sys
import time
from pathlib import Path

# Keep ALL Hugging Face caches off C:
os.environ["HF_HOME"] = r"<HF_CACHE>"
os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"

from huggingface_hub import snapshot_download

ROOT = Path(r"<EP13_DIR>\02_assets\models")
C_TMP = Path(r"<NVME_TMP_MODELS>")
ROOT.mkdir(parents=True, exist_ok=True)
C_TMP.mkdir(parents=True, exist_ok=True)

TARGETS = [
    (
        "Qwen/Qwen3-8B",
        ROOT / "Qwen3-8B-BF16",
        None,
        "16.4 GB BF16 -> G: (SHA-256 roundtrip + 4-way 8B benchmark)",
    ),
    (
        "Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
        ROOT / "Wan2.1-1.3B-transformer",
        ["transformer/*"],
        "~2.8 GB BF16 denoiser -> G: (amafloat-torch VRAM & bit-exact latent test)",
    ),
    (
        "AmaLS367/Qwen4-35B-A3B-AmaFloat",
        C_TMP / "Qwen4-35B-A3B-AmaFloat",
        None,
        "76.3 GB .amaf -> C: NVMe (TEMP ONLY, clean with 05_清理C盘临时模型.bat)",
    ),
]


def dir_size_gb(p: Path) -> float:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / (1024 ** 3)


def main():
    only = set(sys.argv[1:])
    for idx, (repo, dst, allow, desc) in enumerate(TARGETS, 1):
        if only and str(idx) not in only:
            continue
        print("=" * 78, flush=True)
        print(f"[{idx}/3] {repo}", flush=True)
        print(f"      -> {dst}", flush=True)
        print(f"      ({desc})", flush=True)
        print("=" * 78, flush=True)
        t0 = time.time()
        snapshot_download(
            repo_id=repo,
            local_dir=str(dst),
            allow_patterns=allow,
            max_workers=4,
        )
        dt = time.time() - t0
        sz = dir_size_gb(dst)
        print(f"DONE [{idx}/3] {repo} | {sz:.2f} GiB in {dt:.1f}s\n", flush=True)
    print("ALL REQUESTED DOWNLOADS COMPLETE.", flush=True)


if __name__ == "__main__":
    main()
