#!/bin/bash
cd /root/autodl-tmp/glimmer
exec ./llama.cpp/build/bin/llama-server -m models/Muse-Glimmer-1.5-30B-Uncensored-Q6_K.gguf --jinja -ngl 99 -c 1048576 -np 1 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --host 127.0.0.1 --port 8080
