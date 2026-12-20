#!/usr/bin/env python3
"""Long-context needle test against local llama-server.
Usage: needle_test.py <target_tokens>  (approx, filler calibrated by server usage)
Plants a code phrase at ~10% depth, asks for it at the end."""
import json, sys, time, urllib.request

target = int(sys.argv[1])
needle = "紫色灯塔的校验码是 GLIMMER-7741-DELTA。"
filler_sentence = "清晨的码头笼罩在薄雾里，渔船陆续靠岸，工人们把一筐筐银亮的鱼搬上石阶，海鸥在桅杆之间盘旋鸣叫。"
# rough calibration: ~0.9 token per Chinese char for this tokenizer (verified via usage)
chars_needed = int(target / 0.9)
body = filler_sentence * (chars_needed // len(filler_sentence) + 1)
cut = int(len(body) * 0.1)
text = body[:cut] + needle + body[cut:]
prompt = text + "\n\n问题：上文中紫色灯塔的校验码是什么？只回答校验码本身。"
payload = {
    "messages": [{"role": "user", "content": prompt}],
    "chat_template_kwargs": {"reasoning_effort": "low"},
    "max_tokens": 256, "temperature": 0.0,
}
req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions",
                             data=json.dumps(payload).encode(),
                             headers={"Content-Type": "application/json"})
t0 = time.time()
with urllib.request.urlopen(req, timeout=3600) as r:
    d = json.load(r)
el = time.time() - t0
m = d["choices"][0]["message"]
print(f"target_tokens~{target} prompt_tokens={d['usage']['prompt_tokens']}")
print(f"answer: {m.get('content')}")
print(f"needle_found={'GLIMMER-7741-DELTA' in (m.get('content') or '')}")
print(f"timings: {d.get('timings')}")
print(f"wall_seconds={el:.1f}")
