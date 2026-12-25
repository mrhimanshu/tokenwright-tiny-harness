# EP086: Opus lead + Haiku subagents vs each model alone

Kimi K3.2 Flash was pitched as "the cheaper worker you run in parallel fleets while Pro handles planning".
This tests that split on Claude: Opus 5.5 lead (no terminal) delegating to Haiku 5.5 subagents (bash), against Haiku / Sonnet / Opus alone,
on `harbor`, a fictional 562-file Python monorepo with 13 trap questions (10 single-fact + 3 whole-repo audits). n = 3 per question per arm.

- `gen.py` builds `repo/` and `questions.json` (answers computed or checked by running the code).
- `agent.py <arm> <qid> <rep>` runs one attempt (arms: solo_h55, solo_s55, solo_o55, fleet, fleet_p, fleet_v). Needs an Anthropic key in ~/.config/anthropic/key.
- `summarize.py` -> `summary.json`. Results and caveats: `DATA.md`. Every transcript (lead + subagents): `runs/`.

Video: Tokenwright on YouTube.
