# EP056: same Claude agent, zero changes, and a "passed last time, fails now" release gate still fails it

Video: Tokenwright EP056. Findings and caveats: [DATA.md](DATA.md).

- `cases.py`: refund policy (v1, and v2 with the gold-tier rule deleted) + 30 test cases, expected answers computed in code.
- `agent.py`: Messages API tool loop (Claude Haiku 5.5 / Sonnet 5.5, effort medium), one JSON line per case run in `results.jsonl`.
  `python agent.py haiku v1 0 19` (needs ANTHROPIC key in ~/.config/anthropic/key).
- `analyse.py`: per-case flakiness, the CloudWatch-Omni-style gate rule, the k-rerun fix -> `summary.json`.
- `temp_check.py`: shows the API rejects `temperature`.
