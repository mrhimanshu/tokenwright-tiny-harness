# EP065: does Claude follow your project's house style?

Tokenwright episode 65 (14 Dec 2026). OpenAI says GPT-6.3 Astra "follows the project's conventions" and fixes tests that won't run.
We tested the same behaviour on Claude 5.5 (Haiku, Sonnet, Opus): a tiny bank ledger with 10 unusual house rules
(2-space indent, camelCase, LedgerError, audit(), integer cents, single quotes, no docstrings/type hints, check() tests),
6 jobs (fee, interest, CSV statement, freeze with a pre-broken test suite, loan schedule, pasted opposite-style code),
3 prompts (plain / "follow the conventions" / CLAUDE.md rules). 162 runs, $5.05.

- `run.py` the tiny agent harness (list/read/write/edit/run_tests), `tasks/` the starting repos, `hidden/` behaviour tests the agent never saw
- `style.py` the house-style checker (added lines only; rewritten original lines), `rescore.py`, `analyse.py`, `overdraft.py`
- `results.jsonl` every run (tokens, cost, scores, final message), `DATA.md` / `analyse.out` the tables

Headline: 162/162 runs kept all 10 rules (1,620/1,620 checks), 0 original lines rewritten, prompts made no difference.
Broken suite: Haiku fixed it 11/12, Sonnet 9/9, Opus 3/9 (6/9 stopped and asked which name was right).
