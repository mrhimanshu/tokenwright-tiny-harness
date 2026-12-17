# EP071: how many steps can Claude hold? (π1's "task horizon", tested in a text kitchen)

Physical Intelligence's π1 post (16 Dec 2026) puts Claude Fable 5.2 at a 20-second physical task horizon. This tests the planning/state-tracking half in text:
12 objects, 8 places, 200 numbered instructions per task (swaps, "everything in the sink except the jar", "back where it started", "where the spoon was right after step 41"...).
Ground truth is simulated; every step is graded; the first wrong step ends the run (its horizon).

- `world.py`: task generator (seeded), parser, grader.
- `run.py <model> blind|sighted <seeds> [N]`: blind = all 200 at once; sighted = 10 at a time with the real current state + the log of its own moves.
- `analyse.py`, `examples.py`, `regrade.py`: summaries, first mistakes, re-grade blind runs.
- `results.jsonl`: every run with every reply. `results_sighted_v1_parserbug.jsonl`: first sighted runs, discarded (see DATA.md).

Results and caveats: [DATA.md](DATA.md). Video: Tokenwright on YouTube. Key read from ~/.config/anthropic/key.
