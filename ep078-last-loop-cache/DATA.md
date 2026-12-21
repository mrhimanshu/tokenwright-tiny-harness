# EP078 DATA: Dory-style last-loop KV cache vs per-loop cache, tiny looped transformers (21 Dec 2026, 06:03-07:10 UTC)

Box: Quill cloud server, 4 cores (job limit 3.6 CPUs), no GPU. PyTorch 2.16.0+cpu, 1 thread per run, 3-4 runs in parallel, `nice -n 10`.
Code: `lastloop.py` (model, task, training, three cache modes, eval), `sweep.sh`, `summarize.py` -> `summary.json` / `summary.txt`.
Raw: `results.jsonl` (one row per model x loop count x cache mode). Spend: $0 (no API calls).

## Model (Dory-style, scaled down)
- Input block (1 layer) -> ONE shared middle layer run `loops` times (input injection: pass i>0 sees h + input-block output) -> output block (1 layer).
  d = 64, 4 heads, pre-norm, learned absolute positions, 152,778 weights. AdamW lr 1e-3, warmup 200, flat, cosine over the last 30%, 8,000 steps x 128.
- Trained with ordinary causal attention: in training every loop pass attends to the SAME pass of earlier tokens (= "per-loop", what Dory trains with).
- Model A `f4`: always 4 loops in training. Model B `elastic`: 1, 2 or 4 loops at random per batch (Dory picks 1/2/4 at inference).

## Task (`chain`)
Left-to-right arithmetic mod 7 with 8 operations (+ or x; multipliers 1-6): `d0 o1 b1 ... o8 b8 =` then the model writes 4 answers, the running result after every 2 operations. Loss on the 4 answers only. Fresh random problems every batch. Eval: 1,000 new problems per setting (same problems for every model), greedy decoding, score = all 4 answers right (also per answer position).

## Cache modes at generation time (same trained weights)
- `recompute`: re-run the whole sequence for every new token (no cache, exact).
- `perloop`: one KV cache per loop pass of the middle layer (exact). Check: identical to `recompute` on 100% of answers, every model and loop count.
- `lastloop`: ONE cache for the middle layer, holding only the final pass's K/V of earlier tokens (Dory sec. 6.1). The current token's own pass-i K/V is used for itself. Prompt prefilled in parallel (exact within the prompt), so answer 1 is unaffected; answers 2-4 are decoded through the mismatched cache.
- `lastloop_stream`: as `lastloop`, but the prompt is also fed one token at a time (worst case; chunked prefill sits in between).

KV cache per problem (numbers stored, 22-token sequence): per-loop 8,064 / 10,752 / 16,128 / 26,880 at 1 / 2 / 4 / 8 loops; last-loop 8,064 at every loop count. (Dory at 4 loops: 96 vs 36 layer entries per token, -62.5%.)

## Results (mean of 3 seeds, % of problems with all 4 answers right; min-max in brackets)
| model | loops | per-loop (exact) | last-loop | last-loop + streamed prompt |
|---|---|---|---|---|
| A (trained at 4) | 1 | 26.2 (8.8-40.6) | 26.2 | 26.2 |
| A | 2 | 89.3 (79.0-94.5) | 88.8 (80.6-94.7) | 86.1 |
| A | **4 (trained)** | **100.0** | **99.7** (99.2-100) | 98.0 (96.3-99.9) |
| A | 8 (never trained) | 98.3 (96.9-99.1) | 95.5 (93.2-97.6) | 91.4 (87.9-95.9) |
| B (elastic 1/2/4) | 1 / 2 / 4 | 100 / 100 / 100 | 100 / 99.98 / 99.8 | 100 / 99.8 / 99.7 |
| B | 8 (never trained) | 99.7 (99.3-100) | 97.6 (94.9-99.9) | 96.9 (93.2-99.9) |

By answer position, model A at 8 loops: last-loop 99.3 / 98.1 / 96.9 / 95.5; per-loop 99.3 / 98.9 / 98.6 / 98.3 (answer 1 identical by construction: it comes from the exact prefill).

## Reading
- At the trained loop count the last-loop cache is nearly free: -0.3 points (A), -0.2 (B), for half the KV cache here (Dory: -62.5%). Matches Nvidia's "-2.1 to +0.4" being small.
- At 8 loops (untrained), the cost is ~9x larger: -2.8 points (A), -2.1 (B); with the prompt streamed, -6.9 (A). The per-loop cache keeps 8 loops at 98.3.
- Errors compound along the output: answer 1 is exact, then each later answer drops further (99.3 -> 95.5), because each is written through the mismatched cache and reads back the previous answers.
- Elastic (Dory-style) training lost a little less at 8 loops (-2.1 vs -2.8), but seed spread is large (94.9-99.9): a hint, not a result.
- At 2 loops model A is below its own ceiling anyway (89.3) and last-loop costs only -0.5 (one seed even gained).

## Discarded runs (kept, not in the results)
1. `pilot0.jsonl`: 600-step plumbing check (untrained models).
2. Lookup task (8/16/24 key-value pairs, 4 queries; `pilot1.jsonl` lookup rows, `pilot1_summary.*`): did not learn in 8,000 steps (0% for every mode).
3. Chain with 12 operations, 3 per answer (`logs/pilot/chain3-elastic-0.log`): still near chance at 6,000 steps, stopped.
4. Chain with 0-64 random filler tokens before the problem (long-context arm, `discarded/results_fill64_stopped.jsonl` empty + logs): loss stuck near chance after 3,000-4,500 steps, stopped to keep the run on schedule.
5. One elastic seed-2 run left over from a restart with a 20-token vocabulary (unused filler ids; `discarded/results_vocab20_elastic_s2.jsonl`), duplicated seed 2: removed. (Its numbers: 100 everywhere except 8 loops last-loop 99.9.)
Seed 0 of both models comes from `pilot1.jsonl` (same settings and code path as the sweep).

## Limits
Tiny models, ~15 CPU-minutes of training each, 22-token sequences, 4-token answers. Dory: 6T tokens, 36-96 layer executions, real long outputs; it may be tuned or far more robust. Nvidia's benchmark numbers are theirs.
