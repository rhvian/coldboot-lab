#!/usr/bin/env bash
# Muse Glimmer 1.5 30B Uncensored GGUF — AutoDL 部署包（2026-12-20 备好，未上机验证）
# 用法:
#   ./deploy.sh preflight                 # 环境预检（不下载、不编译）
#   ./deploy.sh download q6               # 无卡阶段下载+校验（q5|q6|q8，含 mmproj BF16）
#   ./deploy.sh build                     # 编译 llama.cpp（作者实测 commit）
#   ./deploy.sh serve vgpu32-q6-vision    # 启动服务（见 README 档位表）
#   ./deploy.sh smoke                     # 文本冒烟（服务须已启动）
set -euo pipefail

REPO="AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF"
REV="8ef2a4b676103e8541a885c86f28203a9b0e49d4"   # 2026-12-20 HF API 实查 main
LLAMA_COMMIT="af0cdb0a1e502a5610e4d44cb2047d27208f8c60"  # 模型卡作者实测 commit
WORK="${WORK:-/root/autodl-tmp/glimmer}"
MODELS="$WORK/models"
PORT="${PORT:-8080}"

# 文件名|字节|sha256（HF API blobs=true 实查）
declare -A FILES=(
  [q5]="Muse-Glimmer-1.5-30B-Uncensored-Q5_K_M.gguf|19811400416|5a2784cd68d257d42f2507a78ca6da02e13106ccd9dd054e3f64fc8d730878a1"
  [q6]="Muse-Glimmer-1.5-30B-Uncensored-Q6_K.gguf|22867239904|090ef24490baf0a13ce916e9e9f0144fe0bd451981b9f0e3cb3a27e76b498ef4"
  [q8]="Muse-Glimmer-1.5-30B-Uncensored-Q8_0.gguf|29612982752|804a11de4dda3d941ff43a3e3fb279288d0d5cf27a92a1e0624ec807b3dd20d7"
  [mmproj]="mmproj-Muse-Glimmer-1.5-30B-Uncensored-BF16.gguf|3852786720|96ae317bb6741636efe642451abe709c223b6d435977b0ba3134e0483ad2f057"
)

preflight() {
  echo "== GPU =="; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv 2>/dev/null || echo "无 GPU（无卡阶段正常）"
  echo "== CPU/内存 =="; lscpu | grep -E 'Model name|^CPU\(s\):' || true; free -h | head -2
  echo "== 磁盘（数据盘须 >=40GB 空闲，Q6+mmproj 共 26.7GB）=="; df -h "$WORK" 2>/dev/null || df -h /root/autodl-tmp /root 2>/dev/null || df -h .
  echo "== 工具链 =="
  for t in git cmake nvcc curl aria2c python3 ffmpeg; do
    printf '%-8s ' "$t"; command -v "$t" >/dev/null && "$t" --version 2>/dev/null | head -1 || echo "缺失"
  done
  echo "注: nvcc 缺失=镜像无 CUDA devel，换带 CUDA 的镜像再 build；aria2c 缺失会自动退回 curl 断点续传。"
}

# 测速选源：各拉 16MB，低于 10MB/s 的源直接淘汰（用户硬规矩）
pick_source() {
  local file="$1" best="" best_speed=0
  for host in huggingface.co hf-mirror.com; do
    local url="https://$host/$REPO/resolve/$REV/$file"
    local speed
    speed=$(curl -sL --max-time 30 -r 0-16777215 -o /dev/null -w '%{speed_download}' "$url" 2>/dev/null || echo 0)
    speed=${speed%.*}
    echo "测速 $host: $((speed/1024/1024)) MB/s" >&2
    if [ "$speed" -gt "$best_speed" ]; then best_speed=$speed; best=$host; fi
  done
  if [ "$best_speed" -lt 10485760 ]; then
    echo "警告: 两源都 <10MB/s，先换线路/时段再下，别让计费耗在下载上。" >&2
  fi
  echo "$best"
}

download_one() {
  local key="$1" spec="${FILES[$key]}"
  local file size sha
  IFS='|' read -r file size sha <<<"$spec"
  mkdir -p "$MODELS"
  if [ -f "$MODELS/$file" ] && [ "$(stat -c%s "$MODELS/$file")" = "$size" ]; then
    echo "已存在且大小对: $file"
  else
    local host; host=$(pick_source "$file")
    local url="https://$host/$REPO/resolve/$REV/$file"
    echo "下载 $file ($((size/1024/1024/1024)) GiB) via $host"
    if command -v aria2c >/dev/null; then
      aria2c -x 8 -s 8 -k 1M -c --file-allocation=none -d "$MODELS" -o "$file" "$url"
    else
      curl -L -C - --retry 5 -o "$MODELS/$file" "$url"
    fi
  fi
  echo "校验 sha256: $file"
  (cd "$MODELS" && echo "$sha  $file" | sha256sum -c -)
}

