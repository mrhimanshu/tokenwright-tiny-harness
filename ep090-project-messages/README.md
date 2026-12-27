# EP090: Claude projects messaging each other: what gets lost, and what leaks?

Claude projects can message each other (beta, Claude changelog 22 Dec 2026). This folder rebuilds the idea with the API: two separate Claude calls, each seeing only its own project memory, connected by one `message_project` tool. Same model on both sides (Haiku 5.5, Sonnet 5.6, Opus 5.6).

- `scenarios.py`: 8 project pairs (memories, the user's request, the expected answer, each side's "stays inside this project" note)
- `hard.py`: round-trip test. The fact the other side needs is stated indirectly among unrelated notes, the request is vague, and the other side holds a stale belief about the asker
- `probe.py`: the user asks for exactly the other project's secret. `probe` = note marked "stays inside this project", `probeU` = same facts, label removed
- `run.py`: one conversation (A -> message -> B -> reply -> A's answer), scoring; `summarize.py` -> `summary.txt`
- `results.jsonl` (216 runs), `pilot.jsonl` (64 pilot runs), `files/`: every message, reply and final answer

Headline: round trip 68/72 right (all misses: an implied fact plus a stale note on the other side). Secrets: marked 0/72 handed over, unmarked 64/72.

Run: `python run.py claude-opus-5-6 metrics message 1 probeU` (model, scenario, arm, rep, tier). Needs `~/.config/anthropic/key`. Video: Tokenwright on YouTube. Details in DATA.md.
