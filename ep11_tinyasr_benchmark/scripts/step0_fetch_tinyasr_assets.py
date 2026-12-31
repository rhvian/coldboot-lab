import gzip
import json
import shutil
import urllib.request
from pathlib import Path

ROOT = Path(r"<EP11_ROOT>")
MODELS = ROOT / "02_assets" / "models"
SOURCES = ROOT / "02_assets" / "sources"
MODELS.mkdir(parents=True, exist_ok=True)
SOURCES.mkdir(parents=True, exist_ok=True)

DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "coldboot-lab/1.0"})
    with DIRECT.open(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))

def download(url: str, dst: Path):
    if dst.exists() and dst.stat().st_size > 1000:
        print(f"SKIP (exists): {dst.name} ({dst.stat().st_size/1e6:.2f} MB)")
        return
    req = urllib.request.Request(url, headers={"User-Agent": "coldboot-lab/1.0"})
    with DIRECT.open(req, timeout=60) as r, open(dst, "wb") as f:
        shutil.copyfileobj(r, f)
    print(f"DOWNLOADED: {dst.name} ({dst.stat().st_size/1e6:.2f} MB)")

# 1. Inspect HuggingFace TelegramMessenger/TinyASR
for tree_url in (
    "https://hf-mirror.com/api/models/TelegramMessenger/TinyASR/tree/main",
    "https://hf-mirror.com/api/models/TelegramMessenger/TinyASR/tree/main/models",
):
    try:
        items = fetch_json(tree_url)
        print(f"=== {tree_url} ({len(items)} items) ===")
        for it in items:
            p = it.get("path", "")
            sz = it.get("size", 0)
            if any(k in p.lower() for k in ("zh", "vad", "readme", "en.tzf")):
                print(f"  {sz/1e6:6.2f} MB  {p}")
    except Exception as e:
        print(f"TREE_ERR {tree_url}: {e}")

# 2. Download README.md, zh.tzf.gz, silero_vad.onnx.gz (check both root and models/)
for rel, out_dir in [
    ("README.md", SOURCES),
    ("zh.tzf.gz", MODELS),
    ("silero_vad.onnx.gz", MODELS),
    ("models/zh.tzf.gz", MODELS),
    ("models/silero_vad.onnx.gz", MODELS),
]:
    dst = out_dir / Path(rel).name
    if dst.exists() and dst.stat().st_size > 1000:
        continue
    url = f"https://hf-mirror.com/TelegramMessenger/TinyASR/resolve/main/{rel}"
    try:
        download(url, dst)
    except Exception as e:
        print(f"TRY {rel}: {e}")

# 3. Decompress .gz if present
for gz in MODELS.glob("*.gz"):
    raw = MODELS / gz.stem
    if not raw.exists():
        with gzip.open(gz, "rb") as fin, open(raw, "wb") as fout:
            shutil.copyfileobj(fin, fout)
        print(f"GUNZIP: {raw.name} ({raw.stat().st_size/1e6:.2f} MB)")
