# EP085: Does a SKILL.md really fix a coding agent? (acumen's "54% -> 93%", tested on Claude)

Video: Tokenwright EP085. Paper: acumen, arXiv 2612.27552 (16 Dec 2026), https://github.com/scverse/acumen

- `env/platewise/` : a small plate-reader analysis package written for this test (no model has seen it). No docs bundled.
- `hidden/lab_conventions.md` : the lab's reporting conventions. NEVER shown to any agent; `ref.py` implements them and `gen.py` uses it for the expected answers.
- `tasks/{train,val,test}/<task>/` : 8 task types x 3 splits (question, data, answer).
- `agent.py` : one agent attempt (Claude API tool loop: bash + submit + load_skill, 20 turns, skill listed Claude-Code style as name + description).
- `skillopt.py` : one-prompt draft, and the acumen-style loop (Haiku 5.5 agents on train+val, a meta-agent with a terminal revises SKILL.md; best validation epoch goes to test). `BLIND=1` hides the expected answers (pass/fail only).
- `skills/` : every SKILL.md (draft_opus, opt_opus_e1, opt_haiku_e1, blind_opus_e1..e4) + meta-agent transcripts.
- `results.jsonl` (held-out test), `loop.jsonl` (train/val), `refusal_probe.jsonl`, `runs/` (every transcript), `DATA.md`, `summary.json`.

Headline (held-out test, 24 runs per cell): Haiku 5.5 no skill 0/24, one-prompt draft 6/24, optimized 24/24, blind-optimized 21/24.
Sonnet 5.5: 2/24, 7/24, 24/24, 21/24. See DATA.md for everything else (refusals, costs, caveats).

Run: `python gen.py`, copy `env/` to the SITE path in agent.py, then `python skillopt.py draft claude-opus-5-6 draft_opus`, `python skillopt.py loop claude-opus-5-6 opt_opus`, `./sweep.sh jobs.txt 8`.
Needs ANTHROPIC key in ~/.config/anthropic/key, numpy + pandas.
