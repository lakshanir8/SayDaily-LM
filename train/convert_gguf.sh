#!/usr/bin/env bash
# merged/ -> model.gguf (Q4_K_M). Then: gh release create model-v1 model.gguf --title "Fine-tuned v1" --notes "..."
set -e
[ -d llama.cpp ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp
pip install -q -r llama.cpp/requirements.txt
python llama.cpp/convert_hf_to_gguf.py merged --outfile model-f16.gguf --outtype f16
cmake -B build -S llama.cpp && cmake --build build --target llama-quantize -j
./build/bin/llama-quantize model-f16.gguf model.gguf Q4_K_M
ls -lh model.gguf
