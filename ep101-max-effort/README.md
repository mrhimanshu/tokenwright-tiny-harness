# EP101: Is Claude's max effort ever worth it? (Grok 5's "high = max", tested on Claude)

Video: Tokenwright, "Claude's Max Effort Only Won 3 of 53 Puzzles" (Jan 2027).

A difficulty ladder of puzzles with exact answers (logic grids up to 10 houses x 8 facts, long multiplication up to 80x80 digits,
sudoku up to hard, the numbers game with 7 numbers), one message per puzzle, no tools, `output_config.effort` low/high/max,
`max_tokens` 128,000. Claude Haiku 5.5, Sonnet 5.6, Opus 5.6 (hardest rungs).

- `gen.py` / `sudoku.py` / `zsolve.py` / `merge_items.py`: puzzle generators (fixed seeds) -> `items.json`
- `run.py <model> <efforts> <reps> [filter]`: runner + scorer, appends `results.jsonl` (every reply's tail, tokens, time, cost)
- `analyze.py` -> `summary.json`, `DATA.md`

Headline (Sonnet 5.6, 53 paired puzzles): high 46, max 49; max solved 3 that high missed (all search puzzles), never the reverse;
max used ~2.4x the tokens and hit the 128k ceiling 4 times with no answer. Haiku 5.5: max worse than high (49 vs 51 of 65).
Key in `~/.config/anthropic/key`.
