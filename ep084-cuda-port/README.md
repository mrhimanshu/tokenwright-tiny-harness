# EP084: Can Claude port CUDA to the browser?

Tokenwright episode 84 (24 Dec 2026). Five small CUDA programs, each with a classic porting trap, ported by Claude Haiku 5.5, Sonnet 5.6 and Opus 5.6 to plain JavaScript and to WebGPU (WGSL), one shot, 3 tries each (90 ports), then scored value by value against a C reference.

- `tasks/*.cu` the CUDA programs (fluid: xorshift32 + 11 buffers; blur: round-half-to-even; hash: 32-bit multiplies + warp shuffle; mandel2: float32 deep zoom; dice: PCG32 64-bit state + __umulhi)
- `ref/*.c` serial C references (build: `gcc -O2 -ffp-contract=off -fno-fast-math -lm`, run, save stdout as ref/<task>.out); `check/` hand-written correct and deliberately broken JS ports that validate the scorer
- `run.py` asks Claude, runs the port (Node.js, or headless Chromium with WebGPU on SwiftShader via `runner.mjs`), scores with `score.py`; `fix.py` gives a failed port one follow-up turn with the console output
- `results.jsonl`, `fix.jsonl`, `DATA.md`, `summary.json`; every port and reply in `runs/`

Inspired by Mistral's Mistral Discovery demo (22 Dec 2026), where Mistral 5 Flash turned CUDA code into a WebGPU browser simulator: https://mistral.ai/news/mistral-discovery/ . Their claims, not tested here.
