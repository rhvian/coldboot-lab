# -*- coding: utf-8 -*-
"""Visible foreground benchmark for MOBIUS-1 Flash on RTX 2080 Ti 22GB (BF16 / FP16 / INT4)."""
from __future__ import annotations

import gc
import json
import statistics
import time
import traceback
from pathlib import Path
import torch
from transformers import AutoModel

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
FIX = ROOT / "fixtures"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)


def banner(msg: str) -> None:
    print("\n" + "=" * 78, flush=True)
    print(f"  {msg}", flush=True)
    print("=" * 78, flush=True)


def peak_vram_gb() -> float:
    if not torch.cuda.is_available():
        return 0.0
    return round(torch.cuda.max_memory_allocated() / 1024**3, 2)


def make_batch_questions(n: int) -> dict:
    base_qs = [
        ("damaged", {"type": "noul", "instructions": "Were any units physically damaged during shipment?"}),
        ("deadline", {"type": "noul", "instructions": "Is there a specific deadline mentioned?"}),
        ("pii_leak", {"type": "noul", "instructions": "Were real production credentials or card numbers exposed?"}),
        ("backup_stale", {"type": "noul", "instructions": "Did a backup host miss consecutive snapshots?"}),
        ("idle_gpu", {"type": "noul", "instructions": "Was an idle GPU instance left running?"}),
        ("team", {"type": "choice", "instructions": "Primary escalation team?", "criteria": {"ops": "Operations & logistics", "billing": "Billing & finance", "security": "Security incident"}}),
        ("severity", {"type": "score", "instructions": "Incident severity?", "criteria": ["low", "medium", "high", "critical"]}),
        ("refund", {"type": "noul", "instructions": "Did the customer mention a refund option?"}),
    ]
    out = {}
    for i in range(n):
        k, spec = base_qs[i % len(base_qs)]
        out[f"q{i:04d}_{k}"] = spec
    return out


def eval_100_en(model, items: list[dict]) -> dict:
    correct = 0
    high_conf_total = 0
    high_conf_correct = 0
    by_type = {"noul": [0, 0], "choice": [0, 0], "score": [0, 0]}
    t0 = time.perf_counter()
    for it in items:
        tp = it["type"]
        if tp == "noul":
            spec = {"q": {"type": "noul", "instructions": it["instructions"]}}
        else:
            spec = {"q": {"type": tp, "instructions": it["instructions"], "criteria": it["criteria"]}}
        res = model.decide(it["text"], spec)
        ans = res["answers"]["q"]
        if tp == "noul":
            prob = float(ans["noul"])
            pred = prob >= 0.5
            conf = prob if pred else (1.0 - prob)
            ok = pred == bool(it["gold"])
        elif tp == "choice":
            pred = ans["choice"]
            conf = float(ans.get("confidence", max(ans.get("probabilities", {pred: 0.5}).values())))
            ok = pred == it["gold"]
        else:
            probs = ans.get("probabilities") or {}
            legend = ans.get("legend") or {}
            if probs and legend:
                top_k = max(probs, key=lambda k: float(probs[k]))
                pred = legend.get(top_k)
            else:
                pred = ans.get("score")
            conf = float(ans.get("confidence", max(probs.values()) if probs else 0.5))
            ok = pred in it["gold_any"]
        by_type[tp][1] += 1
        if ok:
            correct += 1
            by_type[tp][0] += 1
        if conf >= 0.90:
            high_conf_total += 1
            if ok:
                high_conf_correct += 1
    dt = round(time.perf_counter() - t0, 2)
    return {
        "total": len(items),
        "correct": correct,
        "accuracy_pct": round(correct * 100.0 / len(items), 1),
        "by_type": {k: {"correct": v[0], "total": v[1], "pct": round(v[0]*100.0/max(1,v[1]), 1)} for k, v in by_type.items()},
        "conf_ge_90_total": high_conf_total,
        "conf_ge_90_correct": high_conf_correct,
        "conf_ge_90_acc_pct": round(high_conf_correct * 100.0 / max(1, high_conf_total), 1),
        "elapsed_s": dt,
    }


