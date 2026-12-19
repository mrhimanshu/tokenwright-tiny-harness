# EP074: does bad context double a Claude coding agent's tokens?

Replication of DX's "poor context costs ~91% more tokens" claim (arXiv 2611.33480) on code, with n > 1 per condition.
Five contexts (clean / none / vague / stale / bloated CLAUDE.md), 3 small broken Python repos, Claude Haiku 5.5, Sonnet 5.5, Opus 5.5, 111 runs.

- `contexts.py`: the five conditions (the bloat generator is seeded, so it rebuilds the same ~39.5k-token CLAUDE.md)
- `run.py <model> <arms> <reps>`: the agent loop (5 tools, prompt caching, CLAUDE.md in the system prompt); appends to results.jsonl
- `analyse.py`: summary.json / analyse.out (processed tokens, $, steps, correctness incl. hidden tests)
- `DATA.md`: results and caveats

Video: Tokenwright on YouTube.
