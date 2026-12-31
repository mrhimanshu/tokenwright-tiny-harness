# EP099: 100 edits in a row on the same file (Claude Haiku 5.5 / Sonnet 5.6 / Opus 5.6)

Inspired by Qwen-Image-3.5's claim of "pixel-level consistency across 100+ rounds of edits". Same loop, on Claude, with text files:
each round Claude gets the file it wrote last time plus the next change; the right file after every round is computed in code.

- `poster.py` makes the SVG poster (every element has an id) and the 100 changes (`BIG=1` for the 4x bigger version); `pixel.py` makes the 32x32 pixel picture and its 100 changes.
- `chain.py <model> <rewrite|tool|chat> <rep> [rounds]` runs one 100-round chain (env `EDITS=edits_big.json` / `edits_px.json`). Key in `~/.config/anthropic/key`.
- `analyze.py` -> `summary.json`; `px_detail.py` -> `px_detail.json`. Results table: `DATA.md`.
- `results.jsonl.gz`: every round of every chain, including the full file Claude produced.

Headline: 2,400 poster edits, 0 wrong values. On the pixel picture Haiku ended with 109-150 wrong pixels (96.5% of its stray pixels within 2 squares of the target: miscounting), Opus + find-and-replace was 99-100/100 clean.
Video: Tokenwright on YouTube.
