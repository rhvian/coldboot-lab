# -*- coding: utf-8 -*-
"""Resumable 8-thread direct (no-proxy) downloader for MOBIUS-1 Flash BF16 + INT4 + official README assets."""
from __future__ import annotations

import concurrent.futures
import json
import os
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
SOURCES = ROOT / "02_assets" / "sources"
MODELS.mkdir(parents=True, exist_ok=True)
SOURCES.mkdir(parents=True, exist_ok=True)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
REPOS = [
    ("vllm-sr/mobius-1-flash", MODELS / "mobius-1-flash"),
    ("vllm-sr/mobius-1-flash-INT4", MODELS / "mobius-1-flash-INT4"),
]
CHUNK = 16 * 1024 * 1024
WORKERS = 8


def list_repo_files(repo: str, subdir: str = "") -> list[dict]:
    path_part = f"/tree/main/{subdir}" if subdir else "/tree/main"
    url = f"https://hf-mirror.com/api/models/{repo}{path_part}"
    items = None
    for att in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
            items = json.loads(OPENER.open(req, timeout=20).read())
            break
        except Exception as e:
            wait = 5 * (att + 1)
            print(f"  [list_repo_files retry {att+1}/6 in {wait}s] {e}", flush=True)
            time.sleep(wait)
    if items is None:
        raise RuntimeError(f"Failed to list {repo}/{subdir}")
    out = []
    for it in items:
        if it.get("type") == "file":
            out.append(it)
        elif it.get("type") == "directory":
            time.sleep(0.5)
            out.extend(list_repo_files(repo, it["path"]))
    return out


def download_large(url: str, dst: Path, total: int) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size == total:
        return
    if total <= CHUNK:
        for att in range(6):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
                data = OPENER.open(req, timeout=60).read()
                dst.write_bytes(data)
                return
            except Exception:
                time.sleep(2 ** att)
        raise RuntimeError(f"Failed small file {dst.name}")

    part = dst.with_suffix(dst.suffix + ".part")
    state = dst.with_suffix(dst.suffix + ".state.json")
    n_chunks = (total + CHUNK - 1) // CHUNK
    done: set[int] = set()
    if state.exists() and part.exists() and part.stat().st_size == total:
        done = set(json.loads(state.read_text(encoding="utf-8")).get("done", []))
    else:
        with open(part, "wb") as f:
            f.truncate(total)
        state.write_text(json.dumps({"total": total, "done": []}), encoding="utf-8")

    pending = [i for i in range(n_chunks) if i not in done]
    t0 = time.time()
    dl_bytes = 0

    def fetch(i: int) -> tuple[int, bytes]:
        s = i * CHUNK
        e = min(total - 1, s + CHUNK - 1)
        exp = e - s + 1
        for att in range(8):
            try:
                req = urllib.request.Request(url, headers={"Range": f"bytes={s}-{e}", "User-Agent": "curl/8.0"})
                b = OPENER.open(req, timeout=45).read()
                if len(b) == exp:
                    return i, b
            except Exception:
                time.sleep(min(12, 2 ** att))
        raise RuntimeError(f"Failed chunk {i} of {dst.name}")

    with open(part, "r+b") as f:
        with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futs = [ex.submit(fetch, i) for i in pending]
            for fut in concurrent.futures.as_completed(futs):
                idx, b = fut.result()
                f.seek(idx * CHUNK)
                f.write(b)
                done.add(idx)
                dl_bytes += len(b)
                if len(done) % 8 == 0 or len(done) == n_chunks:
                    state.write_text(json.dumps({"total": total, "done": sorted(done)}), encoding="utf-8")
                    spd = dl_bytes / 1024**2 / max(0.1, time.time() - t0)
                    print(f"    {dst.name}: {len(done)*100/n_chunks:5.1f}% ({len(done)}/{n_chunks}) | {spd:5.1f} MB/s", flush=True)
    os.replace(part, dst)
    if state.exists():
        state.unlink()


def main() -> None:
    for repo, local_dir in REPOS:
        print(f"\n=== DOWNLOADING {repo} -> {local_dir} ===", flush=True)
        files = list_repo_files(repo)
        tot_gb = sum(x.get("size", 0) for x in files) / 1024**3
        print(f"Found {len(files)} files ({tot_gb:.2f} GiB total)", flush=True)
        for it in files:
            rel = it["path"]
            sz = int(it.get("size", 0))
            url = f"https://hf-mirror.com/{repo}/resolve/main/{rel}"
            dst = local_dir / rel
            if dst.exists() and dst.stat().st_size == sz and sz > 0:
                continue
            print(f"  -> {rel} ({sz/1024**2:.1f} MB)", flush=True)
            download_large(url, dst, sz)
        print(f"DONE {repo}", flush=True)

    # Copy official README webp charts into 02_assets/sources/ for video evidence
    assets_src = MODELS / "mobius-1-flash" / "assets"
    if assets_src.exists():
        for f in assets_src.iterdir():
            if f.is_file():
                (SOURCES / f.name).write_bytes(f.read_bytes())
        print(f"COPIED official assets to {SOURCES}", flush=True)
    print("\nALL_MOBIUS_DOWNLOADS_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
