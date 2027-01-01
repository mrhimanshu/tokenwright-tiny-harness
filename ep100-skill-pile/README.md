# EP100: does a big pile of skills make Claude skip the one it needs?

Tokenwright episode 100 (1 Jan 2027). Tests the claim behind Elemental Agent Skills ("most agent setups accumulate dozens of skills... a project needs exactly three", github.com/frankchu91/elemental-agent-skills) by measuring skill selection as the library grows.

- `gen.py`: builds the 599-skill library (120 areas x 5) and 75 requests with Claude Sonnet 5.6. `terse.py`: adds a 3-9 word version of each request.
- `run.py <model> <arm> <rep>`: Claude Code-style `Skill` tool listing n skills; arms n3, sib5, n60, n200, n599. `STYLE=terse|detailed`.
- `sweep.sh`: the full sweep. `analyze.py`: summary.json + DATA.md.
- `results.jsonl`: every call (4,350), with the skill picked and the first 300 characters of any text reply.

Results and limits: see DATA.md. Needs `anthropic` and a key in ~/.config/anthropic/key.
