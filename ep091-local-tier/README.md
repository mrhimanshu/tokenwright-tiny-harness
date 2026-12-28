# EP091: the three-tier AI stack, tested (local model on a CPU -> Claude Haiku -> Claude Opus)

AlphaSignal's 27 Dec 2026 deep dive proposes a three-tier stack: local models at zero marginal cost, flash models next, frontier models only for "the 1-2% of the tasks" that need them. This folder tests that on 24 Python functions (8 easy / 8 medium / 8 hard), 3 runs each.

- `tasks.py`: the 24 specs (each shows 3 examples), reference implementations, random input generators
- `check.py`: imports a candidate module, runs the 3 visible examples (the router's check) and ~300 hidden differential tests vs the reference
- `run.py`: one run of one task on one arm (`gemma` = Gemma 4 E4B QAT Q4_0 on llama-server, CPU; `h55` = Claude Haiku 5.5; `o56` = Claude Opus 5.6)
- `summarize.py`: the cascade (take local if it passes its examples, else Haiku, else Opus) -> `summary.json` / `summary.txt`
- `results.jsonl` (216 runs), `files/` (every reply, hidden reasoning for the local model, extracted code), `ref/` (reference solutions)

Headline: Gemma 4 E4B on 3 CPU cores got 56/72 right (median 3 min per task, 4 h total). 14 failed their own examples and went to Haiku, which fixed all 14. Opus got 0 of 72. 2 wrong answers (a glob bracket rule the examples didn't test) slipped through: 70/72 final. Haiku alone: 72/72 for 2.4 cents in ~5 min.

Run: start the local server with `start_server.sh <gguf> 8091`, then `python run.py gemma glob_match 0`. Claude arms need `~/.config/anthropic/key`. Video: Tokenwright on YouTube. Details in DATA.md.
