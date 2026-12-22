# EP081 DATA: Sonnet 5.6 vs Opus 5.5 (and Opus 5.6, Sonnet 5.5, Haiku 5.5) on hidden-test coding tasks (22 Dec 2026, 22:15-23:05 UTC)

## Setup
- 12 single-function Python tasks written as specs (tasks.py). The model replies once with a module; check.py imports it and runs hidden differential tests vs a reference (Python itself, or our reference checked against RFC 3986 section 5.4 examples / hand cases). Per-call timeout 1 s.
  - Everyday (6): calc 1,500 cases (int expression parser, Python semantics, no eval/ast), resolve 1,500 (RFC 3986 5.2 resolution), split 1,500 (shlex.split rules), cron 600 (next fire time, Vixie day rule), dpkg 1,500 (Debian version compare), regex 1,000 (mini regex engine, nested quantifiers must not hang).
  - Hard (4): fmt 1,500 (format(int, spec) incl. ValueErrors), pint 1,500 (int(s, base): underscores, prefixes, base 0, Unicode digits), fnm 1,500 (fnmatch.fnmatchcase incl. 3.11 empty-range rule), round 1,500 (round(x, n), bit-exact incl. signed zero).
  - Very hard (2): emph 1,500 (CommonMark 0.31.2 inline emphasis + code spans + escapes; reference markdown-it-py 4.4.0 "commonmark" preset), ffmt 1,500 (format(float, spec) types e/f/g/%/none, every flag).
  - One full pass = 16,600 hidden cases.
- Models: claude-opus-5-5, claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6 (API defaults: adaptive thinking, effort medium), plus claude-sonnet-5-6 effort low, claude-haiku-5-5 default and effort low. max_tokens 64,000, streaming, one shot, no tools, no system prompt.
- Reps: everyday 1, hard 3, emph 3, ffmt 6 (main four models + Sonnet 5.6 low) / 3 (Haiku arms). 27 runs per main model, 183 runs total, $11.96 at list prices (Opus $4/$20, Sonnet $2/$10, Haiku $0.10/$0.50 per 1M in/out; anthropic.com and platform docs, 22 Dec 2026).
- Solved = 100% of hidden cases AND no banned call/import in the code (checked on code with comments and strings removed; codescan.py). The first banned check ran on raw text and flagged docstrings / error messages ("int() base must be..."), 32 false positives, all re-scored (results_raw.jsonl keeps the original flags). Manual review: no solution used eval/format()/round()/decimal for the core logic; %-formatting appears only in error messages.
- "Suite" numbers = mean per task (over reps) summed over the 12 tasks = one attempt at each task.

## Results (summary.txt)
| arm | runs | solved | suite cost | suite time | suite output tokens | mean out tokens/run |
|---|---|---|---|---|---|---|
| Opus 5.5 | 27 | 27 | $1.33 | 558 s (9.3 min) | 65,403 | 9,266 |
| Opus 5.6 | 27 | 27 | $0.75 | 280 s | 36,650 | 4,546 |
| Sonnet 5.5 | 27 | 24 | $0.60 | 424 s | 59,025 | 8,023 |
| Sonnet 5.6 | 27 | 26 | $0.32 | 181 s (3.0 min) | 31,052 | 3,730 |
| Sonnet 5.6 low | 27 | 27 | $0.285 | 160 s | 27,512 | 3,218 |
| Haiku 5.5 | 24 | 21 | $0.065 | 550 s (9.2 min) | 129,650 | 14,583 |
| Haiku 5.5 low | 24 | 19 | $0.047 | 402 s | 92,743 | 10,246 |

- Everyday tier: every arm 6/6. Hard tier: the four main models 48/48 (Haiku default 11/12, low 11/12: format(int) "05c" raised ValueError, Python returns "00000"). emph: main four 12/12, Haiku low 2/3.
- ffmt (6 tries): Opus 5.5 6/6, Opus 5.6 6/6, Sonnet 5.6 5/6, Sonnet 5.6 low 6/6, Sonnet 5.5 3/6; Haiku 1/3, Haiku low 0/3.
  - Sonnet 5.6 miss (r0): 1,428/1,500 (4.8% wrong): format(0.00054960..., "5.0") Python '0.0005' (precision 0 with no type is treated as 1), Sonnet '0.0005000'.
  - Sonnet 5.5 misses: r1, r2 1,485/1,500 (format(-0.0, "-.1") Python '-0e+00', got '-0.0'); r0 1,264/1,500 ("0.4F" read wrongly: '-469.1' vs '-469.1217').
- Cost: Sonnet 5.6 suite = 24% of Opus 5.5 (4.1x cheaper), 32% of the time; Opus 5.5 wrote 2.1x the output tokens (mostly thinking). Sonnet 5.6 vs Sonnet 5.5: same price per token, 53% of the tokens, 53% of the cost. Opus 5.6 vs 5.5: 56% of tokens and cost, still 27/27.
- Haiku: whole suite 6.5 cents (20x cheaper than Opus 5.5) but as slow as Opus 5.5 (thinks ~130k tokens per suite).

## Caveats
- Single-function tasks with full specs; not multi-file codebases or agent runs (Anthropic's own Claude Code note: Sonnet 5.6 ~10% more cost at defaults there, because it loads more tools).
- Python's quirks are well documented; memory helps. 6 tries on the deciding task is a small sample (Sonnet 5.6 low 6/6 vs default 5/6 is within noise).
- Default effort for the main comparison. Anthropic's "beats Opus 5.5" figure (FrontierCode 52.1 vs 47.3) is at Xhigh.
- Over the ~$5 lab guideline ($11.96): Opus 5.5 float-format runs cost ~$0.50 each, and the hard tiers were added after the first tier was too easy.