def eval_20_zh(model, items: list[dict]) -> dict:
    c_ok = 0
    u_ok = 0
    errors = []
    t0 = time.perf_counter()
    for it in items:
        res = model.decide(it["text"], {
            "cat": {"type": "choice", "instructions": it["choice_instructions"], "criteria": it["choice_criteria"]},
            "urg": {"type": "noul", "instructions": it["urgent_instructions"]},
        })
        pred_c = res["answers"]["cat"]["choice"]
        pred_u = float(res["answers"]["urg"]["noul"]) >= 0.5
        if pred_c == it["gold_choice"]:
            c_ok += 1
        else:
            errors.append({"id": it["id"], "field": "choice", "gold": it["gold_choice"], "pred": pred_c, "text": it["text"][:32]})
        if pred_u == it["gold_urgent"]:
            u_ok += 1
        else:
            errors.append({"id": it["id"], "field": "urgent", "gold": it["gold_urgent"], "pred": pred_u, "text": it["text"][:32]})
    return {
        "total": len(items),
        "choice_correct": c_ok,
        "choice_acc_pct": round(c_ok * 100.0 / len(items), 1),
        "urgent_correct": u_ok,
        "urgent_acc_pct": round(u_ok * 100.0 / len(items), 1),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "errors": errors[:8],
    }


def eval_64_cmp(model, items: list[dict]) -> dict:
    correct = 0
    t0 = time.perf_counter()
    for it in items:
        tp = it["type"]
        spec = {"q": {"type": "noul", "instructions": it["instructions"]}} if tp == "noul" else {
            "q": {"type": "choice", "instructions": it["instructions"], "criteria": it["criteria"]}
        }
        res = model.decide(it["text"], spec)
        ans = res["answers"]["q"]
        ok = (float(ans["noul"]) >= 0.5) == bool(it["gold"]) if tp == "noul" else ans["choice"] == it["gold"]
        if ok:
            correct += 1
    dt = round(time.perf_counter() - t0, 2)
    return {"total": len(items), "correct": correct, "accuracy_pct": round(correct * 100.0 / len(items), 1), "elapsed_s": dt}


