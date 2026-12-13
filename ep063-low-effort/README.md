# EP063: does LOW reasoning effort backfire in an agent loop?

Tokenwright video: "Low Reasoning Effort Didn't Backfire. Max Did." (13 Dec 2026).
Claim tested: the Qwen4-35B-A3B model card warns that lower reasoning effort in multi-turn agent tasks can cause insufficient analysis,
more failures and retries, and more total tokens. We test the same dial on Claude 5.5 (`output_config.effort`).

- `run.py` tiny coding agent (list/read/write/edit/run_tests) + effort sweep; `score.py` visible + hidden tests; `analyse.py` tables.
- `tasks/` 11 tasks (t1–t5 from EP005, h1–h6 written for this), `hidden/` hidden tests (never shown to the agent), `ref/` reference fixes.
- `results*.jsonl` every run with per-call token usage; `control_64k.jsonl` the 64k-output control. Results and caveats: `DATA.md`.

Run: `python run.py claude-haiku-5-5 low,medium,high,max 5` (needs ANTHROPIC key in ~/.config/anthropic/key).
