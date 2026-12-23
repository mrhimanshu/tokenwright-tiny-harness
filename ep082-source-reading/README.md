# EP082: Does Opus 5.6 really read the sources?

A data-room test of Anthropic's 21 Dec 2026 claim that Claude Opus 5.6 "reads sources deeply" (Hebbia: it found a loan amendment filed only as an exhibit).

- `cases.py` builds seeded synthetic data rooms: `python cases.py 12` (25 files) and `python cases.py 6 big` (85 files).
- `run.py <model> <case> <rep>` runs one agent (tools: list_files, read_file with 2,000-char pages); set `CASES=cases_big OUT=results_big.jsonl` for the big rooms. Needs `ANTHROPIC_API_KEY` (edit the key line).
- `score.py` scores the JSON answer; `summarize.py` prints the table. Results and the full write-up: `DATA.md`.

Video: Tokenwright on YouTube.
