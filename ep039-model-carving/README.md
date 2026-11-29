# EP039 DATA: Model Carving, the authors' code on 4 CPU cores (29 Nov 2026)

**Setup.** github.com/KadenZheng/model-carving @ 745efff (MIT), run unchanged through `train_cpu.py`. The only change: bf16 compute becomes fp32, because CPUs are slow at bf16 (about 7.5 s per step with bf16). Model: standard GPT, 8 layers, d=128, 4 heads, seq 128, vocab 256 (bytes), about 1.6M parameters. Data: enwik8 split 90/5/5 MB (sha256 of the zip is in FACTS.md). Their 140M config's optimizer (Muon + Adam), learning rates and gate settings. The update-count schedule is scaled by 1/3 (pressure_start 113, rate_fit_start 467, removal_every 100, removal_lead 133). Full depth: 2,400 updates × 4,096 tokens = 9.83M tokens. Carved: the same FLOP budget (their Budget class), so it trains for more updates.
3 seeds, each trained full depth and carved. Test = the first 524,288 bytes of the test split (4,096 × 128). Speed = forward pass at seq 128, median of 30 shuffled paired rounds (5 calls each), per seed. Runs were sequential on a shared 4-vCPU box, about 45–65 min each. API spend $0.

| seed | full test bpb | carved test bpb | Δ | parts kept | carved updates | FLOPs/token vs full |
|---|---|---|---|---|---|---|
| 0 | 2.268 | 2.211 | −0.057 | 11/16 (MLP 0–4 cut) | 3,241 | 0.649 |
| 1 | 2.260 | 2.198 | −0.062 | 10/16 (MLP 0–4 + attn 0 cut) | 3,441 | 0.596 |
| 2 | 2.263 | 2.217 | −0.046 | 10/16 (MLP 0–4 + attn 0 cut) | 3,431 | 0.596 |
| mean | 2.264 | 2.209 | −0.055 | | | 0.614 (−39%) |

- Carved beats full depth on all 3 seeds. Final val bpb (first 262k val bytes), seed 0: full 2.174 vs carved 2.165, a smaller gap than on test.
- Order of cuts in seed 0: layer 2 MLP gate closes at step 327, then layer 0 (346), layer 1 (361), layer 3 (412), layer 4 (879). They were removed at steps 533/633/1033. Seeds 1 and 2 also removed layer 0 attention (steps 1133/1533). Every cut was in the first half of the network, which matches the paper's "one early segment".
- Speed (carved vs full, CPU): batch 1: 1.25× / 1.37× / 1.34× (mean 1.32×). Batch 32: 0.97× / 1.06× / 1.05× (mean 1.03×). My guess: the per-layer normalize/connection ops that carving adds are memory-bound and missing from the FLOP count. Not verified.
- Their numbers (paper): standard 140M saves 13% FLOPs (0.926 → 0.922), 2.7B saves 34% (0.676 → 0.675). 1.7× compute equivalence = looped 1.3B. Standard models: 1.03–1.07×.
- Incident: the run queue ran as a 2 h background task and was killed by the time limit 10 min into seed 1's carved run. It was restarted with setsid; that run was redone from scratch (log kept as runs/s1_carved.killed.log).
- Raw: runs/*/metrics.jsonl, carved.json, eval.json · results/results.jsonl, speed.json · summary.json, analyse.txt
