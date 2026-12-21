# EP079: the "docs -> code -> measure -> revise" kernel loop, with Claude, on one CPU core

Tokenwright episode test of OpenAI/Etched's "97% of roofline in 28 hours" claim, scaled down: Claude Haiku/Sonnet/Opus 5.5 write a float32 matrix multiply (sgemm) for one AVX-512 core, get compile/correctness/timing feedback, and revise (6 rounds x 3 runs per model, plus 20-round Haiku runs).

- `docs.md`: the only "documentation" each call gets. `run_loop.py <model> <seed> [rounds]`: the loop. `driver.c`: correctness + timing (two alternating inputs, so caching can't fake speed).
- `peak.c`: single-core FMA peak. `blas_ref.py`: OpenBLAS single thread.
- `rebench.py`: fair re-timing of every kernel (3 shuffled passes, median). `summarize.py` -> `summary.json`.
- `kernels/`: all 114 kernels. `results.jsonl`: every round (code, reply, timing, tokens, cost). `DATA.md`: results and caveats.

Needs gcc and an AVX-512 CPU; set the peak in docs.md/run_loop.py for your machine.
