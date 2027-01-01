# EP101 DATA: is Claude's max effort ever worth it over high?

364 single-turn API calls, Claude API $31.31 at list prices (Haiku 5.5 $0.10/$0.50, Sonnet 5.6 $2/$10, Opus 5.6 $4/$20 per M tokens). max_tokens 128,000 (pilot at 64,000 in pilot.jsonl). output_config.effort; adaptive thinking default.

## By model and effort (all items)
| model | effort | n | solved | % | median out tok | mean out tok | median s | cost | $/solved | hit cap | refusals |
|---|---|---|---|---|---|---|---|---|---|---|---|
| haiku-5-5 | low | 65 | 45 | 69.2 | 19,649 | 31,401 | 72.7 | $1.02 | 0.0227 | 6 | 0 |
| haiku-5-5 | high | 65 | 51 | 78.5 | 19,152 | 34,375 | 71.5 | $1.12 | 0.022 | 6 | 0 |
| haiku-5-5 | max | 65 | 49 | 75.4 | 43,278 | 56,121 | 149.3 | $1.83 | 0.0373 | 14 | 0 |
| sonnet-5-6 | low | 39 | 30 | 76.9 | 2,690 | 4,246 | 19.5 | $1.69 | 0.0564 | 0 | 0 |
| sonnet-5-6 | high | 53 | 46 | 86.8 | 6,132 | 8,213 | 36.4 | $4.39 | 0.0955 | 0 | 0 |
| sonnet-5-6 | max | 53 | 49 | 92.5 | 12,436 | 22,504 | 68.2 | $11.97 | 0.2443 | 4 | 0 |
| opus-5-6 | high | 12 | 11 | 91.7 | 4,363 | 16,100 | 35.0 | $3.89 | 0.3537 | 0 | 0 |
| opus-5-6 | max | 12 | 12 | 100.0 | 9,731 | 22,321 | 71.5 | $5.38 | 0.4487 | 0 | 0 |

