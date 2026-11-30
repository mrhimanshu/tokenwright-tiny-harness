# EP042 FACTS (checked 30 Nov 2026, 22:00–22:20 UTC)

## The story
- AlphaSignal, Mon 30 Nov 2026 14:05 UTC, Top Model #1 (3,766 likes): "Alibaba Drops Official Qwen2.5 GGUF Builds With 800K Downloads Already".
  Claims: "Alibaba just dropped official GGUF builds of Qwen2.5-1.5B-Instruct", "already has 800K downloads", sizes Q2_K 753 MB ("quality takes a hit"),
  Q4_K_M 1.12 GB ("best starting point"), Q8_0 1.89 GB ("sharpest output"); "ollama run hf.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M ...
  exposes an OpenAI-compatible API on port 8080"; "handles classification, document summarization, and structured data extraction well"; Apache 2.0.

## Primary source: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF (HF API, 30 Nov 2026)
- Repo created **17 Sep 2024**, last modified 20 Sep 2024 → it is **over two years old**, not "just dropped".
- downloads (HF "last 30 days" counter) = **821,465**; downloadsAllTime = **4,216,435**. So 800K is one month's downloads.
- Files (bytes, sha256 from HF LFS, our downloads match):
  - q2_k 752,880,160 (5ede348e…3b) · q4_k_m 1,117,320,736 (6a1a2eb6…7e) · q8_0 1,894,532,128 (d7efb072…63) · fp16 3,560,416,288.
  - Sizes in the newsletter are right (753 MB / 1.12 GB / 1.89 GB).
- Model card: 1.54B params (1.31B non-embedding), 28 layers, GQA 12 Q / 2 KV heads, context 32,768, gen 8,192; quants q2_K, q3_K_M, q4_0, q4_K_M, q5_0, q5_K_M, q6_K, q8_0. License Apache 2.0 (true).
- Qwen2.5 blog / citation: September 2024.
- generation_config.json of Qwen2.5-1.5B-Instruct: temperature 0.7, top_p 0.8, top_k 20, repetition_penalty 1.1.

## Port fact check
- Ollama's own docs/README use http://localhost:**11434** (README line 95, docs/api.md). Port 8080 is llama.cpp's llama-server (tools/server/README: LLAMA_ARG_PORT 8080).
  So "ollama run … exposes an OpenAI-compatible API on port 8080" is wrong: Ollama serves on 11434 (OpenAI-compatible under /v1).

## Our comparison baseline
- EP041 (30 Nov 2026, our runs): the same 300 items (SST-2, banking77, ANLI R3 × 100) and the same prompt on Claude Haiku 5.5, 3 reps:
  default 79.3% (sst2 95.0 · banking77 87.0 · anli 56.0), thinking off 79.2% (94.3 · 82.0 · 61.3), $0.06 / $0.04 per 1,000 calls, median ~0.8 s.

## Competition (youtube_search, published after 23 Nov 2026)
- "Qwen2.5 1.5B GGUF": 0 videos on this model; nearby: generic local-AI explainers. "quantization Q2 Q4 Q8 test": 1 Wan 2.2 GGUF timing video (GPU, video model). No Q2 vs Q4 vs Q8 accuracy test on this model.
