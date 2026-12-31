# EP099 DATA: 100 edits in a row on the same file (Claude Haiku 5.5 / Sonnet 5.6 / Opus 5.6)

Run 31 Dec 2026, 22:04-22:50 UTC. Effort low, no thinking. Each round Claude gets the file it wrote last time plus the next change (Qwen's 'feed the last output back' loop).
100 fixed changes per file (same list for every run), 3 runs per setup. Truth after every round computed in code. Broken replies (unparsable SVG / wrong grid shape) are discarded and the last good file is kept, so that change is lost (no retry).
Total: 4,200 edits, Claude API $35.32 at list prices (Haiku 5.5 $0.10/$0.50, Sonnet 5.6 $2/$10, Opus 5.6 $4/$20 per M tokens; chat arm uses prompt caching).

## Arms
- rewrite: reply with the whole file in one code block.
- tool: a str_replace(old_str, new_str) tool (must match once; errors returned, up to 4 turns).
- chat: one conversation, file pasted once, then only the change requests; whole file each reply (Haiku only).

## Files
- poster.svg: 2,887 chars, 26 elements, every element has an id (prices, names, sun, star, badge...). Changes: prices, renames, colours, moves, titles.
- poster_big.svg: 11,783 chars, adds a 300-point hill path and 60 star circles (Haiku only).
- picture.txt: 32x32 pixel art (coffee cup), one letter per pixel; changes 'set the pixel at row r, column c to X' (70%) or a 3-6 pixel run in one row.

## Poster results (all 2,400 edits: 0 wrong values, every round byte-identical to the truth)

| file | model | arm | edits | edit applied | wrong values (cumulative) | byte-identical rounds | mean output tokens | mean s | cost $ |
|---|---|---|---|---|---|---|---|---|---|
| big | h55 | rewrite | 300 | 300 | 0 | 300 | 7188 | 19.71 | 1.297 |
| big | h55 | tool | 300 | 300 | 0 | 300 | 142 | 1.54 | 0.487 |
| small | h55 | chat | 300 | 300 | 0 | 300 | 1430 | 4.39 | 0.454 |
| small | h55 | rewrite | 300 | 300 | 0 | 300 | 1440 | 4.34 | 0.262 |
| small | h55 | tool | 300 | 300 | 0 | 300 | 136 | 1.96 | 0.141 |
| small | o56 | rewrite | 300 | 300 | 0 | 300 | 1429 | 9.63 | 10.409 |
| small | s56 | rewrite | 300 | 300 | 0 | 300 | 1439 | 7.17 | 5.234 |
| small | s56 | tool | 300 | 300 | 0 | 300 | 105 | 1.86 | 2.71 |

## Pixel picture results (per run: r1 / r2 / r3)

clean round = the asked pixels changed and nothing else. stray = pixels changed that weren't asked for. broken = reply with a row of the wrong length (discarded). wrong@100 = pixels differing from the truth after round 100 (includes lost edits).

| model | arm | clean rounds | missed edits | stray pixels | broken replies | wrong@100 | first error round | cost $ |
|---|---|---|---|---|---|---|---|---|
| h55 | rewrite | 48 / 36 / 36 | 42 / 52 / 52 | 70 / 71 / 74 | 8 / 11 / 9 | 137 / 149 / 150 | 2 / 1 / 2 | 0.188 |
| h55 | tool | 50 / 53 / 59 | 47 / 41 / 38 | 85 / 67 / 56 | 2 / 6 / 3 | 148 / 123 / 109 | 2 / 2 / 2 | 0.219 |
| s56 | rewrite | 70 / 98 / 66 | 3 / 0 / 1 | 21 / 4 / 15 | 22 / 0 / 29 | 71 / 3 / 74 | 34 / 39 / 33 | 2.475 |
| s56 | tool | 96 / 95 / 90 | 4 / 5 / 10 | 4 / 13 / 22 | 0 / 0 / 0 | 11 / 29 / 48 | 28 / 34 / 34 | 2.329 |
| o56 | rewrite | 87 / 88 / 83 | 0 / 0 / 1 | 0 / 2 / 4 | 13 / 11 / 14 | 22 / 22 / 23 | 32 / 32 / 5 | 4.624 |
| o56 | tool | 99 / 100 / 99 | 1 / 0 / 1 | 4 / 0 / 4 | 0 / 0 / 0 | 8 / 0 / 8 | 86 / None / 86 | 4.498 |

Haiku stray pixels by distance from the target (Chebyshev, all 6 runs): 1 square 398, 2 squares 10, 3+ 15 (total 423; 96.5% within 2).
Broken replies: Sonnet rewrite rows of 33 characters (one pixel too long); Opus rewrite rows of 31 (one pixel short); Haiku both.
Opus tool runs 1 and 3: the same edit (round 86, 'In row 31, set columns 18 to 21 to K') painted row 32 instead. Run 2: 100/100 clean.
Haiku's very first edit (row 8, column 26) landed on row 9 in rewrite run 2; every other Haiku run made its first error at round 2.

## Files
poster.py / pixel.py (files + changes + truth), chain.py (the loop), analyze.py, px_detail.py, results.jsonl (every round incl. the file Claude produced), summary.json, px_detail.json.
