import json
import urllib.request
from pathlib import Path

DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def list_tree(repo: str, sub: str = ""):
    url = f"https://hf-mirror.com/api/models/{repo}/tree/main" + (f"/{sub}" if sub else "")
    req = urllib.request.Request(url, headers={"User-Agent": "coldboot-lab/1.0"})
    with DIRECT.open(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))

repo = "openbmb/MiniCPM-o-5_5-gguf"
try:
    items = list_tree(repo)
    print(f"=== {repo} ({len(items)} items) ===")
    for it in items:
        t = it.get("type", "")
        p = it.get("path", "")
        sz = it.get("size", 0)
        print(f"  {t:9s} | {sz/1e9:6.2f} GB | {p}")
        if t == "directory":
            for sub in list_tree(repo, p):
                print(f"    -> {sub.get('size',0)/1e9:6.2f} GB | {sub.get('path','')}")
except Exception as e:
    print("ERR:", e)
