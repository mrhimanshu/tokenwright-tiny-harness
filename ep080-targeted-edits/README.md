# EP080: whole file vs targeted edit (Claude Haiku / Sonnet / Opus 5.5)

Tokenwright episode: "Whole File or Just the Change? Claude Used 28x the Tokens" (22 Dec 2026).
Tests the question behind Google's Gemini Helium claim ("targeted changes instead of rewriting surrounding code") on Claude.

- `setup.sh` copies 8 CPython 3.11 stdlib modules into `src/` (needs Python 3.11 sources at /usr/lib/python3.11).
- `tasks.py` plants one one-line bug per file; the perfect fix restores the original file.
- `run.py <model> <task> <arm> <rep>`: arms `full` (whole file), `diff` (SEARCH/REPLACE), `tool` (str_replace tool), `free` (no format). Appends `results.jsonl`, writes `files/<tag>.py`.
- `check.py <task> <file>`: bug check + differential fuzz vs the original module.
- `summarize.py` -> `summary.json` / `summary.txt`. Results and caveats: `DATA.md`.
Key in `~/.config/anthropic/key`. 166 runs cost $17 at list prices.
