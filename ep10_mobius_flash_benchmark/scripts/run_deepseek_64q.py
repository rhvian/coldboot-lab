import json
import os
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "fixtures"
OUT = ROOT / "results"
DST = OUT / "bench_3way_64q.json"

DIRECT_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
KEY = os.environ["DEEPSEEK_API_KEY"].strip()

items = json.loads((FIX / "compare_64_questions.json").read_text(encoding="utf-8"))
summary = json.loads(DST.read_text(encoding="utf-8"))

correct = 0
in_tok = 0
out_tok = 0
t0 = time.perf_counter()
for i, it in enumerate(items, 1):
    if it["type"] == "noul":
        p = f"Text: {it['text']}\nQuestion: {it['instructions']}\nReply ONLY YES or NO."
    else:
        opts = ", ".join(it["criteria"].keys())
        desc = "; ".join(f"{k}: {v}" for k, v in it["criteria"].items())
        p = f"Text: {it['text']}\nQuestion: {it['instructions']}\nOptions ({opts}): {desc}\nReply ONLY one option key."

    body = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "Answer with ONLY the exact label or YES/NO. No explanation."},
            {"role": "user", "content": p},
        ],
        "temperature": 0.0,
        "max_tokens": 32,
    }
    req = urllib.request.Request(
        "https://api.deepseek.com/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    )
    data = None
    for attempt in range(5):
        try:
            with DIRECT_OPENER.open(req, timeout=20) as r:
                data = json.loads(r.read().decode("utf-8"))
            break
        except Exception as e:
            print(f"  [DeepSeek] retry {attempt+1} on q{i}: {e}", flush=True)
            if attempt == 4:
                raise
            time.sleep(1.5 * (attempt + 1))
    txt = (data["choices"][0]["message"].get("content") or "").strip()
    u = data.get("usage") or {}
    in_tok += int(u.get("prompt_tokens", 0))
    out_tok += int(u.get("completion_tokens", 0))
    if it["type"] == "noul":
        pred = "yes" in txt.lower() and "no" not in txt.lower()[:6]
        ok = pred == bool(it["gold"])
    else:
        low = txt.lower()
        pred = next((k for k in it["criteria"] if re.search(rf"\b{k}\b", low)), low[:20])
        ok = pred == it["gold"]
    if ok:
        correct += 1
    if i in (1, 16, 32, 48, 64):
        print(f"  [DeepSeek] {i:2d}/64 | acc={correct}/{i} ({correct*100/i:.1f}%) | elapsed={time.perf_counter()-t0:.1f}s | tok={in_tok}+{out_tok}", flush=True)

dt = round(time.perf_counter() - t0, 2)
summary["deepseek"] = {
    "tag": "DeepSeek",
    "model": "deepseek-chat",
    "total": len(items),
    "correct": correct,
    "accuracy_pct": round(correct * 100.0 / len(items), 1),
    "elapsed_s": dt,
    "prompt_tokens": in_tok,
    "completion_tokens": out_tok,
}
DST.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print("SAVED:", json.dumps(summary["deepseek"], ensure_ascii=False))