## Ladder (solved/n, median output tokens)
| model | family | level | low | medium | high | xhigh | max |
|---|---|---|---|---|---|---|---|
| haiku-5-5 | countdown | 1 (6 numbers) | 2/5 · 48,829 |  | 2/5 · 58,093 |  | 2/5 · 128,000 |
| haiku-5-5 | countdown | 2 (7 numbers) | 0/5 · 128,000 |  | 1/5 · 128,000 |  | 0/5 · 128,000 |
| haiku-5-5 | mult | 1 (15x15 digits) | 5/5 · 3,175 |  | 3/5 · 4,236 |  | 5/5 · 16,517 |
| haiku-5-5 | mult | 2 (30x30 digits) | 3/5 · 7,551 |  | 5/5 · 9,602 |  | 5/5 · 42,908 |
| haiku-5-5 | mult | 3 (50x50 digits) | 3/5 · 21,688 |  | 5/5 · 23,684 |  | 4/5 · 90,678 |
| haiku-5-5 | mult | 4 (80x80 digits) | 5/5 · 61,887 |  | 4/5 · 63,595 |  | 0/5 · 128,000 |
| haiku-5-5 | sudoku | 1 (36 clues) | 3/5 · 9,362 |  | 3/5 · 10,763 |  | 5/5 · 18,574 |
| haiku-5-5 | sudoku | 2 (22 clues, singles) | 2/5 · 25,298 |  | 4/5 · 28,295 |  | 3/5 · 48,120 |
| haiku-5-5 | sudoku | 3 (24 clues, hard) | 4/5 · 33,821 |  | 4/5 · 30,515 |  | 5/5 · 51,609 |
| haiku-5-5 | zebra | 1 (5x5) | 5/5 · 1,939 |  | 5/5 · 2,418 |  | 5/5 · 5,282 |
| haiku-5-5 | zebra | 2 (7x6) | 5/5 · 5,020 |  | 5/5 · 10,308 |  | 5/5 · 12,686 |
| haiku-5-5 | zebra | 3 (9x7) | 5/5 · 22,939 |  | 5/5 · 38,484 |  | 5/5 · 78,813 |
| haiku-5-5 | zebra | 4 (10x8) | 3/5 · 17,063 |  | 5/5 · 19,063 |  | 5/5 · 39,774 |
| sonnet-5-6 | countdown | 1 (6 numbers) | 1/3 · 2,348 |  | 2/3 · 6,172 |  | 2/3 · 9,318 |
| sonnet-5-6 | countdown | 2 (7 numbers) | 0/3 · 1,996 |  | 6/10 · 12,034 |  | 7/10 · 33,274 |
| sonnet-5-6 | mult | 1 (15x15 digits) | 3/3 · 652 |  | 3/3 · 1,036 |  | 3/3 · 2,748 |
| sonnet-5-6 | mult | 2 (30x30 digits) | 3/3 · 1,595 |  | 3/3 · 2,526 |  | 3/3 · 6,871 |
| sonnet-5-6 | mult | 3 (50x50 digits) | 3/3 · 3,851 |  | 3/3 · 5,886 |  | 3/3 · 12,352 |
| sonnet-5-6 | mult | 4 (80x80 digits) | 2/3 · 8,947 |  | 3/3 · 12,644 |  | 3/3 · 29,055 |
| sonnet-5-6 | sudoku | 1 (36 clues) | 3/3 · 2,360 |  | 3/3 · 2,885 |  | 3/3 · 6,630 |
| sonnet-5-6 | sudoku | 2 (22 clues, singles) | 2/3 · 3,969 |  | 3/3 · 7,320 |  | 3/3 · 16,286 |
| sonnet-5-6 | sudoku | 3 (24 clues, hard) | 2/3 · 4,795 |  | 8/10 · 7,554 |  | 10/10 · 15,963 |
| sonnet-5-6 | zebra | 1 (5x5) | 3/3 · 1,130 |  | 3/3 · 1,419 |  | 3/3 · 2,825 |
| sonnet-5-6 | zebra | 2 (7x6) | 3/3 · 1,680 |  | 3/3 · 2,360 |  | 3/3 · 6,662 |
| sonnet-5-6 | zebra | 3 (9x7) | 2/3 · 13,052 |  | 3/3 · 11,960 |  | 3/3 · 17,125 |
| sonnet-5-6 | zebra | 4 (10x8) | 3/3 · 5,004 |  | 3/3 · 6,458 |  | 3/3 · 16,992 |
| opus-5-6 | countdown | 2 (7 numbers) |  |  | 3/3 · 26,467 |  | 3/3 · 2,067 |
| opus-5-6 | mult | 4 (80x80 digits) |  |  | 3/3 · 26,478 |  | 3/3 · 52,064 |
| opus-5-6 | sudoku | 3 (24 clues, hard) |  |  | 2/3 · 3,171 |  | 3/3 · 11,531 |
| opus-5-6 | zebra | 4 (10x8) |  |  | 3/3 · 3,202 |  | 3/3 · 7,572 |

