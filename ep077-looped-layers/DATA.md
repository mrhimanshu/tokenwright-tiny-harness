# EP077 DATA: looped vs plain tiny transformers (20 Dec 2026, 22:10-23:37 UTC)

Box: Quill cloud server, 4 cores (job limit 3.6 CPUs), no GPU. PyTorch 2.16.0+cpu, 1 thread per run, 3 runs in parallel, `nice -n 10`.
Code: `loop.py` (model, tasks, training, eval), `sweep2.sh` (the final sweep), `summarize.py` -> `summary.json` / `summary.txt`.
Raw: `results.jsonl` (one row per model x eval loop count). Spend: $0 (no API calls).

## Models (d = 64, 4 heads, pre-norm blocks, AdamW, warmup 200 + flat + cosine over the last 30%)
| name | layout | weights in the body | passes per token |
|---|---|---|---|
| u1 / u2 / u4 | ONE shared layer run 1 / 2 / 4 times (input injection: pass i>0 sees h + embeddings) | 50.7k | 1 / 2 / 4 |
| plain4 | 4 separate layers | 200.6k | 4 |
| uR | one shared layer, trained with 1, 2 or 4 loops at random per batch; evaluated at 1/2/4/8 | 50.7k | 1-8 |
| loop1 / loop4 | Inkling-style: input layer, middle layer x1 or x4 (input injection from the input layer), output layer | 150.7k | 3 / 6 |

## Tasks
- **Reasoning** ("hops" in the code): left-to-right arithmetic mod 7 with 1-4 operations (+ or x; multipliers 1-6), e.g. `3 x 3 + 6` -> 1. Fresh random problems every batch (nothing to memorise). 12,000 steps x 128, lr 1e-3. Eval: 2,000 new problems per step count, same seed for all models. Chance = 14.3%.
- **Knowledge** ("facts"): fixed random table of 64 x 64 two-token names x 8 relations = 131,072 facts -> one of 64 values (same table for every model/seed). 10,000 steps x 512, lr 2e-3, no weight decay. Eval: every fact. Chance = 1.6%.
- 3 seeds (0, 1, 2) for every model and task = 33 trained models (15 reasoning u/plain/uR + 6 Inkling-style + 12 knowledge).

## Results (mean of 3 seeds; min-max in brackets)
| model | reasoning all | 3 steps | 4 steps | knowledge | train (reasoning) | 256 answers, CPU |
|---|---|---|---|---|---|---|
| u1 (1 layer x1) | 78.4 (78.0-78.8) | 72.0 | 41.7 | 8.7 (8.6-8.7) | 2.1 min | 6.1 ms |
| u2 (x2) | 81.6 (80.2-82.7) | 78.7 | 47.7 | 11.1 (11.0-11.2) | 3.6 min | 9.4 ms |
| u4 (x4) | 82.9 (81.9-83.9) | 80.8 | 50.9 | 11.4 (11.1-11.8) | 6.7 min | 21.3 ms |
| plain4 (4 layers) | 89.7 (88.3-90.5) | 92.6 | 66.3 | 39.7 (39.2-40.0) | 7.1 min | 21.2 ms |
| loop1 (Inkling-style, middle x1) | 88.6 (88.1-89.0) | 91.3 | 63.3 | - | 5.8 min | 15.6 ms |
| loop4 (middle x4) | 87.4 (85.9-88.8) | 88.5 | 61.0 | - | 10.3 min | 30.6 ms |
| uR at 1 / 2 / 4 / 8 loops | 76.4 / 78.4 / 78.2 / 77.0 | | | - | 4.5 min | 6.0 / 10.4 / 21.8 / 43.5 ms |
1- and 2-step problems: 100% for every model at its trained loop count (uR at 8 loops: 99.0-99.8% on 2 steps).

## Reading
- Knowledge half of the claim: holds. Loops moved stored facts 8.7% -> 11.4% (+2.7 points); 4 separate layers stored 39.7% (3.5x the 4-loop model).
- Reasoning half: a small yes. Same weights x4 = +4.5 points (78.4 -> 82.9). 4 separate layers (same passes) = +11.3 points (89.7), and 66.3% vs 50.9% on 4-step problems.
- Inkling-style 3-block model: 4 loops gave no gain (88.6 -> 87.4) for ~1.8x the training time.
- Elastic loops (uR): one checkpoint works at any loop count but peaks at 2 loops (78.4); the dedicated 4-loop model beats it by 4.7 points. 8 loops (never trained) is slightly worse.
- Cost: 4 loops = 3.5x the inference time and 3.2x the training time of 1 pass; same time as 4 separate layers. The only saving is weights (memory).

## Discarded runs (kept in `discarded/` and `pilot*.jsonl`, not in the results)
1. v1 sweep (chain with 1-6 steps, 6,000 steps, cosine to zero, no input injection; and a 16-letter pointer-chasing task in the first pilot): every model, including a 6-layer plain one, learned only 2-3 steps, so the task wasn't depth-limited at that budget. Stopped after seed 0 (`discarded/results_v1_chainK6_6000steps.jsonl`).
2. pilot2 (`pilot2.jsonl`): Inkling-style loop1/loop4 + plain6 at the final settings, seed 0; loop1/loop4 seed 0 rows were copied into results.jsonl (same settings as the sweep); plain6 (300k weights, 92.0%) is not used.
3. pilot3 (`pilot3.jsonl`): u1/u2/u4 seed 0 at the final settings; copied into results.jsonl.
4. Early knowledge pilots with one token per entity were memorised 100% by every model (the embedding table stored the facts), so entities became two-token names.

## Limits
Tiny models and synthetic tasks; ~5 CPU-minutes of training each, vs Dory's 6T tokens with a loop curriculum, SFT and RL. Input injection and loop placement follow the Inkling description loosely. Results say nothing about Dory or Inkling themselves; their benchmark numbers are theirs.
