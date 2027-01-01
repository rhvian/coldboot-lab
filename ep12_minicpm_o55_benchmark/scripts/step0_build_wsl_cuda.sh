#!/bin/bash
set -e
export PATH="/usr/local/cuda-12.8/bin:/usr/local/bin:/usr/bin:/bin"
export LD_LIBRARY_PATH="/usr/local/cuda-12.8/lib64:${LD_LIBRARY_PATH:-}"

SRC="/path/to/ep12_minicpm_o55/02_assets/llama_cpp_omni"
OUT="/path/to/ep12_minicpm_o55/02_assets/llama_omni_bin_linux"
BUILD="/tmp/llama_omni_cuda_build"

mkdir -p "$OUT"
rm -rf "$BUILD"
mkdir -p "$BUILD"

echo "=== WSL2 CUDA TOOLCHAIN ==="
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
nvcc --version | tail -n 2
g++ --version | head -n 1

echo "=== CMAKE CONFIGURE (Ninja + CUDA sm_75) ==="
cmake -G Ninja -S "$SRC" -B "$BUILD" \
  -DCMAKE_BUILD_TYPE=Release \
  -DGGML_CUDA=ON \
  -DCMAKE_CUDA_ARCHITECTURES=75 \
  -DLLAMA_CURL=OFF \
  -DLLAMA_BUILD_TESTS=OFF

echo "=== BUILD llama-omni-server & llama-omni-cli ==="
T0=$(date +%s)
cmake --build "$BUILD" --target llama-omni-server llama-omni-cli -j 12
T1=$(date +%s)
echo "=== BUILD_SUCCESS in $((T1 - T0))s ==="

cp -v "$BUILD/bin/llama-omni-server" "$BUILD/bin/llama-omni-cli" "$OUT/"
cp -v "$BUILD/bin/"*.so* "$OUT/" 2>/dev/null || true
ls -lh "$OUT/"
"$BUILD/bin/llama-omni-server" --help | grep -E "moe-slot-bank|moe-decode-window|ctx-size|omni" | head -n 20
