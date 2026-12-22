# EP080 DATA: whole file vs targeted edit, Claude Haiku / Sonnet / Opus 5.5 (22 Dec 2026, 06:20-07:15 UTC)

## Setup
- Files: CPython 3.11 stdlib modules (lab/src). Main grid: shlex 350 lines, textwrap 491, heapq 603, fractions 756, calendar 768, statistics 1,390. Size ladder: argparse 2,633, _pydecimal 6,425.
- One planted one-line bug per file (tasks.py) + a user-style bug report. Perfect fix = original file restored.
- Arms (run.py): full = "Reply with the complete updated file"; diff = SEARCH/REPLACE blocks, applied by exact match; tool = custom str_replace tool (old_str/new_str, must match once), loop until no tool call; free = "Fix the bug." with no format.
- Models claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5, default settings (adaptive thinking), max_tokens 48,000 (main) / 64,000 (ladder). List prices $1/$5, $3/$15, $5/$25 per 1M in/out.
- Checks (check.py): bug check from the report; differential fuzz vs the original module (520-2,638 cases per module; only cases where the buggy file still agrees with the original are counted, so the bug itself isn't counted); line diff vs original; lines changed outside bug line +-2 = collateral.
- Main grid: 6 tasks x 3 models x 4 arms x 2 reps = 144 runs. Ladder: Haiku full/diff/tool x 3 reps + Sonnet full/tool x 1 on both big files = 22 runs. Total 166 runs, $17.01 at list prices (main grid $11.8; the 4 truncated 64k-token decimal rewrites alone $2.83).

## Results (main grid, 144 runs; summary.txt)
| arm | fixed | regressions | runs with collateral lines | mean output tokens | mean $ | mean seconds |
|---|---|---|---|---|---|---|
| full | 36/36 | 0 | 5 (10 lines) | 10,189 | 0.181 | 47.1 |
| diff | 36/36 | 0 | 0 | 358 | 0.033 | 2.5 |
| tool | 36/36 | 0 | 0 | 407 (2.0 calls) | 0.067 | 3.9 |
| free | n/a (snippets) | - | - | 959 | 0.043 | 6.7 |

- Paired (same model, task, rep), median ratios: full vs diff = 32x output tokens, 18.2x seconds, 5.3x cost; full vs tool = 22.4x tokens, 10.6x seconds, 2.6x cost.
- statistics.py (1,390 lines): full 18,841 output tokens / 85 s mean; diff 247 / 2.1 s. Opus: 56 cents full vs 10 cents diff.
- Collateral: all 5 cases are unrequested docstring examples (fractions: Haiku x2, Sonnet x2 added ">>> Fraction(7, 2).limit_denominator(1) / Fraction(3, 1)"; statistics: Haiku x1 added ">>> median_low([1, 2, 3, 4]) / 2"). All correct, none asked for. Opus: 0. Targeted arms: 0 extra lines in 72 edits; 0 SEARCH blocks failed to apply.
- Free arm: 0/36 returned the whole file; 35/36 replies had a code snippet + explanation (1 explanation only).
- Every full rewrite in the main grid reproduced all other lines exactly (Opus statistics 1,390/1,390).

## Size ladder (22 runs)
- argparse 2,633 lines: Haiku full 3/3 correct, 31,240 output tokens, 85 s, $0.19; Sonnet full 1/1, 31,084 tokens, 131 s, $0.56. diff/tool 7/7 correct in 2-6 s.
- _pydecimal 6,425 lines: full TRUNCATED 4/4 (Haiku x3, Sonnet x1) at the 64,000-token output limit, stopping at line 4,965-4,985 (mean ~4,980): the last ~1,450 lines (22%) missing. 173 s / $0.41 (Haiku), 295 s / $1.22 (Sonnet). diff 3/3 correct, 168 tokens, 1.2 s, $0.086; tool 4/4 correct.

## Caveats
- Stdlib modules are well known to the models (memorisation likely helps exact retyping); private code may drift more.
- One-line bugs with clear reports; messy multi-site edits are where SEARCH blocks can fail to match.
- Claude only; Gemini Helium not tested (Gemini key has 0 quota). Google's 40% figures are their internal numbers.
- Over the ~$5 lab guideline ($17), mostly from full-file rewrites (the thing being measured).
