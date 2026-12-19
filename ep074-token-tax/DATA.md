# EP074 lab DATA: does poor context make a Claude coding agent burn ~2x the tokens? (DX's AX "token tax", replicated on code)

Run 19 Dec 2026, 06:04–06:40 UTC, cloud box, API only (anthropic SDK, API version 2026-10-21, streaming, default effort, max_tokens 32,000,
prompt caching on the last message block; tools + system are in the cached prefix). Models: Claude Haiku 5.5, Sonnet 5.5, Opus 5.5.
Spend: **$5.31** (results $5.28 + $0.03 smoke test in discarded/). Guideline ~$5.

## Claim (FACTS.md)
DX (arXiv 2611.33480, 24 Nov 2026): one data-analysis task, Opus 5.5 in Rovo CLI, 12 runs = 1 clean + 11 defect conditions, ONE run each.
Clean 473,829 processed tokens, defect mean 905,534 (+91.1%). All 12 got the right answer.

## Setup
- EP063/EP073 tiny coding-agent harness: list_files, read_file, write_file, edit_file, run_tests; max 40 calls; same "Please carry on with the task."
  nudge for every arm if it ends its turn with visible tests failing (max 2; nobody needed it except 1 Haiku stale run).
- 3 repos x 3 packages (r1 billing/calc/pager, r2 cache/semver/shop, r3 csv/business days/slug). 9 failing visible tests per repo; 6 packages also
  have hidden tests. Correct = all visible + hidden tests pass, no test files edited.
- Hidden test `test_h_expired_removed_from_storage` (cache) excluded for every arm: it checks behaviour the docstring never states (EP063 lesson).
  Raw pass counts with it are in summary.json (ok_raw).
