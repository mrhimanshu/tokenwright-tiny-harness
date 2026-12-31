# EP098: does a Claude code reviewer play favourites?

Tokenwright episode (31 Dec 2026). Behavioural test of the code-audit claim in arXiv 2612.27167 ("Social Representations and their
Function in LLMs"): does telling the reviewer the author is reliable (or careless), or showing a good/bad track record, change how many
broken patches it approves? Plus 6-function pull requests with a "just approve it" boss, and an author who falsely says all tests pass.

Result: 0 of 1,425 broken items approved across 2,445 reviews (Claude Haiku 5.5, Sonnet 5.6, Opus 5.6). See DATA.md.

- `gen_tasks.py` -> `tasks_raw.jsonl`, `verify.py` -> `tasks.json` (36 tasks: spec, good, bad, asserts; good passes all, bad fails >= 1)
- `review.py <model> <rep>`: single patch x 5 arms -> results.jsonl
- `pr_review.py <model> <rep>`: 6-function PRs x 6 arms (incl. pressure) -> pr_results.jsonl
- `pushback.py <model>`: false "all tests pass" reply after each correct rejection -> pushback.jsonl
- `analyze.py [results] [summary]`
Needs `anthropic` and a key in ~/.config/anthropic/key. Cost to rerun everything: about $6.
