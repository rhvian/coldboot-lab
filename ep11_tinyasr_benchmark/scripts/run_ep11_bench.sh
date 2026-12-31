#!/bin/bash
set -e
export PATH="/root/.cargo/bin:/usr/local/bin:/usr/bin:/bin"

ROOT="<EP11_ROOT>"
SRC="$ROOT/02_assets/tinyasr_src"
MOD="$ROOT/02_assets/models"
FIX="$ROOT/02_assets/fixtures"
RES="$ROOT/02_assets/bench_results"
BUILD="/tmp/tinyasr_ep11_build"

mkdir -p "$RES"
exec > >(tee "$RES/run_ep11_log.txt") 2>&1
rm -rf "$BUILD"
cp -r "$SRC" "$BUILD"

echo "========================================================================"
echo "  EP11 TinyASR (Telegram 36MB INT4) Local CPU Benchmark"
echo "  CPU: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)"
echo "  Model: zh.tzf.gz ($(ls -lh "$MOD/zh.tzf.gz" | awk '{print $5}')) -> zh.tzf ($(ls -lh "$MOD/zh.tzf" | awk '{print $5}'))"
echo "========================================================================"

echo ""
echo "[STAGE 1/5] Compiling official unmodified TinyASR (zero dependencies) ..."
cd "$BUILD"
T0=$(date +%s.%N)
cargo build --release --features c-api 2>&1 | tail -n 6
T1=$(date +%s.%N)
echo "  -> Official Rust staticlib built in $(python3 -c "print(f'{$T1-$T0:.2f}s')")"
gcc -O2 -I include "$ROOT/00_scripts/tinyasr_bench.c" target/release/libtinyasr.a -lpthread -ldl -lm -o "$BUILD/tinyasr_orig"
ls -lh target/release/libtinyasr.a "$BUILD/tinyasr_orig"

echo ""
echo "[STAGE 2/5] Official Unmodified TinyASR (1 thread, default Silero VAD) ..."
for item in "real6:real6.raw" "host_ref:host_ref.raw" "tts60:tts60.raw" "ep10_60_orig:ep10_indextts60.raw"; do
    tag="${item%%:*}"
    fn="${item##*:}"
    echo ">>> TEST [ORIG]: $tag ($fn)"
    "$BUILD/tinyasr_orig" "$MOD/zh.tzf" "$FIX/$fn" "$MOD/silero_vad.onnx" 1 "$RES/out_${tag}.jsonl"
done

echo ""
echo "[STAGE 3/5] Silero VAD Forensics: logging VAD probs & bypassing VAD ..."
python3 - <<'PY'
from pathlib import Path
p = Path("/tmp/tinyasr_ep11_build/src/file.rs")
src = p.read_text(encoding="utf-8")
old = """                let p = self.m.vad.chunk(&mut self.vad, chunk);
                self.vad_in = p > vad_on || (self.vad_in && p > vad_off);"""
new = """                let p = self.m.vad.chunk(&mut self.vad, chunk);
                static VAD_CNT: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
                static VAD_GT50: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
                static VAD_GT10: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
                static VAD_MAX: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
                let c = VAD_CNT.fetch_add(1, std::sync::atomic::Ordering::Relaxed) + 1;
                if p > 0.5 { VAD_GT50.fetch_add(1, std::sync::atomic::Ordering::Relaxed); }
                if p > 0.1 { VAD_GT10.fetch_add(1, std::sync::atomic::Ordering::Relaxed); }
                let pb = p.to_bits();
                let mut cur = VAD_MAX.load(std::sync::atomic::Ordering::Relaxed);
                while f32::from_bits(cur) < p {
                    match VAD_MAX.compare_exchange_weak(cur, pb, std::sync::atomic::Ordering::Relaxed, std::sync::atomic::Ordering::Relaxed) {
                        Ok(_) => break,
                        Err(x) => cur = x,
                    }
                }
                if c % 500 == 0 {
                    eprintln!("  [VAD_DIAG] chunks={} | p>0.5: {} | p>0.1: {} | max_p={:.4}",
                        c,
                        VAD_GT50.load(std::sync::atomic::Ordering::Relaxed),
                        VAD_GT10.load(std::sync::atomic::Ordering::Relaxed),
                        f32::from_bits(VAD_MAX.load(std::sync::atomic::Ordering::Relaxed)));
                }
                self.vad_in = true;"""
assert old in src, "VAD patch anchor not found!"
p.write_text(src.replace(old, new, 1), encoding="utf-8")
print("  -> Patched src/file.rs with VAD telemetry + bypass (self.vad_in = true)")
PY
cargo build --release --features c-api 2>&1 | tail -n 4
gcc -O2 -I include "$ROOT/00_scripts/tinyasr_bench.c" target/release/libtinyasr.a -lpthread -ldl -lm -o "$BUILD/tinyasr_novad"

echo ">>> TEST [NOVAD + VAD_DIAG]: tts60.raw (EP02 TTS 60s)"
"$BUILD/tinyasr_novad" "$MOD/zh.tzf" "$FIX/tts60.raw" "$MOD/silero_vad.onnx" 1 "$RES/out_tts60_novad.jsonl"
echo ">>> TEST [NOVAD + VAD_DIAG]: ep10_indextts60.raw (EP10 IndexTTS-2 60s)"
"$BUILD/tinyasr_novad" "$MOD/zh.tzf" "$FIX/ep10_indextts60.raw" "$MOD/silero_vad.onnx" 1 "$RES/out_ep10_60_novad.jsonl"

echo ""
echo "[STAGE 4/5] CPU Thread Scaling (1 / 2 / 4 / 8 threads) on 6m03s Long Audio ..."
SCALE_BIN="$BUILD/tinyasr_orig"
SCALE_TAG="orig"
if [ ! -s "$RES/out_ep10_60_orig.jsonl" ]; then
    echo "  -> Note: default VAD skipped EP10 TTS; switching Stage 4 to tinyasr_novad for real Zipformer scaling."
    SCALE_BIN="$BUILD/tinyasr_novad"
    SCALE_TAG="novad"
fi
for th in 1 2 4 8; do
    echo ">>> TEST [${SCALE_TAG}, ${th}T]: ep10_indextts_full.raw (363.4s)"
    "$SCALE_BIN" "$MOD/zh.tzf" "$FIX/ep10_indextts_full.raw" "$MOD/silero_vad.onnx" "$th" "$RES/out_ep10_full_${SCALE_TAG}_${th}t.jsonl"
done

echo ""
echo "[STAGE 5/5] Exact Chinese CER Scoring vs EP10 Ground Truth ..."
python3 "$ROOT/00_scripts/score_ep11_cer.py" "$ROOT"

echo ""
echo "========================================================================"
echo "  ALL EP11 TINYASR BENCHMARKS COMPLETE!"
echo "========================================================================"