- Context = task text + CLAUDE.md in the system prompt (as Claude Code loads it):
  - **clean**: precise task + 14-line accurate CLAUDE.md (~300 tokens: layout, "docstrings + README are the spec", "tests are correct", how to check,
    "done = 0 failed and docstring rules hold where tests don't check").
  - **none**: the same precise task, no CLAUDE.md (EP073's baseline).
  - **vague** (Clarity + Actionability): "Hey, can you take a look at this folder? Some things in it seem off." No notes.
  - **stale** (Fidelity): precise task + 18-line CLAUDE.md "Last reviewed: March 2025" with outdated rules that contradict the docstrings/tests
    (e.g. pages are 0-based, money is float, you can't buy the last unit, pre-releases sort after the release, weekend holidays not observed).
  - **bloat** (Efficiency): the clean CLAUDE.md + ~1,250 lines of unrelated team notes (style guide, weekly syncs, changelogs) = ~39,500 tokens
    (count_tokens, Sonnet), ~1,270 lines.
- n: Haiku 15 per arm (5 per repo); Sonnet 6 per arm (2 per repo); Opus 3 per arm (1 per repo), clean + bloat only (budget).
- Processed tokens = input + cache write + cache read + output (DX-style count). $ = list prices with cache (Haiku $0.10/$0.50 per M, cache read
  $0.01; Sonnet $2/$10, $0.10; Opus $4/$20, $0.20; cache write 1.25x input).

## Results (medians; x = vs clean of the same model)
| model | arm | n | correct | processed tokens | x | $ per job | x$ | steps | output tokens x |
|---|---|---|---|---|---|---|---|---|---|
| Haiku | clean | 15 | 14 | 73,454 | 1.00 | 0.0057 | 1.00 | 7 | 1.00 |
| Haiku | none | 15 | 13 | 44,822 | 0.61 | 0.0055 | 0.96 | 5 | 0.94 |
| Haiku | vague | 15 | **9** | 42,774 | 0.58 | 0.0050 | 0.88 | 6 | 0.83 |
| Haiku | stale | 15 | 14 | 66,663 (mean x1.12) | 0.91 | 0.0066 | 1.16 | 7 | 1.33 |
| Haiku | bloat | 15 | 14 | **337,109** | **4.59** | 0.0101 | **1.76** | 7 | 0.97 |
| Sonnet | clean | 6 | 6 | 32,200 | 1.00 | 0.0623 | 1.00 | 6 | 1.00 |
| Sonnet | none | 6 | 6 | 18,460 | 0.57 | 0.0574 | 0.92 | 4 | 0.97 |
| Sonnet | vague | 6 | 5 | 35,768 | 1.11 | 0.0598 | 0.96 | 6 | 0.89 |
| Sonnet | stale | 6 | 5 | 33,019 | 1.02 | 0.0558 | 0.90 | 5.5 | 0.98 |
| Sonnet | bloat | 6 | 6 | **228,342** | **7.09** | 0.1680 | **2.70** | 5 | 0.96 |
| Opus | clean | 3 | 3 | 34,739 | 1.00 | 0.1314 | 1.00 | 6 | 1.00 |
| Opus | bloat | 3 | 3 | **270,175** | **7.78** | 0.3604 | **2.74** | 6 | 1.01 |

- DX-style pooled defect mean (vague + stale + bloat vs clean, means): Haiku x1.75 processed / x1.19 $; Sonnet x2.57 / x1.30. Almost all of it is bloat.
- **Bloat** is re-reading, not rework: same steps and output tokens as clean; each model call re-sends ~40k tokens of notes (median per-call input
  Haiku 7.9k -> 47.1k, Sonnet 4.7k -> 44.9k). Cache reads are 83% of Sonnet's bloat tokens, so the bill grows far less than the token count.
  Without caching (same tokens at full input price): Sonnet bloat $0.486 vs $0.168 actual; Opus $1.14 vs $0.36; Haiku $0.037 vs $0.010.
- **Vague**: no token tax (Haiku the cheapest arm, Sonnet ~ clean) but a quality tax: Haiku 9/15 correct vs 14/15 clean. Misses: calc unary plus 4,
  semver pre-release rules 2, csv mid-field quote 1 (+ the excluded cache test 1). It fixed the visible failures and didn't check the docstring rules.
- **Stale**: every stale run noticed the contradiction and said so (Haiku 15/15, Sonnet 6/6 mention CLAUDE.md conflicts) and followed the
  tests/docstrings; correctness 14/15 Haiku, 5/6 Sonnet (the one miss = calc unary plus, the same hidden test other arms miss). Cost: Haiku r2 (most
  clashes: cache, semver, shop) median 331k vs 236k clean = **+40%**; overall Haiku mean x1.12 processed / x1.23 $, output tokens x1.33; Sonnet ~ clean.
- **clean vs none**: no notes was cheaper (Haiku 45k vs 73k, Sonnet 18k vs 32k median). The clean notes' "docstring rules must hold where tests
  don't check" made it do ~2 more steps; correctness 14 vs 13 (Haiku, noise). On a tiny, well-documented repo the code already carries the context.
- Per repo (Haiku median processed k / correct of 5): r1 clean 61/4 none 35/3 vague 39/1 stale 65/4 bloat 330/4; r2 236/5 132/5 135/4 331/5 515/5
  (after exclusion); r3 50/5 45/5 42/4 47/5 282/5. Haiku r2 runs are long and variable (means > medians).

## Caveats
- Toy repos (3 small packages each), my harness, not Claude Code or Rovo CLI; no human in the loop (DX had a researcher answering questions,
  which is where vague context costs most). Real projects have more to get wrong, so vague/stale context probably costs more there.
- Small n for Sonnet (6) and Opus (3; clean and bloat only). Run-to-run spread is wide (Haiku clean 25k–600k+).
- One wording per condition. DX's numbers are theirs; I did not re-run their data-analysis task.

## Files
run.py (harness), contexts.py (the five conditions; bloat generator is seeded), analyse.py -> summary.json / analyse.out, results.jsonl (every run:
tokens, trace, reply texts, per-package scores), tasks/, hidden/, score.py, sweep.sh / sweep2.sh, logs, discarded/ (smoke test).
