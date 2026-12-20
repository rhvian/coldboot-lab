#!/usr/bin/env python3
"""Multi-connection ranged downloader with resume-by-part and speed report.
Usage: download.py <url> <out> [connections]
Each connection downloads a contiguous slice to <out>.partN; existing parts
are resumed. Slices are concatenated and size-verified at the end.
"""
import os, sys, time, threading, urllib.request

url, out = sys.argv[1], sys.argv[2]
conns = int(sys.argv[3]) if len(sys.argv) > 3 else 16

req = urllib.request.Request(url, method="HEAD")
with urllib.request.urlopen(req, timeout=30) as r:
    total = int(r.headers.get("x-linked-size") or r.headers["content-length"])
print(f"total={total} bytes ({total/1e9:.2f} GB), connections={conns}", flush=True)

chunk = (total + conns - 1) // conns
done = [0] * conns
errors = []

def fetch(i):
    start, end = i * chunk, min(total, (i + 1) * chunk) - 1
    part = f"{out}.part{i}"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    done[i] = have
    if have >= end - start + 1:
        return
    try:
        r = urllib.request.Request(url, headers={"Range": f"bytes={start+have}-{end}"})
        with urllib.request.urlopen(r, timeout=60) as resp, open(part, "ab") as f:
            while True:
                buf = resp.read(1 << 20)
                if not buf:
                    break
                f.write(buf)
                done[i] += len(buf)
    except Exception as e:
        errors.append(f"part{i}: {e}")

t0 = time.time()
threads = [threading.Thread(target=fetch, args=(i,)) for i in range(conns)]
for t in threads:
    t.start()
while any(t.is_alive() for t in threads):
    time.sleep(10)
    got = sum(done)
    el = time.time() - t0
    print(f"{got/1e9:.2f}/{total/1e9:.2f} GB  {got/el/1e6:.1f} MB/s avg  elapsed {el:.0f}s", flush=True)
for t in threads:
    t.join()
if errors:
    print("ERRORS:", errors, flush=True)
    sys.exit(1)

with open(out, "wb") as dst:
    for i in range(conns):
        part = f"{out}.part{i}"
        with open(part, "rb") as src:
            while True:
                buf = src.read(1 << 22)
                if not buf:
                    break
                dst.write(buf)
        os.remove(part)
size = os.path.getsize(out)
print(f"done size={size} expected={total} match={size==total} elapsed={time.time()-t0:.0f}s", flush=True)
sys.exit(0 if size == total else 2)
