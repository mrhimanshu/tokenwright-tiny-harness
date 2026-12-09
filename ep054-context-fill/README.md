# EP054: does Claude get dumber as its 1M context window fills?

Tokenwright episode 54 (9 Dec 2026). Story: Google Antigravity's new context-window meter (AlphaSignal, 8 Dec 2026).
A fake coding session (Python 3.11 stdlib files read as tool output) padded to 1%–98% of Claude Haiku 5.5's 1M window,
10 planted project settings (some changed later via git diffs, some with rejected proposals), then "what are the current values?".
Results: DATA.md (300 questions, 0 stale answers; cost per question ~350x and first token ~9.5x slower at 98% full).

```
export ANTHROPIC_API_KEY=...
python fill.py calib                          # chars per token for the filler (count_tokens)
MODE=easy  sh sweep.sh haiku 10000 100000 250000 500000 950000
MODE=hard  sh sweep.sh haiku 10000 250000 950000
MODE=chain sh sweep.sh haiku 10000 950000
python analyse.py                             # -> summary.json
```
Filler path is /usr/lib/python3.11/*.py (edit SRC in fill.py). Full sweep cost about $6 on Haiku 5.5.
