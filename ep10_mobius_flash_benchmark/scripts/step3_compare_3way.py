# -*- coding: utf-8 -*-
"""EP10 64-question 3-way comparison: MOBIUS-1 Flash vs Local Qwen4-35B-A3B vs DeepSeek API."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "fixtures"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)

EP09_ROOT = Path(__file__).resolve().parent.parent / "ep09_local"
LLAMA_SERVER = EP09_ROOT / "00_scripts" / "llama_bin" / "llama-server.exe"
QWEN4_GGUF = EP09_ROOT / "models" / "Qwen4-35B-A3B-Q4_K_M.gguf"
PORT = 18081
LOCAL_URL = f"http://127.0.0.1:{PORT}"
DIRECT_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def ask_openai(base_url: str, model: str, api_key: str, prompt: str, max_tokens: int = 32, disable_thinking: bool = False) -> tuple[str, int, int]:
    body: dict = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Answer with ONLY the exact label or YES/NO. No explanation."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.0,
        "max_tokens": max_tokens,
    }
    if disable_thinking:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    payload = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    with DIRECT_OPENER.open(req, timeout=300) as r:
        data = json.loads(r.read().decode("utf-8"))
    msg = data["choices"][0]["message"]
    txt = (msg.get("content") or msg.get("reasoning_content") or "").strip()
    u = data.get("usage") or {}
    return txt, int(u.get("prompt_tokens", 0)), int(u.get("completion_tokens", 0))


def eval_64_llm(tag: str, base_url: str, model: str, api_key: str, items: list[dict], max_tokens: int = 32, disable_thinking: bool = False) -> dict:
    print(f"\n================ 64Q BENCHMARK: {tag} ({model}) ================", flush=True)
    correct = 0
    in_tok = 0
    out_tok = 0
    t0 = time.perf_counter()
    for i, it in enumerate(items, 1):
        if it["type"] == "noul":
            p = f"Text: {it['text']}\nQuestion: {it['instructions']}\nReply ONLY YES or NO."
            ans, pt, ct = ask_openai(base_url, model, api_key, p, max_tokens=max_tokens, disable_thinking=disable_thinking)
            pred = "yes" in ans.lower() and "no" not in ans.lower()[:6]
            ok = pred == bool(it["gold"])
        else:
            opts = ", ".join(it["criteria"].keys())
            desc = "; ".join(f"{k}: {v}" for k, v in it["criteria"].items())
            p = f"Text: {it['text']}\nQuestion: {it['instructions']}\nOptions ({opts}): {desc}\nReply ONLY one option key."
            ans, pt, ct = ask_openai(base_url, model, api_key, p, max_tokens=max_tokens, disable_thinking=disable_thinking)
            low = ans.lower()
            pred = next((k for k in it["criteria"] if re.search(rf"\b{k}\b", low)), low[:20])
            ok = pred == it["gold"]
        in_tok += pt
        out_tok += ct
        if ok:
            correct += 1
        if i == 1 or i % 4 == 0 or i == len(items):
            print(f"  [{tag}] {i:2d}/64 | acc={correct}/{i} ({correct*100/i:.1f}%) | elapsed={time.perf_counter()-t0:.1f}s | tok={in_tok}+{out_tok}", flush=True)
    dt = round(time.perf_counter() - t0, 2)
    return {
        "tag": tag, "model": model, "total": len(items), "correct": correct,
        "accuracy_pct": round(correct * 100.0 / len(items), 1),
        "elapsed_s": dt, "prompt_tokens": in_tok, "completion_tokens": out_tok,
    }


def main() -> None:
    items = json.loads((FIX / "compare_64_questions.json").read_text(encoding="utf-8"))
    dst = OUT / "bench_3way_64q.json"
    summary: dict = json.loads(dst.read_text(encoding="utf-8")) if dst.exists() else {}

    # Attach MOBIUS results if already run
    mb_path = OUT / "bench_mobius.json"
    if mb_path.exists():
        mb = json.loads(mb_path.read_text(encoding="utf-8"))
        for k in ("bf16", "fp16", "int4"):
            v = (mb.get("variants") or {}).get(k) or {}
            if v.get("cmp_64"):
                summary[f"mobius_{k}"] = v["cmp_64"]

    # 1. DeepSeek API first (fast, ~20-30s)
    ds_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if ds_key:
        summary["deepseek"] = eval_64_llm("DeepSeek", "https://api.deepseek.com", "deepseek-chat", ds_key, items, max_tokens=32)
        dst.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        print("SKIP DeepSeek: DEEPSEEK_API_KEY not set.", flush=True)

    # 2. Local Qwen4-35B-A3B (reuse EP09 GGUF; --load-mode none avoids USB mmap page faults, --reasoning-budget 0 skips CoT)
    if QWEN4_GGUF.exists() and LLAMA_SERVER.exists():
        logf = OUT / "server_qwen4_ep10.log"
        cmd = [
            str(LLAMA_SERVER), "-m", str(QWEN4_GGUF),
            "--host", "127.0.0.1", "--port", str(PORT),
            "-ngl", "99", "--cpu-moe", "--load-mode", "none",
            "-np", "1", "-c", "4096", "-fa", "on", "-t", "12",
            "--reasoning-budget", "0",
        ]
        print(f"\nStarting local Qwen4-35B-A3B on port {PORT} (--load-mode none --reasoning-budget 0) ...", flush=True)
        with open(logf, "wb") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
        try:
            t0 = time.time()
            while time.time() - t0 < 480:
                try:
                    with DIRECT_OPENER.open(f"{LOCAL_URL}/health", timeout=3) as r:
                        if r.status == 200 and json.loads(r.read()).get("status") == "ok":
                            print(f"Qwen4 READY in {time.time()-t0:.1f}s", flush=True)
                            break
                except Exception:
                    pass
                time.sleep(3)
            summary["qwen4_35b"] = eval_64_llm("Qwen4-35B-A3B", LOCAL_URL, QWEN4_GGUF.stem, "local", items, max_tokens=32, disable_thinking=True)
            dst.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
            time.sleep(2)

    dst.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nALL 3-WAY 64Q RESULTS SAVED -> {dst}", flush=True)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
