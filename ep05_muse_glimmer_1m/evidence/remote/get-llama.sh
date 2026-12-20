#!/bin/bash
set -x
for u in "https://gh-proxy.com/https://github.com/ggml-org/llama.cpp/archive/af0cdb0a1e502a5610e4d44cb2047d27208f8c60.tar.gz" "https://github.com/ggml-org/llama.cpp/archive/af0cdb0a1e502a5610e4d44cb2047d27208f8c60.tar.gz"; do
  curl -sL --retry 3 -o llama.tar.gz "$u" && tar tzf llama.tar.gz >/dev/null 2>&1 && break
done
tar xzf llama.tar.gz && mv llama.cpp-* llama.cpp && ls llama.cpp | head -3 && echo LLAMA_SRC_OK
