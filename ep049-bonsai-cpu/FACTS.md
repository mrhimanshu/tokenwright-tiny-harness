# EP049 FACTS (checked 6 Dec 2026, 22:00–22:40 UTC)

## Story
- AlphaSignal Sunday Deep Dive, Sun 6 Dec 2026 15:36 UTC, by Ben Dickson: "How local coding agents are breaking the 4-bit wall".
  Three Qwen3.8-based releases: NariQ (Nari Labs, PTQ 3.0/2.5 bits), Ternary Bonsai 2.5 27B (PrismML), Edge0-145B (MoE, tiered memory).
  Claim in the email: "Below 4 bits, the models start to fail on long-horizon tasks" (compounding error over ~150 tool calls); Bonsai 2.5 recovers it.
  Email advice: "Use sub-2-bit ternary models like Bonsai 2.5 for 8 to 12 GB memory limits" and "Evaluate inside your own agent harness".

## Ternary Bonsai 2.5 27B (primary: HF model card prism-ml/Ternary-Bonsai-2.5-27B-GGUF, published 24 Nov 2026; whitepaper in github.com/PrismML-Eng/Bonsai-demo)
- Base Qwen/Qwen3.8-27B. 27.36B params total (24.35B language + 0.47B vision + 2.54B embed/head). Hybrid attention (~75% linear / 25% full). 262K context.
- Weights exactly ternary {-1, 0, +1}, one FP16 scale per 128 weights, in a blockwise Hadamard-rotated basis. 1.76 bits/weight, 5.93 GB (PTQ1_0) vs 53.8 GB FP16 ("~9x smaller").
- File we used: Ternary-Bonsai-2.5-27B-PTQ1_0.gguf, 5,993,834,848 bytes, sha256 929560ec…dbbe = HF LFS oid (verified).
- Packings: PTQ1_0 (5.99 GB, PrismML fork only), PQ2_0 (7.25 GB, fork), Q2_0 (7.67 GB, stock llama.cpp b11556+; older builds "load Q2_0 without any warning and produce garbage").
  PTQ1_0 is "under upstream review (#29672 for the format and CPU)".
- Card claims (all thinking mode, effort xhigh): tool calling avg of 5 suites 77.2 vs FP16 77.7; DeepSWE 0.0 (Bonsai 2) → 27.0 (FP16 30.1);
  SWE-bench Verified 60.8 → 75.6 (FP16 80.6); Terminal-Bench 2.1 52.8 → 60.1 (FP16 70.8); general avg 82.1 vs 84.3.
- Speed table on the card: GPUs only + Apple M4/M5 Pro, a Core Ultra laptop (integrated GPU, SYCL) and a Galaxy S26 Ultra NPU. NO CPU-only numbers.
  RTX 4090 PTQ1_0: decode 112 tok/s, prefill 3452 tok/s (pp2048). Galaxy S26 Ultra NPU: decode 6.34 (8.79 with MTP), prefill 137.
- Card: "Runs on laptops", "On-device and offline agents"; backends list "llama.cpp (CUDA, Metal, CPU, SYCL)". BACKEND-SUPPORT.md: CPU ✅ for PTQ1_0, "CPU optimizations vary by architecture… No new hardware tests were run for this table."
- Reasoning efforts xhigh (default) / medium; "low" not supported. Chat template also accepts enable_thinking=false (writes an empty think block).
- Instruct (non-thinking) sampling on the card: temp 0.7, top_p 0.8, top_k 20, min_p 0, presence_penalty 1.5.
- License Apache 2.0.

## Runtime we used
- PrismML-Eng/llama.cpp release prism-b12303-ba8becb (4 Dec 2026), llama-…-bin-ubuntu-x64.tar.gz, sha256 918384b7…343e = GitHub asset digest (verified). CPU only.
- Machine: Quill cloud box, AMD EPYC 9354P (AVX-512, VNNI, BF16), container capped at 3.6 CPUs (cgroup cpu.max 360000/100000), 11 GB RAM cap, no GPU.

## Other two (not tested; too big for the box)
- NariQ: nari-labs/Qwen3.8-27B-NariQ-GGUF (25 Nov 2026): 3.0 bpw 10.1 GB / 2.5 bpw 8.4 GB; DeepSWE 47 & 46 tasks vs BF16 44 (email).
- Edge0-145B: needs 106.3 GB NVMe, 23.1 GiB VRAM, 31.3 GiB RAM (email); 91.7 tok/s agent decode on one RTX 4090.

## Competition (youtube_search "Bonsai 2.5 27B", since 29 Nov): 15+ videos, all on GPUs (3060, 4090, P100) or Macs (16 GB M1 Pro). None CPU-only.
