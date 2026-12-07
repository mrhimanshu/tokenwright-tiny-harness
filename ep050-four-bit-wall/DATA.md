# EP050 DATA: the "4-bit wall", measured token by token (our runs, 7 Dec 2026, 06:00–08:25 UTC)

Machine: Quill cloud server (AMD EPYC 9354P, AVX-512), container capped at 3.6 CPUs / 11.8 GB, shared with other jobs, no GPU.
Host CPU steal 58–68% (vmstat st) for most of the morning, and a Chokepoint render ran until ~08:50 UTC.
Model: Qwen3-4B, official GGUF repo Qwen/Qwen3-4B-GGUF (Apache-2.0):
| file | size | bits/weight (size×8 ÷ 4.02B) | source | sha256 |
|---|---|---|---|---|
| Qwen3-4B-Q8_0.gguf | 4,280,404,704 | 8.51 | official | 8c2f07f2…3300 (= HF LFS oid) |
| Qwen3-4B-Q4_K_M.gguf | 2,497,280,256 | 4.97 | official | 7485fe6f…fdf5 (= HF LFS oid) |
| Qwen3-4B-Q3_K_M.gguf | 2,075,617,504 | 4.13 | `llama-quantize --allow-requantize` from Q8_0 | made by us |
| Qwen3-4B-Q2_K.gguf | 1,669,499,104 | 3.32 | `llama-quantize --allow-requantize` from Q8_0 | made by us |
Runtime: llama.cpp (PrismML fork build prism-b12303-ba8becb, binaries sha256-verified in EP049; stock GGUF types), CPU, 2 threads, nice 10.
Note: llama.cpp's names are not bits per weight. "Q2_K" averages 3.3 bits (embeddings/output and some tensors stay higher), "Q3_K_M" 4.1, "Q4_K_M" 5.0.

## 1. Plan A (agent runs at each size) was abandoned: speed
- llama-bench, tg16, while another job rendered + host steal ~65%: Q8_0 0.44 tok/s (1 thread), 0.31 (2 threads); Q4_K_M 1.13 (1t), 2.86 then 0.51 (2t), 0.14 (3t).
- Server pilot (Q8_0): one GSM8K question (135 prompt tokens) still unfinished after 500 s (~0.2 tok/s); stopped. Batch (40 Qs + 6 agent runs per size) would have taken > 8 h.
- No agent-task or GSM8K-accuracy result was collected. (single_turn.py / run_agent.py / batch.sh are in the folder, unused.)

## 2. Plan B: next-token agreement vs the 8-bit model (llama-perplexity --kl-divergence)
Texts (kld/chat.txt, kld/agent.txt, ~2,030 tokens each, Qwen3 ChatML layout, built by make_texts.py):
- chat = GSM8K test questions 0–11 with their reference worked solutions (human-written).
- agent = EP049 agent transcripts (Ternary Bonsai 2.5 27B, a Qwen3.8-based model, tiny harness v2: system prompt, task, tool-call JSON, tool outputs = code + test runs): t3_page run 2, then t4_cli run 2 (cut at the token budget).
Settings: -c 512 -b 512; llama.cpp scores the second half of each 512-token chunk. Reference logits from Q8_0 (kld/base_*.bin).
Chat: 4 chunks = 1,020 scored tokens. Agent: the reference pass was interrupted by a server restart after 3 chunks, so the agent comparisons cover 3 chunks = 765 scored tokens
(the tool then stops with "failed reading log-probs for chunk 3"; the cumulative stats printed after chunk 3 are used).

| text | 5.0 bpw (Q4_K_M) | 4.1 bpw (Q3_K_M) | 3.3 bpw (Q2_K) |
|---|---|---|---|
| chat: same top token | 91.67 ± 0.87 % | 90.59 ± 0.92 % | 81.47 ± 1.22 % |
| agent: same top token | 90.98 ± 1.04 % | 87.19 ± 1.21 % | 78.17 ± 1.50 % |
| chat: mean KLD | 0.112 | 0.157 | 0.449 |
| agent: mean KLD | 0.229 | 0.373 | 0.800 |
| agent / chat KLD | 2.0× | 2.4× | 1.8× |
- The wall: on chat, 5.0 → 4.1 bpw costs 1.1 points of agreement; 4.1 → 3.3 bpw costs 9.1 more. On agent text 3.8 then 9.0.
- Agent text vs chat at the same size: 0.7 / 3.4 / 3.3 points lower agreement, but ~2× the KL divergence (less sure, more often).
- Fork arithmetic used in the video (rough): Q8_0's greedy GSM8K answer = 111 tokens (gen_demo.jsonl) × 18.5% ≈ 20; EP049 agent task output ≈ 480–500 tokens × 21.8% ≈ 110.
  A "fork" = a position where the squeezed model's top next token differs from the 8-bit model's. Not necessarily an error.

## 3. Greedy demo (incomplete)
gen_demo.jsonl: only Q8_0 finished (math answer 18 correct, 111 tokens, 499 s; slugify code 69 tokens, 418 s — it maps the apostrophe to "-", so "What's" fails, the same
trap Bonsai looped on in EP049). Stopped before the smaller sizes to free the CPU for rendering; not used in the video.

## Caveats
One small model (4B), two short texts, < 1,100 scored tokens each; Q3/Q2 made by requantizing the official 8-bit file (not from BF16); the reference is Q8_0, not BF16;
the chat text is human-written while the agent text is model-written + tool output (higher perplexity: ~7 vs ~3.5), so the two texts differ in more than "agent vs math".
Token agreement is not task success. The paper's numbers (AIME / DeepSWE, ≤ 72%) are Nari Labs', for Qwen3.8-27B.
