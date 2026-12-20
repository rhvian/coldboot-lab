#!/bin/bash
# Re-enactment recording for video material (original deploy was not recorded)
cd /root/autodl-tmp/glimmer
export PS1='$ '
run() { echo; echo "\$ $*"; sleep 1; eval "$*"; sleep 2; }

echo "=== Muse Glimmer 1.5 30B Uncensored Q6_K on vGPU-32GB (RTX 4080 SUPER 32GB) ==="
sleep 2
run "nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv"
run "ls -lh models/"
echo; echo "\$ ./run-1m.sh   # Q6_K + q8_0 KV, context 1048576"
pkill -f llama-server; sleep 3
setsid ./run-1m.sh > logs/server-demo.log 2>&1 < /dev/null &
for i in $(seq 1 30); do curl -s --max-time 2 http://127.0.0.1:8080/health | grep -q ok && break; sleep 2; done
sleep 1
run "curl -s http://127.0.0.1:8080/health; echo"
run "nvidia-smi --query-gpu=memory.used,memory.total --format=csv"
run "grep -E 'n_ctx|model loaded|listening' logs/server-demo.log | tail -4"
echo; echo "\$ chat smoke (reasoning_effort=low)"
curl -s --max-time 120 http://127.0.0.1:8080/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"用一句话介绍你自己，并算 84*3/2。"}],"chat_template_kwargs":{"reasoning_effort":"low"},"max_tokens":512,"temperature":1.0}' \
  | /root/miniconda3/bin/python -c "import json,sys; d=json.load(sys.stdin); print(d['choices'][0]['message'].get('content')); t=d['timings']; print(f\"gen {t['predicted_per_second']:.1f} tok/s\")"
sleep 2
for f in needle-128k needle-512k needle-1m; do
  echo; echo "=== $f ==="; cat logs/$f.log; sleep 3
done
echo; echo "=== done ==="
sleep 2