## Paired comparisons (same item)
- claude-haiku-5-5|high|max: n=65, both solved 44, only high 7 ['sudoku2_0', 'mult80_3', 'mult80_4', 'mult50_4', 'mult80_1', 'mult80_2', 'cd7_1000_1'], only max 5 ['mult15_0', 'mult15_3', 'sudoku1_4', 'sudoku1_3', 'sudoku3_4'], neither 9; output tokens 2,234,429 vs 3,647,918 (median ratio 2.01x); seconds 8,608 vs 13,102; cost $1.12 vs $1.827
- claude-haiku-5-5|low|high: n=65, both solved 41, only low 4 ['mult15_0', 'mult15_3', 'sudoku1_3', 'mult80_0'], only high 10 ['mult30_4', 'sudoku2_0', 'sudoku1_0', 'mult50_0', 'zebra10x8_0', 'sudoku2_4', 'zebra10x8_3', 'mult30_2', 'mult50_4', 'cd7_1000_1'], neither 10; output tokens 2,041,103 vs 2,234,429 (median ratio 1.17x); seconds 8,099 vs 8,608; cost $1.024 vs $1.12
- claude-haiku-5-5|low|max: n=65, both solved 40, only low 5 ['mult80_3', 'mult80_4', 'mult80_1', 'mult80_2', 'mult80_0'], only max 9 ['mult30_4', 'sudoku1_0', 'mult50_0', 'zebra10x8_0', 'sudoku1_4', 'sudoku2_4', 'zebra10x8_3', 'mult30_2', 'sudoku3_4'], neither 11; output tokens 2,041,103 vs 3,647,918 (median ratio 2.31x); seconds 8,099 vs 13,102; cost $1.024 vs $1.827
- claude-sonnet-5-6|high|max: n=53, both solved 46, only high 0 [], only max 3 ['sudoku3_2', 'cd7_1000_2', 'sudoku3_4'], neither 4; output tokens 435,296 vs 1,192,737 (median ratio 2.42x); seconds 3,074 vs 7,052; cost $4.395 vs $11.969
- claude-sonnet-5-6|low|high: n=39, both solved 29, only low 1 ['sudoku3_2'], only high 6 ['cd7_1000_1', 'sudoku2_1', 'cd6_101_0', 'mult80_2', 'sudoku3_1', 'zebra9x7_2'], neither 3; output tokens 165,621 vs 292,061 (median ratio 1.4x); seconds 1,138 vs 1,997; cost $1.692 vs $2.957
- claude-sonnet-5-6|low|max: n=39, both solved 30, only low 0 [], only max 7 ['cd7_1000_1', 'sudoku2_1', 'cd6_101_0', 'cd7_1000_2', 'mult80_2', 'sudoku3_1', 'zebra9x7_2'], neither 2; output tokens 165,621 vs 787,957 (median ratio 3.41x); seconds 1,138 vs 4,590; cost $1.692 vs $7.916
- claude-opus-5-6|high|max: n=12, both solved 11, only high 0 [], only max 1 ['sudoku3_2'], neither 0; output tokens 193,203 vs 267,862 (median ratio 2.04x); seconds 1,702 vs 1,959; cost $3.891 vs $5.384

## Notes
- Items: lab/items.json (65 = 5 per rung; generators gen.py, sudoku.py, zsolve.py; seeds fixed). Sonnet used items 0-2 of every rung (rep 0) plus items 0-4 x 2 reps on the two hardest search rungs (hard sudoku, 7-number countdown). Haiku: all 65 x 1 rep. Opus: items 0-2 of the 4 hardest rungs, high vs max.
- Scoring is exact: full grid (zebra, sudoku), exact integer (mult), expression using only the given numbers at most once that evaluates exactly to the target (countdown).
- Straight-road rungs (Sonnet, mult + zebra, 24 puzzles): high 24/24, max 24/24; max 2.0x (zebra) / 2.4x (mult) output tokens.
- Search rungs (Sonnet): hard sudoku high 8/10 vs max 10/10; countdown-7 high 6/10 vs max 7/10. All of max's countdown-7 misses = max_tokens at 128,000 (no text). Sonnet max hit the 128k cap 4 times (cd7_1000_0 x2, cd7_1000_2 r1, cd6_101_1), ~13.5 min and $1.28 each.
- High's countdown failures said so ("I couldn't find an exact expression for 9953. The closest I reached is 9952, which is 1 short"). High's sudoku3_2 failure claimed "This solves completely by logical elimination" with a duplicate 4 in row 1. Opus high missed the same sudoku (2 cells swapped); Opus max and Sonnet max solved it.
- Haiku 5.5: max worse than high (49 vs 51 of 65), 14 cap hits; 80x80 mult high 4/5, max 0/5 (all at the cap).
- Pilot (pilot.jsonl, 64k cap, separate items): Sonnet high solved 80x80 digit multiplication, 10x8 grids and hard sudoku; Haiku max hit the 64k cap on 50- and 80-digit multiplication -> raised to 128k for the sweep. 120-digit multiplication got stop_reason "refusal" with 0 tokens on Sonnet 5.6 (high and max), so the ladder stops at 80 digits.
- A kill/restart race ran 1 key twice (Sonnet max cd7_1000_4 r0); analysis keeps the first result, cost counts both.
