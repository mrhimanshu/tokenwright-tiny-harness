# EP046 data: Microsoft Freehand 0.1.2 vs Claude Code 2.1.336 (same Claude model, same tasks)

Runs on 4–5 Dec 2026 on the Quill cloud box (4 vCPU). Headless, default settings, fresh copy of each task per run, graded with the original tests restored. Cost = token counts x one price table (both harnesses), and it matches each tool's own cost report.

| model | harness | runs | passed | avg $/task | avg input tok | avg output tok | avg turns | avg secs | context edits |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | claude_code | 32 | 32/32 | $0.0060 | 124,027 | 5,996 | 6.3 | 26.5 | 0 |
| claude-haiku-5-5 | freehand | 32 | 32/32 | $0.0055 | 56,813 | 6,868 | 5.4 | 33.2 | 0 |
| claude-sonnet-5-5 | claude_code | 30 | 30/30 | $0.0403 | 69,196 | 1,344 | 4.4 | 11.7 | 0 |
| claude-sonnet-5-5 | freehand | 30 | 30/30 | $0.0282 | 13,221 | 1,437 | 3.8 | 16.0 | 0 |
| claude-opus-5-5 | claude_code | 20 | 20/20 | $0.1358 | 80,905 | 1,632 | 4.2 | 16.7 | 0 |
| claude-opus-5-5 | freehand | 20 | 20/20 | $0.0939 | 16,573 | 1,858 | 4.0 | 21.0 | 0 |

## Ratios (Freehand vs Claude Code)

- claude-haiku-5-5: cost +8% cheaper · input tokens 0.46x · output tokens 1.15x · time 1.25x · passes 32/32 vs 32/32
- claude-sonnet-5-5: cost +30% cheaper · input tokens 0.19x · output tokens 1.07x · time 1.37x · passes 30/30 vs 30/30
- claude-opus-5-5: cost +31% cheaper · input tokens 0.20x · output tokens 1.14x · time 1.26x · passes 20/20 vs 20/20

## Easy (EP005 t1–t5) vs hard (t6–t10)

| model | harness | set | passed | avg $/task | avg input tok | avg secs |
|---|---|---|---|---|---|---|
| claude-haiku-5-5 | claude_code | easy | 15/15 | $0.0027 | 90,149 | 7.8 |
| claude-haiku-5-5 | claude_code | hard | 17/17 | $0.0089 | 153,919 | 43.0 |
| claude-haiku-5-5 | freehand | easy | 15/15 | $0.0017 | 18,835 | 8.9 |
| claude-haiku-5-5 | freehand | hard | 17/17 | $0.0088 | 90,322 | 54.6 |
| claude-sonnet-5-5 | claude_code | easy | 15/15 | $0.0304 | 66,211 | 7.3 |
| claude-sonnet-5-5 | claude_code | hard | 15/15 | $0.0502 | 72,182 | 16.0 |
| claude-sonnet-5-5 | freehand | easy | 15/15 | $0.0167 | 11,315 | 11.1 |
| claude-sonnet-5-5 | freehand | hard | 15/15 | $0.0397 | 15,127 | 20.8 |
| claude-opus-5-5 | claude_code | easy | 10/10 | $0.1022 | 75,928 | 9.7 |
| claude-opus-5-5 | claude_code | hard | 10/10 | $0.1694 | 85,882 | 23.7 |
| claude-opus-5-5 | freehand | easy | 10/10 | $0.0678 | 16,430 | 12.5 |
| claude-opus-5-5 | freehand | hard | 10/10 | $0.1201 | 16,716 | 29.5 |

## Per task (passed, avg $)

| model | harness | t1_shop | t2_slug | t3_page | t4_cli | t5_rename | t6_ledger | t7_logs | t8_cache | t9_sweep | t10_semver |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | claude_code | 3/3 $0.0039 | 3/3 $0.0024 | 3/3 $0.0024 | 3/3 $0.0025 | 3/3 $0.0024 | 3/3 $0.0049 | 3/3 $0.0034 | 3/3 $0.0039 | 3/3 $0.0068 | 5/5 $0.0187 |
| claude-haiku-5-5 | freehand | 3/3 $0.0044 | 3/3 $0.0011 | 3/3 $0.0011 | 3/3 $0.0011 | 3/3 $0.0009 | 3/3 $0.0028 | 3/3 $0.0026 | 3/3 $0.0036 | 3/3 $0.0052 | 5/5 $0.0215 |
| claude-sonnet-5-5 | claude_code | 3/3 $0.0364 | 3/3 $0.0341 | 3/3 $0.0284 | 3/3 $0.0300 | 3/3 $0.0232 | 3/3 $0.0414 | 3/3 $0.0311 | 3/3 $0.0435 | 3/3 $0.0525 | 3/3 $0.0823 |
| claude-sonnet-5-5 | freehand | 3/3 $0.0375 | 3/3 $0.0135 | 3/3 $0.0126 | 3/3 $0.0115 | 3/3 $0.0082 | 3/3 $0.0257 | 3/3 $0.0189 | 3/3 $0.0315 | 3/3 $0.0359 | 3/3 $0.0863 |
| claude-opus-5-5 | claude_code | 2/2 $0.1475 | 2/2 $0.0904 | 2/2 $0.0994 | 2/2 $0.0983 | 2/2 $0.0752 | 2/2 $0.1277 | 2/2 $0.1243 | 2/2 $0.1556 | 2/2 $0.1863 | 2/2 $0.2532 |
| claude-opus-5-5 | freehand | 2/2 $0.1805 | 2/2 $0.0451 | 2/2 $0.0455 | 2/2 $0.0424 | 2/2 $0.0254 | 2/2 $0.0729 | 2/2 $0.0703 | 2/2 $0.1055 | 2/2 $0.1236 | 2/2 $0.2283 |

## Failures (0)


Total runs: 164 · total API spend: $7.02

## Notes for the script
- First request, prompt "Reply with just OK", Sonnet 5.5 (first_call.json): Claude Code 17,514 input tokens ($0.0151); Freehand 1,361 ($0.0034). 12.9x.
- Small jobs (t2–t5) on Opus: Freehand $0.025–$0.046 vs Claude Code $0.075–$0.099 (2–3x cheaper). The saving is mostly a fixed overhead per request.
- t1_shop (one 820-line file) is the only task where Freehand cost more on all three models (Opus $0.18 vs $0.15). In both Opus runs it ran
  `cat shop/*.py` on turn 2: 40,165 characters (~21k tokens) into context at once, written to cache at 1.25x. Claude Code read 112k tokens,
  but almost all as cache reads at 0.1x. Freehand never pruned that dump from transcript.json (context edits: 0 in all 82 Freehand runs).
- t10_semver (hidden tests): Freehand cost more on Haiku ($0.0215 vs $0.0187) and Sonnet ($0.0863 vs $0.0823), less on Opus ($0.228 vs $0.253).
- Defaults matter: Freehand 0.1.2 runs Claude at reasoning effort "high" by default (session config.json); Claude Code ran at its own default.
- Accuracy: 164 of 164 runs passed (82 per harness). Our tasks are far easier than Terminal-Bench 4, so this can't confirm or refute +5.1 points.
- API spend: $7.02 for the 164 race runs (+ $0.02 pilot, + $0.02 first-call check). Over the ~$5 guideline because Opus 5.5 cost ~$0.11/run.
