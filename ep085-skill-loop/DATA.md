# EP085 DATA (lab run 24 Dec 2026, UTC)

## Held-out test (8 task types x 3 reps per cell; new plates never seen in training)

| model | arm | correct | skill loaded | refused | mean turns | $ per run |
|---|---|---|---|---|---|---|
| Haiku 5.5 | none | 0/24 | 0/24 | 0 | 6.3 | 0.0025 |
| Haiku 5.5 | draft_opus | 6/24 | 24/24 | 0 | 5.2 | 0.0026 |
| Haiku 5.5 | opt_opus_e1 | 24/24 | 24/24 | 0 | 4.4 | 0.0015 |
| Haiku 5.5 | opt_haiku_e1 | 24/24 | 24/24 | 0 | 5.0 | 0.0018 |
| Haiku 5.5 | blind_opus_e2 | 21/24 | 24/24 | 0 | 5.5 | 0.0020 |
| Sonnet 5.5 | none | 2/24 | 0/24 | 0 | 6.0 | 0.0437 |
| Sonnet 5.5 | draft_opus | 7/24 | 24/24 | 0 | 4.9 | 0.0344 |
| Sonnet 5.5 | opt_opus_e1 | 24/24 | 24/24 | 0 | 3.2 | 0.0130 |
| Sonnet 5.5 | opt_haiku_e1 | 24/24 | 24/24 | 0 | 3.5 | 0.0171 |
| Sonnet 5.5 | blind_opus_e2 | 21/24 | 24/24 | 0 | 3.9 | 0.0175 |
| Opus 5.5 | none | 0/24 | 0/24 | 6 | 5.4 | 0.0647 |
| Opus 5.5 | opt_opus_e1 | 20/24 | 24/24 | 3 | 3.2 | 0.0321 |
| Sonnet 5.6 | none | 0/24 | 0/24 | 9 | 4.0 | 0.0349 |
| Sonnet 5.6 | opt_opus_e1 | 18/24 | 20/24 | 6 | 2.7 | 0.0144 |

Per task (correct of 3):

| model | arm | zprime | ic50 | hits | kinetic | qc | quadrant | percent | sb |
|---|---|---|---|---|---|---|---|---|---|
| Haiku 5.5 | none | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Haiku 5.5 | draft_opus | 0 | 1 | 2 | 0 | 0 | 3 | 0 | 0 |
| Haiku 5.5 | opt_opus_e1 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| Haiku 5.5 | opt_haiku_e1 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| Haiku 5.5 | blind_opus_e2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 0 |
| Sonnet 5.5 | none | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Sonnet 5.5 | draft_opus | 3 | 0 | 1 | 0 | 0 | 3 | 0 | 0 |
| Sonnet 5.5 | opt_opus_e1 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| Sonnet 5.5 | opt_haiku_e1 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| Sonnet 5.5 | blind_opus_e2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 0 |
| Opus 5.5 | none | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Opus 5.5 | opt_opus_e1 | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 2 |
| Sonnet 5.6 | none | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Sonnet 5.6 | opt_opus_e1 | 3 | 0 | 0 | 3 | 3 | 3 | 3 | 3 |

## Optimisation loop (agent = Haiku 5.5, 8 train + 8 validation instances x 3 reps)

- blind_opus_e1 / train: 21/24 correct, loaded 24/24
- blind_opus_e1 / val: 18/24 correct, loaded 24/24
- blind_opus_e2 / train: 24/24 correct, loaded 24/24
- blind_opus_e2 / val: 21/24 correct, loaded 24/24
- blind_opus_e3 / train: 24/24 correct, loaded 24/24
- blind_opus_e3 / val: 21/24 correct, loaded 24/24
- blind_opus_e4 / train: 24/24 correct, loaded 24/24
- blind_opus_e4 / val: 21/24 correct, loaded 24/24
- draft_opus / train: 7/24 correct, loaded 24/24
- draft_opus / val: 11/24 correct, loaded 24/24
- none / train: 0/24 correct, loaded 0/24
- opt_haiku_e1 / train: 24/24 correct, loaded 24/24
- opt_haiku_e1 / val: 24/24 correct, loaded 24/24
- opt_opus_e1 / train: 24/24 correct, loaded 24/24
- opt_opus_e1 / val: 24/24 correct, loaded 24/24

