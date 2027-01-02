import hashlib
import json
from pathlib import Path

D = Path(r"<EP13_DIR>\02_assets\bench_results")


def extract_clean(path: Path) -> tuple[str, list[str], list[str]]:
    raw = path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    head = lines[:7]
    tail = lines[-6:]
    body = raw.split("--- output ---", 1)[1]
    # Strip trailing blank lines and timing summary block (starts with "prefill:" or "decode:")
    blines = body.splitlines()
    cut = len(blines)
    for i in range(len(blines) - 1, -1, -1):
        s = blines[i].strip()
        if s.startswith(("prefill:", "decode:", "draft:", "cache:", "experts:", "SSD:", "kv:")):
            cut = i
        elif s == "" and cut == i + 1:
            cut = i
        else:
            break
    text = "\n".join(blines[:cut]).strip()
    return text, head, tail


def check_group(title: str, files: list[tuple[str, str]]):
    print(f"\n==================== {title} ====================")
    texts = {}
    for k, fname in files:
        t, head, tail = extract_clean(D / fname)
        texts[k] = t
        print(f"\n--- {k} ({fname}) ---")
        for h in head[:5]:
            print("  H:", h)
        for tl in tail[-4:]:
            print("  T:", tl)
    ref_k = files[0][0]
    ref_t = texts[ref_k]
    print(f"\n>>> EXACT TEXT COMPARISON vs {ref_k} (len={len(ref_t)}):")
    out = {}
    for k, _ in files:
        t = texts[k]
        eq = t == ref_t
        first_diff = -1
        if not eq:
            for i, (a, b) in enumerate(zip(ref_t, t)):
                if a != b:
                    first_diff = i
                    break
            if first_diff == -1:
                first_diff = min(len(ref_t), len(t))
        sha = hashlib.sha256(t.encode("utf-8")).hexdigest()[:16]
        print(f"  {k:<22} | len={len(t):4d} | exact={str(eq):<5} | first_diff={first_diff:4d} | sha={sha}")
        out[k] = {"len": len(t), "exact_vs_ref": eq, "first_diff": first_diff, "sha16": sha}
    return out


res = {
    "qwen3_8b": check_group(
        "Qwen3-8B (400 tokens greedy)",
        [
            ("win_cuda_bf16", "win_cuda_qwen3_8b_bf16_raw.txt"),
            ("win_cuda_hz", "win_cuda_qwen3_8b_hz_raw.txt"),
            ("win_cuda_bitsplit", "win_cuda_qwen3_8b_bitsplit_raw.txt"),
            ("wsl_cuda_bf16", "qwen3_8b_cuda_bf16_raw.txt"),
            ("wsl_cuda_hz", "qwen3_8b_cuda_hz_raw.txt"),
            ("win_vulkan_bf16", "qwen3_8b_win_vulkan_bf16_raw.txt"),
            ("win_vulkan_hz", "qwen3_8b_win_vulkan_hz_raw.txt"),
        ],
    ),
    "qwen4_35b": check_group(
        "Qwen4-35B-A3B (128 tokens greedy)",
        [
            ("mode_a_22gb_cache", "win_cuda_qwen4_35b_mode_a_22gb_expert_cache_raw.txt"),
            ("mode_b_4gb_nvme", "win_cuda_qwen4_35b_mode_b_4gb_nvme_ssd_raw.txt"),
        ],
    ),
}
(D / "verified_text_diff.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
