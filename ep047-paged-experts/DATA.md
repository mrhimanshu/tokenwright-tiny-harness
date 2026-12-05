# EP047 DATA: do MoE models really keep reusing the same experts? (my runs, 5 Dec 2026, 22:37–23:05 UTC)

Code: lab/trace.py (record routing), lab/analyse.py (cache replay) · raw: lab/traces/*.npz (every top-8 choice), lab/gens.json (the answers),
lab/results.jsonl (per prompt × layer rows) · summary: lab/summary.json, lab/analyse.txt · heat map sample: lab/heat.json.

## Setup
- Model: IBM Granite 3.1 1B-A400M Instruct (official HF repo, sha256 checked), 24 MoE layers × 32 experts, top-8 per token, no shared experts.
  CPU, PyTorch 2.15.0 (CPU), transformers 5.26.0, fp32, 1 thread (3 threads were 8x slower on this shared, throttled box).
- 16 prompts, 4 workloads × 4: prose (stories/letters), code (Python/JS/SQL), math (step-by-step), multilingual (FR/ES/DE/JA). lab/prompts.json.
- Answers: greedy, up to 400 new tokens, one batched generate call (19 min). 6,295 answer tokens, 1,606 prompt tokens.
- Routing: one forward pass over prompt + the model's own answer with a hook on every router. In a causal model the expert choice at
  position t only depends on tokens ≤ t, so this equals the choices made while writing the answer token by token.
  1,505,856 routing decisions recorded (prompt + answer, 24 layers × 8).
- Cache replay = SGLang Paged Experts' default policy: K experts per layer resident, LRU eviction (never evicting an expert the current
  token needs), warmed by the prompt, misses counted over the answer. Baselines: uniform random routing (same top-8, same lengths),
  Belady's optimal cache (knows the future), frozen hot set (top-K by frequency).
- This is NOT SGLang and NOT a GPU. It tests the property the trick depends on ("consecutive tokens keep returning to the same experts").

## 1. Do consecutive tokens reuse experts?
- Share of a token's 8 experts that the previous token also used: **46.6%** (random routing: 25%). prose 44.9%, code 42.8%, math 50.6%, multilingual 48.0%.
- By layer: lowest layer 0 (30%) and layer 4 (34%), highest layers 1–2 (56%) and 13 (54%).
- Example (prose1, layer 12): processing " qu|aint| co|ast|al| v|illage" the token reuses 6–7 of the previous token's 8 experts; on " of" it reuses 0.
- Reuse distance (accesses until an expert comes back): median **14** (random: 23), p90 60, p99 247. (LMSYS, Qwen3-Next: median 22, p99 4,723.)

## 2. LRU cache: miss rate vs experts kept per layer (all 16 prompts)
| K of 32 resident | LRU miss | random routing | Belady (optimal) | "concentration" (random ÷ LRU) | copies per token (24 layers) |
|---|---|---|---|---|---|
| 8 (25%) | 53.4% | 75.0% | 53.4% | 1.4x | 102.6 |
| 12 (38%) | 38.6% | 62.5% | – | 1.6x | 74.1 |
| 16 (50%) | **25.0%** | 50.0% | 14.5% | **2.0x** | 48.1 |
| 20 (63%) | 14.5% | 37.5% | – | 2.6x | 27.8 |
| 24 (75%) | **6.8%** | 25.0% | 3.1% | **3.7x** | 13.1 |
| 28 (88%) | 1.9% | 12.5% | – | 6.4x | 3.7 |
By workload at K=16: prose 29.9%, code 23.1%, math 20.4%, multilingual 26.6%.

Their numbers (LMSYS blog, 2 Dec 2026), same "random ÷ measured" ratio: Qwen3-30B GPTQ 91/128 (71% resident) **36x**; Qwen3-30B FP8 44/128 (34%) 6.6x;
Qwen3-Next 99/512 (19%) 6.5x. Mine at similar residency: 75% → 3.7x, 38% → 1.6x, 25% → 1.4x. **Same direction, roughly 4–10x weaker** on this 32-expert model.
(Their blog's miss rates may include on-demand pre-copy effects for some rows; Figure 4 "before pre-copy" Qwen3-30B GPTQ K=16/128: 41.1% vs 87.5% random = 2.1x.)

## 3. Pinned hot set vs a cache that follows the workload (hit rate, mean over 16 prompts)
| K | LRU (follows) | frozen, fitted on the same answer (cheating: knows it) | frozen, fitted on other prompts of the same kind | frozen, fitted on the other 3 kinds |
|---|---|---|---|---|
| 12 | 61.4% | 67.8% | 65.1% | 53.5% |
| 16 | 75.0% | 80.0% | 77.4% | **66.4%** |
| 20 | 85.5% | 89.0% | 86.9% | 78.1% |
A hot set picked on the wrong kind of text loses 8.6 points vs LRU at K=16 (LMSYS: −28 to −53 points on Qwen3-Next).
Every answer touched on average 31.4 of 32 experts per layer (all 4 kinds together: 32 of 32): no expert can be dropped.
The 8 busiest experts of a layer take 51.9% of one answer's accesses (44.4% across all answers; random = 25%).

## 4. Four users at once (one prompt of each kind, decoding in step; 4 groups)
- Experts needed per layer per step: 8 for one user → **20.0 of 32** for four users (union).
- K=24: copies per layer per step 0.55 (one user) → **2.96** (four users): 5.4x more copying per step, 35% more per user token (0.74 vs 0.55).
- K=16: 2.0 → 5.0 per step (2.5x).
- K=8: four users need 20 experts in one step, more than the 8 slots (SGLang then runs the step in waves).
LMSYS: "A batch is a different regime … a result from one rarely transfers to the other." Batch throughput was not measured in their blog.

## Caveats
- One small model (1B total, 400M active, 32 experts). DeepSeek-V4-Flash has 256 experts and uses 8 (3%); Granite uses 8 of 32 (25%).
  Bigger, sparser models may specialise more; my guess, not measured.
- Greedy decoding, ≤400 tokens per answer, 16 prompts. Cache simulation, not wall-clock: no PCIe, no GPU, no SGLang code.
- Expert size here: 3 × 1024 × 512 weights = 3.1 MB in bf16; at K=16, 48 copies/token ≈ 151 MB/token.
