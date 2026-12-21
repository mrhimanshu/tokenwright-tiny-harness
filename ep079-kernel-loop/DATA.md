# EP079 DATA: the "docs -> code -> measure -> revise" kernel loop, with Claude, on one CPU core

Run 21 Dec 2026, 22:03-22:50 UTC. Files: run_loop.py (loop), docs.md (the "documentation" each call gets as system prompt), driver.c (check + timing), peak.c, blas_ref.py, rebench.py (fair re-timing), summarize.py -> summary.json/.txt. Raw: results.jsonl (every round: code, reply, timing, tokens, cost), rebench.jsonl (every re-timing), kernels/*.c (all 114 kernels).

## Setup
- Kernel: sgemm, C = A x B, float32, row-major, n multiple of 64. One thread, no BLAS, gcc 12.2 -O3 -march=native.
- Each round: Claude gets docs.md + all past results + its best code + its last attempt; replies with a full sgemm.c. Compile, correctness (full at n = 64/192/448, 4,000 entries at 1024, rel err < 1e-4), timing (best of 6 calls at n = 1024 over two alternating input sets; both timed outputs re-checked, so caching can't fake speed). The result goes into the next round.
- Arms: claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5 x 3 runs x 6 rounds; plus claude-haiku-5-5 x 3 runs x 20 rounds ("long loop"). Default model settings, max_tokens 32,000, streaming.
- Fair re-timing (rebench.py): every correct kernel + OpenBLAS + ikj + peak, 3 passes, shuffled order per pass, n = 1024 and 2048; numbers below = median of the 3.

## Ceilings and baselines (rebench medians)
- FMA peak (one core, 16 AVX-512 chains): 263.2 GFLOPS (first measure 270-271, used in docs.md). Percentages below are of 263.2.
- OpenBLAS 0.3.31 single thread: 214.5 GFLOPS at 1024 (81.5%), 220.2 at 2048 (83.6%).
- Textbook i-j-k loop: 0.55 GFLOPS (0.2%). Loop order i-k-j: 46.8 (17.8%).

## Results (% of peak, n = 1024, fair re-timing; mean over 3 runs)
| | Round 1 (no feedback) | Loop's pick (fastest by its own timing) | Last round | Best kernel it ever wrote (fair) | Cost |
|---|---|---|---|---|---|
| Haiku 5.5, 6 rounds | 77.5 | 80.0 | 76.4 | 82.9 | $0.61 |
| Sonnet 5.5, 6 rounds | 79.2 | 80.8 | 80.0 | 84.3 | $2.13 |
| Opus 5.5, 6 rounds | 77.6 | 83.4 | 77.5 | 84.3 | $3.56 |
| Haiku 5.5, 20 rounds | 81.7 | 80.7 | 80.9 | 87.0 | ~$2.0 |

- 114 kernels, 112 compiled and were correct; 2 compile errors (Opus inline asm "more than 30 operands"; one Haiku), 0 wrong answers.
- Fastest kernel: haiku_s12_r5 (20-round run), 231.2 GFLOPS = 87.8% of peak, +7.8% vs OpenBLAS at 1024. 27 of 112 kernels beat OpenBLAS at 1024.
- At n = 2048 (never timed in the loop): only 1 of 12 loop picks beat OpenBLAS (Opus run 0, 222.7 vs 220.2); several picks were slower at 2048 than their own round 1.
- Noise: a kernel's 3 fair timings differ by 6.2% (median spread), max 26.7%; OpenBLAS 4.5%. The loop's pick was over-rated by 9.4 GFLOPS on average (its in-loop timing minus fair median); single in-loop timings were unbiased on average (-0.6).
- Clearest case: Sonnet run 0 picked round 4 (timed 232.5 in the loop); fair 202.6, slower than its round 1 (219.5) and round 3 (224.7). Haiku run 1's round 1 timed 241.5 in the loop (fair 210.6).
- Opus run 0 moved the inner loop to inline assembly in round 5 (failed to compile), fixed it in round 6: 175.4 GFLOPS fair, slower than its round 1 (208.3).
- All first kernels already used the textbook BLIS/GotoBLAS structure: packed A/B panels, cache blocking, an 8x32 or 6x64-type AVX-512 register micro-kernel.

## Caveats
- sgemm on x86 is heavily documented (GotoBLAS/BLIS papers, OpenBLAS, tutorials) and surely in training data; Etched's chip was not in OpenAI's models' data. We test the loop, not "unseen hardware".
- docs.md said "Zen 4 runs 512-bit ops as two 256-bit halves" (the VM reports an EPYC 9354P, family 25 model 17), but the measured peak (~260-271 GFLOPS, confirmed by wall clock) needs about 2 full 512-bit FMAs per cycle, so that line was likely wrong for the real silicon. Same docs for every arm; the measured peak number was right.
- Shared cloud VM (other jobs running): timing noise is part of the result. 6 or 20 rounds (minutes) vs OpenAI's 28 hours; one core vs a chip.
- Cost at list prices ($1/$5, $3/$15, $5/$25 per M tokens): $8.31 total, over the ~$5 guideline (Opus ~$0.20 per round).
