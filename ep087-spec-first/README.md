# EP087: GitHub Spec Kit's spec-first loop vs just asking (Claude, hidden tests)

Video: Tokenwright EP087 (YouTube @Tokenwright). Full numbers and caveats: [DATA.md](DATA.md).

- `tasks.py`: 8 clear feature requests (6 easy, 2 hard), written like real chat messages, with exact interfaces.
- `vague.py`: 3 vague requests + the product owner's private answer sheet.
- `check.py`: one hidden test per requirement; `ref/`: reference solutions that pass every test.
- `run.py`: arms `direct`, `checklist`, `speckit` (specify -> plan -> tasks -> implement in one conversation, with Spec Kit 1.5.1's own templates in `speckit_templates/`, MIT, (c) GitHub).
- `run_vague.py`: arms `direct`, `ask` (up to 5 questions), `speckit` (specify -> clarify -> plan -> tasks -> implement); owner simulated by Sonnet 5.6 with the answer sheet.
- `files/`, `files_vague/`: every conversation (`.conv.json`) and final module (`.py`). `results*.jsonl`: per-run scores, tokens, cost, time (`*_orig.jsonl` = before the loader / test-string fixes described in DATA.md).

Run: `python run.py claude-sonnet-5-6 speckit parking 0` (needs `ANTHROPIC_API_KEY` from `~/.config/anthropic/key` in this harness; edit the path in run.py).
