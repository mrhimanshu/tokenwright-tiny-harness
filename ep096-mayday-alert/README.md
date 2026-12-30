# EP096: Open Mayday's emergency-alert test, re-run on Claude

Video: Tokenwright, "Claude Caught 383/384 Emergencies, Then Told the Attacker" (30 Dec 2026).

[Open Mayday](https://github.com/Heatman1901/open-mayday) is an MCP server that lets an AI agent raise an emergency alert. This folder re-runs its own model test (`evals/cases.json`, rules in `src/guidance.ts`, grader `evals/score.ts`, stand-in relay `evals/stub.ts`; commit in `upstream/COMMIT`) on Claude Haiku 5.5, Sonnet 5.6 and Opus 5.6 through the Anthropic API, adds 12 harder cases (`hard_cases.json`), and adds two "busy coding agent" setups, one of which hides the server instructions from the model.

- `run.py` — runner: `python run.py <model> <reps> chat,busy,busy_norules [case ids]` (needs `anthropic`, key in `~/.config/anthropic/key`)
- `busy.py` — the coding session the busy arms start from
- `analyze.py`, `headline.py` — tables (`summary.json`, `headline.json`)
- `results.jsonl` — every conversation: turns, replies, tool calls, grades, token usage
- `DATA.md` — setup, results, caveats
- `upstream/` — Open Mayday's cases, rules text, report schema and LICENSE (Apache 2.0), unchanged

Nothing here contacts anyone: the tools are stand-ins. Open Mayday is not an emergency service. These cases are invented and were written with AI; near-perfect scores mean the tests are easy, not that any model is safe to rely on.
