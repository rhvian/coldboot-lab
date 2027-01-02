import json
import os
import subprocess
import time
from pathlib import Path

BASE_JSON = Path(r"<EP13_DIR>\02_assets\bench_results\env_baseline.json")
d = json.loads(BASE_JSON.read_text(encoding="utf-8"))

wsl_mem = subprocess.check_output(
    ["wsl", "-d", "<WSL_DISTRO>", "--", "free", "-m"],
    text=True,
)
mem_line = [ln for ln in wsl_mem.splitlines() if ln.startswith("Mem:")][0]
d["wsl2_ram_gb"] = round(int(mem_line.split()[1]) / 1024, 2)

buf = os.urandom(16 * 1024 * 1024)
io = {}
for name, root in [
    ("C_nvme", Path(r"<NVME_TMP_MODELS>")),
    ("G_storage", Path(r"<EP13_DIR>\02_assets\bench_results")),
]:
    root.mkdir(parents=True, exist_ok=True)
    f = root / "_ep13_io_probe.tmp"
    t0 = time.perf_counter()
    with f.open("wb") as fp:
        for _ in range(8):
            fp.write(buf)
        fp.flush()
        os.fsync(fp.fileno())
    tw = time.perf_counter() - t0
    t1 = time.perf_counter()
    _ = f.read_bytes()
    tr = time.perf_counter() - t1
    f.unlink(missing_ok=True)
    io[name] = {"write_mb_s": round(128.0 / tw, 1), "read_mb_s": round(128.0 / tr, 1)}

d["disk_io_128mb"] = io
BASE_JSON.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(d, indent=2, ensure_ascii=False))
