# -*- coding: utf-8 -*-
"""Parse TinyASR raw JSONL outputs, compute exact Chinese CER vs ground truth, and save bench_tinyasr.json."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def norm_zh(s: str) -> str:
    # Keep CJK + ASCII letters/digits, lowercase ASCII
    s = s.lower()
    return "".join(re.findall(r"[\u4e00-\u9fff0-9a-z]", s))


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur.append(min(cur[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = cur
    return prev[-1]


def extract_text(jsonl_path: Path) -> tuple[str, int]:
    if not jsonl_path.exists():
        return "", 0
    tokens = []
    for line in jsonl_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line.startswith("["):
            continue
        try:
            arr = json.loads(line)
            for item in arr:
                tokens.append(item.get("text", ""))
        except Exception:
            pass
    return "".join(tokens), len(tokens)


def main() -> None:
    root = Path(sys.argv[1])
    res_dir = root / "02_assets" / "bench_results"
    fix_dir = root / "02_assets" / "fixtures"

    gt_60 = (fix_dir / "ep10_gt_60s.txt").read_text(encoding="utf-8") if (fix_dir / "ep10_gt_60s.txt").exists() else ""
    gt_full = (fix_dir / "ep10_gt_full.txt").read_text(encoding="utf-8") if (fix_dir / "ep10_gt_full.txt").exists() else ""

    summary = {"runs": {}}
    for p in sorted(res_dir.glob("out_*.jsonl")):
        tag = p.stem.replace("out_", "")
        txt, ntok = extract_text(p)
        entry = {"tokens": ntok, "chars": len(txt), "preview": txt[:140], "full_text": txt}
        if "ep10_60" in tag and gt_60:
            ref_n, hyp_n = norm_zh(gt_60), norm_zh(txt)
            dist = levenshtein(ref_n, hyp_n)
            entry["cer_pct"] = round(dist * 100.0 / max(1, len(ref_n)), 2)
            entry["ref_chars"] = len(ref_n)
            entry["hyp_chars"] = len(hyp_n)
            entry["edit_dist"] = dist
        elif "ep10_full" in tag and gt_full:
            ref_n, hyp_n = norm_zh(gt_full), norm_zh(txt)
            dist = levenshtein(ref_n, hyp_n)
            entry["cer_pct"] = round(dist * 100.0 / max(1, len(ref_n)), 2)
            entry["ref_chars"] = len(ref_n)
            entry["hyp_chars"] = len(hyp_n)
            entry["edit_dist"] = dist
        summary["runs"][tag] = entry
        cer_s = f" | CER={entry['cer_pct']:.2f}%" if "cer_pct" in entry else ""
        print(f"  [{tag:22s}] chars={len(txt):4d}{cer_s} | preview: {txt[:60]}")

    out_json = res_dir / "bench_tinyasr_text.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SAVED -> {out_json}")


if __name__ == "__main__":
    main()