def run_variant(tag: str, model_dir: Path, dtype: torch.dtype | None, doc_2000: str, en_100: list, zh_20: list, cmp_64: list, do_full: bool = True) -> dict:
    banner(f"VARIANT: {tag} | {model_dir.name} | dtype={dtype}")
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    out: dict = {"tag": tag, "model_dir": str(model_dir), "dtype": str(dtype), "status": "ok"}

    try:
        t0 = time.perf_counter()
        kw = {"trust_remote_code": True, "device_map": "cuda"}
        if dtype is not None:
            kw["dtype"] = dtype
        model = AutoModel.from_pretrained(str(model_dir), **kw)
        load_s = round(time.perf_counter() - t0, 2)
        out["load_s"] = load_s
        out["load_vram_gb"] = peak_vram_gb()
        print(f">>> LOADED {tag} in {load_s}s | VRAM={out['load_vram_gb']} GB", flush=True)

        # Official smoke test
        ts = time.perf_counter()
        smoke = model.decide("My order came broken. I want my money back.", {
            "team": {"type": "choice", "instructions": "Which team should answer?", "criteria": {"returns": "Damaged or wrong goods", "billing": "Invoices and payments"}},
            "upset": {"type": "noul", "instructions": "Is the customer upset?"},
        })
        smoke_ms = round((time.perf_counter() - ts) * 1000, 1)
        out["smoke"] = {"latency_ms": smoke_ms, "result": smoke}
        print(f">>> SMOKE ({smoke_ms} ms): {smoke}", flush=True)

        # 1 / 64 / 1024 concurrency on ~2000-token doc (cold + 5 runs median)
        conc = {}
        for nq in (1, 64, 1024):
            qs = make_batch_questions(nq)
            try:
                torch.cuda.synchronize()
                t_cold = time.perf_counter()
                r0 = model.decide(doc_2000, qs)
                torch.cuda.synchronize()
                cold_ms = round((time.perf_counter() - t_cold) * 1000, 1)
                runs = []
                for _ in range(5):
                    torch.cuda.synchronize()
                    t1 = time.perf_counter()
                    _ = model.decide(doc_2000, qs)
                    torch.cuda.synchronize()
                    runs.append(round((time.perf_counter() - t1) * 1000, 1))
                med = round(statistics.median(runs), 1)
                conc[str(nq)] = {"cold_ms": cold_ms, "runs_ms": runs, "median_ms": med, "peak_vram_gb": peak_vram_gb(), "usage": r0.get("usage")}
                print(f">>> CONCURRENCY [{nq:4d}Q]: cold={cold_ms} ms | median={med} ms | runs={runs} | peak_vram={peak_vram_gb()} GB", flush=True)
            except Exception as e:
                conc[str(nq)] = {"error": f"{type(e).__name__}: {e}"}
                print(f">>> CONCURRENCY [{nq:4d}Q] ERROR: {type(e).__name__}: {e}", flush=True)
        out["concurrency_2000tok"] = conc

        if do_full:
            out["en_100"] = eval_100_en(model, en_100)
            print(f">>> EN 100Q: acc={out['en_100']['accuracy_pct']}% | conf>=90%: {out['en_100']['conf_ge_90_correct']}/{out['en_100']['conf_ge_90_total']} ({out['en_100']['conf_ge_90_acc_pct']}%) | {out['en_100']['elapsed_s']}s", flush=True)
            out["zh_20"] = eval_20_zh(model, zh_20)
            print(f">>> ZH 20Q: choice={out['zh_20']['choice_correct']}/20 ({out['zh_20']['choice_acc_pct']}%) | urgent={out['zh_20']['urgent_correct']}/20 ({out['zh_20']['urgent_acc_pct']}%) | {out['zh_20']['elapsed_s']}s", flush=True)
            out["cmp_64"] = eval_64_cmp(model, cmp_64)
            print(f">>> CMP 64Q: acc={out['cmp_64']['accuracy_pct']}% ({out['cmp_64']['correct']}/64) | {out['cmp_64']['elapsed_s']}s", flush=True)

        del model
        gc.collect()
        torch.cuda.empty_cache()
    except Exception as ex:
        out["status"] = "error"
        out["error"] = f"{type(ex).__name__}: {ex}"
        out["traceback"] = traceback.format_exc()[-1200:]
        print(f"!!! VARIANT {tag} FAILED: {out['error']}", flush=True)
        print(out["traceback"], flush=True)
    return out


def main() -> None:
    print(f"PyTorch: {torch.__version__} | CUDA: {torch.version.cuda} | GPU: {torch.cuda.get_device_name(0)}", flush=True)
    doc_2000 = (FIX / "doc_2000tok_en.txt").read_text(encoding="utf-8")
    en_100 = json.loads((FIX / "en_100_questions.json").read_text(encoding="utf-8"))
    zh_20 = json.loads((FIX / "zh_20_questions.json").read_text(encoding="utf-8"))
    cmp_64 = json.loads((FIX / "compare_64_questions.json").read_text(encoding="utf-8"))

    results = {
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "variants": {},
    }
    results["variants"]["bf16"] = run_variant("BF16", MODELS / "mobius-1-flash", torch.bfloat16, doc_2000, en_100, zh_20, cmp_64, do_full=True)
    results["variants"]["fp16"] = run_variant("FP16", MODELS / "mobius-1-flash", torch.float16, doc_2000, en_100, zh_20, cmp_64, do_full=True)
    results["variants"]["int4"] = run_variant("INT4", MODELS / "mobius-1-flash-INT4", None, doc_2000, en_100, zh_20, cmp_64, do_full=True)

    dst = OUT / "bench_mobius.json"
    dst.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    banner(f"ALL MOBIUS BENCHMARKS COMPLETE -> {dst}")


if __name__ == "__main__":
    main()