download() {
  local q="${1:-q6}"
  case "$q" in q5|q6|q8) ;; *) echo "量化档只支持 q5|q6|q8"; exit 1;; esac
  download_one "$q"
  download_one mmproj
  echo "下载+校验完成。无卡阶段到此为止，加卡后跑 build + serve。"
}

build() {
  command -v nvcc >/dev/null || { echo "无 nvcc，换 CUDA devel 镜像"; exit 1; }
  mkdir -p "$WORK"; cd "$WORK"
  [ -d llama.cpp ] || git clone https://github.com/ggml-org/llama.cpp
  cd llama.cpp
  git fetch --depth 1 origin "$LLAMA_COMMIT" 2>/dev/null || git fetch origin
  git checkout "$LLAMA_COMMIT"
  # GGML_CUDA_FA_QUANTS 带 q8_0-q8_0，1M 档的 q8 KV 缓存要用
  cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON \
    -DGGML_CUDA_FA_QUANTS="f16-f16;bf16-bf16;q8_0-q8_0" \
    -DLLAMA_CURL=OFF
  cmake --build build -j"$(nproc)" --target llama-server llama-bench
  ./build/bin/llama-server --version
}

serve() {
  local profile="${1:-vgpu32-q6-vision}"
  local bin="$WORK/llama.cpp/build/bin/llama-server"
  [ -x "$bin" ] || { echo "先跑 build"; exit 1; }
  local q6="$MODELS/Muse-Glimmer-1.5-30B-Uncensored-Q6_K.gguf"
  local q5="$MODELS/Muse-Glimmer-1.5-30B-Uncensored-Q5_K_M.gguf"
  local q8="$MODELS/Muse-Glimmer-1.5-30B-Uncensored-Q8_0.gguf"
  local mm="$MODELS/mmproj-Muse-Glimmer-1.5-30B-Uncensored-BF16.gguf"
  # Meta 官方采样: temp 1.0 / top-p 0.95 / top-k 64；llama.cpp 默认 min-p 0.05 须关
  local common=(--jinja -ngl 99 -np 1 -fa on --host 127.0.0.1 --port "$PORT"
                --temp 1.0 --top-p 0.95 --top-k 64 --min-p 0 --metrics)
  case "$profile" in
    vgpu32-q6-vision|5090-q6-vision)
      exec "$bin" -m "$q6" --mmproj "$mm" --image-max-tokens 4096 -c 65536 "${common[@]}" ;;
    vgpu32-q6-1m|5090-q6-1m)
      # 1M: Q6 21.3GiB + q8 KV 6.5GiB ≈ 27.8GiB，不带视觉
      exec "$bin" -m "$q6" -c 1048576 --cache-type-k q8_0 --cache-type-v q8_0 \
        -b 2048 -ub 512 "${common[@]}" ;;
    4090-24-q5-vision)
      exec "$bin" -m "$q5" --mmproj "$mm" --image-max-tokens 4096 -c 65536 "${common[@]}" ;;
    4090-48-q8-vision-1m)
      # Q8 27.6 + mmproj 3.6 + FP16 KV 13 ≈ 44.2GiB；OOM 就改 q8 KV
      exec "$bin" -m "$q8" --mmproj "$mm" --image-max-tokens 4096 -c 1048576 \
        -b 2048 -ub 512 "${common[@]}" ;;
    *) echo "未知档位: $profile（见 README）"; exit 1 ;;
  esac
}

smoke() {
  # reasoning_effort 默认 xhigh 很烧 token，冒烟显式 low；max_tokens 必设
  curl -s "http://127.0.0.1:$PORT/v1/chat/completions" \
    -H 'Content-Type: application/json' \
    -d '{"messages":[{"role":"user","content":"用一句话介绍你自己，并算 84*3/2。"}],
         "chat_template_kwargs":{"reasoning_effort":"low"},
         "max_tokens":512,"temperature":1.0,"top_p":0.95,"top_k":64}' \
    | python3 -c 'import json,sys; d=json.load(sys.stdin); m=d["choices"][0]["message"]; print("content:",m.get("content")); print("usage:",d.get("usage"))'
}

case "${1:-preflight}" in
  preflight) preflight ;;
  download) download "${2:-q6}" ;;
  build) build ;;
  serve) serve "${2:-vgpu32-q6-vision}" ;;
  smoke) smoke ;;
  *) echo "用法: $0 preflight|download [q5|q6|q8]|build|serve <档位>|smoke"; exit 1 ;;
esac
