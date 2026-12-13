# EP063 lab DATA: does LOW reasoning effort backfire in an agent loop? (Qwen4 model card warning, tested on Claude 5.5)

Run 13 Dec 2026, 22:05–22:23 UTC, cloud box (API-only, load < 2). anthropic SDK 2.17.0 (API version 2026-10-21), streaming.
Models: Claude Haiku 5.5 (`claude-haiku-5-5`), Claude Sonnet 5.5 (`claude-sonnet-5-5`). Knob: `output_config.effort` = low | medium | high | max
(xhigh accepted but not run). max_tokens 32,000 per call (64,000 in one control). No temperature (the API rejects it).
Total spend: **$7.64 for 309 runs** (over the ~$5 guideline: Sonnet max = $4.6 of it; the budget cap overshot because 8 runs were in flight).

## The claim (Qwen/Qwen4-35B-A3B model card)
"In multi-turn agentic tasks, lower reasoning effort does not always reduce overall task completion time... insufficient analysis,
more failures, and repeated retries... may increase total latency and token consumption." No numbers. We test the mechanism on Claude.

## Harness + tasks
- EP057's tiny coding-agent harness (list_files, read_file, write_file, edit_file, run_tests), prompt caching on, max 30 turns.
- 11 tasks: 5 easy (EP005 t1–t5: fix bugs, implement slugify, add a --json flag, rename) + 6 hard, written for this test:
  h1 bill splitting in exact cents, h2 TTL+LRU cache, h3 arithmetic parser, h4 semver ranges, h5 CSV reader/writer, h6 business-day calendar.
  Each hard task has 3–7 planted bugs, a docstring with the rules, a few VISIBLE tests and 7–14 HIDDEN tests the agent never sees
  (insufficient analysis = passes the visible tests, breaks a hidden rule). Every hidden suite fails on the buggy code and passes on our reference fix.
- Worked (ok) = visible tests pass AND (hard tasks) every hidden test passes. One hidden test (h2 test_h_expired_removed_from_storage: checks
  that get() deletes an expired entry from the internal dict, which the docstring never asks for) was EXCLUDED as unfair after the run (analyse.py). Retries = failed run_tests calls before the end.
- Jobs shuffled so the arms interleave (cache warmth evens out).
- n: Haiku 5 per task per effort (220 runs + 6 control). Sonnet planned 3 per cell; the $3.50 cap skipped 29 jobs (cells unbalanced, h6 not run),
  plus h5_csv low/max n=2 later: 83 Sonnet runs.

## Results: Claude Haiku 5.5 (n = 55 per effort)
| effort | worked | hard worked | median output tokens | median tokens processed | $/worked task | median secs | ran out of room |
|---|---|---|---|---|---|---|---|
| low | 53/55 | 28/30 | 1,770 | 10,520 | 0.0016 | 7.9 | 0 |
| medium | 53/55 | 28/30 | 1,922 | 11,288 | 0.0019 | 8.8 | 0 |
| high (default) | **55/55** | **30/30** | 2,456 | 13,374 | 0.0022 | 11.3 | 0 |
| max | **39/55** | **14/30** | **19,407** | 37,475 | **0.0176** | **78.1** | **16** |

- Easy tasks: 25/25 at every effort. max used 8,736 output tokens median vs 912 at low (9.6x), 38 s vs 5 s.
- Hard tasks, failures: low 2 (both hidden-rule misses on the calculator: unary plus, "+3 - -2"), medium 2 (unary plus; CSV mid-field quote), high 0,
  max 16, ALL "ran out of room".
- "Ran out of room": one call thought until it hit 32,000 output tokens, before any edit. Biggest single call (hard, median): low 1,524, high 2,711, max 32,000.
- Retries (failed test runs per hard task, mean): low 0.50, medium 0.63, high 0.37, max 0.30. Low DOES retry a little more than high, but
  the retries are cheap: total tokens processed per hard task, median: low 11,336, high 17,181, max 37,504.
- Per task (Haiku max): h5_csv 0/5 (all 5 hit 32,000), h3 1/5, h4 1/5, h1 2/5, h2 5/5, h6 5/5. low: h3 3/5, all others 5/5.

## Results: Claude Sonnet 5.5 (unbalanced n)
| effort | worked | hard worked | median output tokens | $/worked task | median secs | ran out of room |
|---|---|---|---|---|---|---|
| low | 20/20 | 10/10 | 970 | 0.027 | 8.0 | 0 |
| medium | 20/20 | 11/11 | 1,134 | 0.022 | 8.0 | 0 |
| high | 21/21 | 7/7 | 844 | 0.025 | 6.9 | 0 |
| max | **16/22** | **4/10** | **11,246** | **0.31** | **81.2** | **6** |
- Sonnet max on the CSV task: 0/2; one run spent 57,809 output tokens over 4 calls ($0.65) and still never passed. Sonnet low: 2/2, ~1,800 tokens, $0.026.
- Sonnet low/medium/high are statistically the same here; only max differs.

## Control: double the room (Haiku max, max_tokens 64,000, n = 3)
- h5_csv: 3/3 worked, but one call thought for 42,154–55,234 tokens; total 55,674–60,962 output tokens, ~4 min each (low: ~2,900 tokens, ~10 s).
- h3_calc: 1/3 worked; 2 runs hit the 64,000 ceiling in one call. Bigger room helps max finish, it doesn't make it cheap.

## Findings
1. Qwen's warning barely showed up on Claude: low worked almost as often as high (Haiku 53/55 vs 55/55; Sonnet 20/20 vs 21/21). Haiku low used FEWER
   total tokens and less time per finished task on easy and hard tasks, even counting its slightly higher retry rate. Sonnet low/medium/high: the same.
   Where low slipped (2 of 55), it was exactly Qwen's mechanism: visible tests passed, one docstring rule (unary plus) missed.
2. Claude's low still thinks when it needs to: Haiku low used a thinking block on 50% of hard-task calls (27% on easy ones). It isn't "off".
3. The setting that backfired was MAX: Haiku 39/55 (14/30 hard), Sonnet 16/22 (4/10 hard), ~11x the output tokens, ~10x the time, ~11x the cost per
   finished task (Haiku). EVERY max failure (16 Haiku, 6 Sonnet) was the same: a single reply thought until the 32,000-token cap, before the fix.
4. When max did finish, it was right: 0 hidden-rule misses (high 0, low 2).

## Caveats
- Claude 5.5, not Qwen4: Qwen's effort levels are a different implementation; the warning may well be true for Qwen4. Qwen4-35B (60–114 GB) can't run here.
- Our tasks are small (≤ ~15 turns). Long 12-hour loops can behave differently. 32,000 max_tokens is our harness setting; with 64,000 max finished more often.
- Sonnet cells are unbalanced (budget). Haiku is the main result (n = 5 per task per effort).
- Cost = our price table (same as EP057/EP062); cache writes make per-run cost noisy, so tokens are the main measure.

Files: run.py (runner), score.py (visible + hidden tests), analyse.py → summary.json / analyse.out, results*.jsonl (raw; every call's usage),
control_64k.jsonl, tasks/ (h1–h6 new, t1–t5 from EP005), hidden/ (hidden tests), ref/ (reference fixes), discarded_smoke_16k.jsonl (16k smoke runs, excluded).
