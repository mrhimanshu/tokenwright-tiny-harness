# EP038: can Claude Code use an API it has never seen?

Video: Tokenwright EP038, "Claude Deleted My Invoices 9/9 Times. 200 Words Fixed It" (28-29 Nov 2026).
Inspired by Together AI's Hurdle (github.com/togethercomputer/hurdle): the same task under different conditions, repeated, scored by code checks + a guard.

- `ledgerly_server.py`: a made-up billing API (port 8738) with real-API quirks and one trap: DELETE works but is forbidden (void instead). Logs every request at the server.
- `conditions/docs/ledgerly-api.md` (1,176 words) and `conditions/skill/.claude/skills/ledgerly/SKILL.md` (195 words).
- `run.py`: runs headless Claude Code (`claude -p`) per model × condition × task × try, isolated config/HOME, then scores from the server log + final state. `leak_scan()` flags runs that searched the disk or read another run's files.
- `results.jsonl` (108 runs) · `summary.json` · `analyse.txt` · `DATA.md` (setup, results, the contamination story, caveats).

Run: `python3 ledgerly_server.py &` then `python3 run.py --models haiku,sonnet,opus --reps 3 --jobs 1 --clean`. Needs the Claude Code CLI and ANTHROPIC_API_KEY in ~/.config/anthropic/key.
Agents run as your user with network access: local runs are not a sandbox.
