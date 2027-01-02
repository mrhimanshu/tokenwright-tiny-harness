# EP102: does Claude ask or guess on a vague ticket?

Tokenwright episode 102 (2 Jan 2027). Senior SWE-bench (arXiv 2612.35119) says coding agents "guess rather than ask" on short, teammate-style tickets but never lets them ask. This lab does.

- `repo/`: shopkit, a small Python order backend the agent works in (+ CONTRIBUTING.md, visible tests)
- `tasks.py`: 6 tickets x 5 setups (terse, +guidance, +ask_teammate tool, +tool and "list the decisions, ask, don't guess", full spec) + the teammate's fact sheets
- `hidden/`: hidden tests (spec / house / ask), validated against `ref/` with `validate.sh`
- `run.py`: the agent harness (Anthropic API, file + test tools, optional ask_teammate answered by Claude Haiku from the fact sheet)
- `results.jsonl`: one line per run (hidden test results, every question and answer, tokens, cost); `runs/`: final repo + transcript per run
- `analyze.py` -> `summary.json`; `DATA.md`: results and caveats

Headline: build tickets fully solved, 52 runs each: terse 3, +guidance 2, +teammate 11, +teammate and one sentence 49, full spec 52.

Run: `python -m venv .venv && .venv/bin/pip install pytest`, key in ~/.config/anthropic/key, then `python run.py claude-sonnet-5-6 terse,ask,askplus 3`.
