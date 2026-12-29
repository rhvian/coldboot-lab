# -*- coding: utf-8 -*-
"""Quick 15-second re-check of the 20 score items with the exact legend/probabilities parser."""
from __future__ import annotations

import json
from pathlib import Path
import torch
from transformers import AutoModel

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
FIX = ROOT / "fixtures"
BENCH = ROOT / "results" / "bench_mobius.json"

en_100 = json.loads((FIX / "en_100_questions.json").read_text(encoding="utf-8"))
score_20 = [x for x in en_100 if x["type"] == "score"]
data = json.loads(BENCH.read_text(encoding="utf-8"))

for tag, mdir, dtype in [
    ("fp16", MODELS / "mobius-1-flash", torch.float16),
    ("int4", MODELS / "mobius-1-flash-INT4", None),
]:
    kw = {"trust_remote_code": True, "device_map": "cuda"}
    if dtype is not None:
        kw["dtype"] = dtype
    model = AutoModel.from_pretrained(str(mdir), **kw)
    ok_n = 0
    hc_tot = 0
    hc_ok = 0
    for it in score_20:
        res = model.decide(it["text"], {"q": {"type": "score", "instructions": it["instructions"], "criteria": it["criteria"]}})
        ans = res["answers"]["q"]
        probs = ans.get("probabilities") or {}
        legend = ans.get("legend") or {}
        top_k = max(probs, key=lambda k: float(probs[k]))
        pred = legend.get(top_k)
        conf = float(ans.get("confidence", 0.0))
        ok = pred in it["gold_any"]
        if ok:
            ok_n += 1
        if conf >= 0.90:
            hc_tot += 1
            if ok:
                hc_ok += 1
    print(f"[{tag.upper()}] SCORE 20Q: {ok_n}/20 ({ok_n*5:.1f}%) | conf>=90%: {hc_ok}/{hc_tot}", flush=True)
    # Update bench_mobius.json cleanly
    v = data["variants"][tag]["en_100"]
    old_noul_choice = v["by_type"]["noul"]["correct"] + v["by_type"]["choice"]["correct"]
    v["by_type"]["score"] = {"correct": ok_n, "total": 20, "pct": round(ok_n * 5.0, 1)}
    v["correct"] = old_noul_choice + ok_n
    v["accuracy_pct"] = round(v["correct"] * 100.0 / 100, 1)
    # Note: previously score items with conf>=0.90 were counted as wrong; add hc_ok to conf_ge_90_correct
    v["conf_ge_90_correct"] = min(v["conf_ge_90_total"], v["conf_ge_90_correct"] + hc_ok)
    v["conf_ge_90_acc_pct"] = round(v["conf_ge_90_correct"] * 100.0 / max(1, v["conf_ge_90_total"]), 1)
    print(f"[{tag.upper()}] UPDATED EN 100Q: {v['correct']}/100 ({v['accuracy_pct']}%) | conf>=90%: {v['conf_ge_90_correct']}/{v['conf_ge_90_total']} ({v['conf_ge_90_acc_pct']}%)", flush=True)
    del model
    torch.cuda.empty_cache()

BENCH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("SCORE_PATCH_DONE", flush=True)