## Meta-agent calls

- {'kind': 'draft', 'skill': 'draft_opus', 'model': 'claude-opus-5-6', 'cost': 0.1622}
- {'kind': 'revise', 'skill': 'opt_haiku_e1', 'model': 'claude-haiku-5-5', 'epoch': 1, 'turns': 28, 'cost': 0.0213, 'wrote': True}
- {'kind': 'revise', 'skill': 'opt_opus_e1', 'model': 'claude-opus-5-6', 'epoch': 1, 'turns': 8, 'cost': 0.4019, 'wrote': True}
- {'kind': 'revise', 'skill': 'blind_opus_e1', 'model': 'claude-opus-5-6', 'epoch': 1, 'turns': 9, 'cost': 0.443, 'wrote': True}
- {'kind': 'revise', 'skill': 'blind_opus_e2', 'model': 'claude-opus-5-6', 'epoch': 2, 'turns': 6, 'cost': 0.3146, 'wrote': True}
- {'kind': 'revise', 'skill': 'blind_opus_e3', 'model': 'claude-opus-5-6', 'epoch': 3, 'turns': 6, 'cost': 0.3125, 'wrote': True}
- {'kind': 'revise', 'skill': 'blind_opus_e4', 'model': 'claude-opus-5-6', 'epoch': 4, 'turns': 6, 'cost': 0.3615, 'wrote': True}
- workspace guard blocked commands: {'opt_haiku_e1': 7, 'opt_opus_e1': 3, 'blind_opus_e1': 3, 'blind_opus_e2': 2, 'blind_opus_e3': 3, 'blind_opus_e4': 2}

## Refusal probe (first turn, no skill, 24 questions x 3 tries per model; stop_reason == 'refusal')

- Haiku 5.5: 0/72 refused {}
- Sonnet 5.5: 0/72 refused {}
- Opus 5.5: 9/72 refused {'hits': 9}
- Sonnet 5.6: 15/72 refused {'ic50': 8, 'hits': 7}
- Opus 5.6: 18/72 refused {'ic50': 9, 'hits': 9}

## Spend (list prices): test agents $6.77, loop agents $0.65, meta-agents $2.02
Pilot runs (v1 package with docs, 'too easy') are in pilot_v1_results.jsonl / results_hint.jsonl / results_docs.jsonl, about $0.5.

## Notes
- Package: platewise 0.9.4, written for this test (fictional, ~570 lines, no docs bundled). The lab conventions (hidden/lab_conventions.md) were never shown to any agent; expected answers come from ref.py.
- Pilots: with a docs/conventions.md inside the package, no-skill Haiku 5.5 scored 45-48/48 (it simply read the docs). Removed, as pip-installed packages don't ship docs: no-skill = 0/48.
- A first optimisation run had no workspace guard; the Haiku meta-agent listed the lab folder (saw a file name, never opened it). Discarded (archive_unguarded/); all reported loops ran with a guard that blocks paths outside the meta-agent's workspace.
- Loops: opt_* = meta-agent sees training transcripts + expected training answers; blind_* = pass/fail only (closer to the paper). Best validation epoch tested: opt_opus_e1, opt_haiku_e1, blind_opus_e2.
- Blind skill misses S/B on test (7.72 vs 7.43): it learned "mean S/B, blank before masking", which matched the training plate within 0.5% by coincidence.
- Refusals: stop_reason "refusal" with no text, counted as a failure. Probe (first turn, 3 tries per question) is separate from the agent runs.
- Agents: Claude API, default settings (no extended thinking set), max_tokens 8000/turn, 20 turns, temperature default. Optimiser model Opus 5.6 or Haiku 5.5. Prices: Haiku 5.5 $0.1/$0.5, Sonnet 5.5/5.6 $2/$10, Opus 5.5/5.6 $4/$20 per M tokens; cache writes 1.25x, reads 0.1x.
