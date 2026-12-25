# EP087 DATA: GitHub Spec Kit's spec-first loop vs a direct prompt, on Claude (25 Dec 2026, 22:10-23:10 UTC)

## Setup
- 11 small Python features written like real requests (chatty paragraph, details buried), each with an exact interface; hidden tests, one per requirement (check.py), validated on reference solutions (ref/).
  - Clear tier, easy (6): invoice 12 checks, ratelimit 11, duration 12, slug 12, leaderboard 10, splitbill 10.
  - Clear tier, hard (2, added after the easy tier all passed): parking 16 (car park fees, interacting rules), ledger 16 (warehouse stock ledger with FIFO backorders).
  - Vague tier (3): latefee, shipping, password; 7 checks each. The request leaves decisions out ("there's a cap", "the usual stuff"). A simulated product owner (Sonnet 5.6 + a private answer sheet, vague.py) answers ONLY what is asked; "your call" otherwise.
- Arms, clear tier: direct (one message), checklist (one message: list every requirement first, write, re-check), speckit (one conversation: /speckit.specify -> plan -> tasks -> implement, using Spec Kit 1.5.1's own spec/plan/tasks templates, copied verbatim, MIT).
- Arms, vague tier: direct (no questions), ask ("you can ask me up to 5 questions first"), speckit (specify -> clarify, max 5 questions, Spec Kit's multiple-choice-with-recommendation format -> owner answers -> plan -> tasks -> implement).
- Models: claude-haiku-5-5 and claude-sonnet-5-6, API defaults (adaptive thinking), max_tokens 64,000, prompt caching on. n = 3 per task x arm x model. 306 runs.
- Costs at list prices (Haiku $0.10/$0.50, Sonnet $2/$10 per M; cache write 1.25x, read 0.1x). Lab total $8.55 (clear $5.96, vague $2.39, owner $0.20).

## Results: clear requests (8 tasks x 3 reps = 24 runs per arm; summary.txt)
| model | arm | hidden checks | cost / task | median time | median output tokens |
|---|---|---|---|---|---|
| Haiku 5.5 | direct | 297/297 | $0.0017 | 12.8 s | 3,093 |
| Haiku 5.5 | checklist | 297/297 | $0.0032 | 24.4 s | 5,863 |
| Haiku 5.5 | Spec Kit | 297/297 | $0.0216 (12.7x) | 147 s (11.5x) | 37,148 |
| Sonnet 5.6 | direct | 297/297 | $0.0157 | 8.7 s | 1,456 |
| Sonnet 5.6 | checklist | 297/297 | $0.0281 | 16.1 s | 2,645 |
| Sonnet 5.6 | Spec Kit | 297/297 | $0.1779 (11.3x) | 79 s (9.1x) | 13,588 |
- Every arm solved every task, every time, incl. the hard tier (parking/ledger: 96/96 in every arm).
- Spec Kit's documents (median, Sonnet): spec 10,469 chars, plan 5,151, tasks 6,727 = ~22,000 characters of planning before the code. Haiku: ~47,000 chars (spec 15,742, plan 13,317, tasks 18,155).
- Code size: Sonnet 73 lines direct vs 78 Spec Kit; Haiku 82 vs 152 (Spec Kit Haiku code twice as long).
- Harness note: 2 Haiku Spec Kit modules (leaderboard r1, ledger r0) first scored 0 because check.py loaded modules without sys.modules (dataclasses crash). Fixed the loader, re-scored all files (recheck.py): both 100%. results_orig.jsonl keeps the first scores.

## Results: vague requests (3 tasks x 3 reps = 9 runs per arm, 63 checks)
| model | arm | hidden checks | solved | cost / task | median time |
|---|---|---|---|---|---|
| Haiku 5.5 | direct (no questions) | 13/63 (21%) | 0/9 | $0.0009 | 8.3 s |
| Haiku 5.5 | ask (<= 5 questions) | 62/63 (98%) | 8/9 | $0.0016 | 17 s |
| Haiku 5.5 | Spec Kit + clarify | 51/63 (81%) | 4/9 | $0.0196 | 128 s |
| Sonnet 5.6 | direct (no questions) | 25/63 (40%) | 0/9 | $0.0171 | 8.2 s |
| Sonnet 5.6 | ask (<= 5 questions) | 63/63 (100%) | 9/9 | $0.0193 | 15 s |
| Sonnet 5.6 | Spec Kit + clarify | 51/63 (81%) | 4/9 | $0.2067 (10.7x ask) | 98 s |
- Why Spec Kit missed: the spec step writes guesses into "Assumptions" (e.g. all 3 Sonnet latefee specs: "the caller supplies every closed date ... does not assume weekends are closed"; "no grace period"). Clarify then asked multiple-choice questions mostly about the guesses it had flagged (fees, cap), each with its own guess as the recommended option. It never asked about Sundays in 5 of 6 latefee runs, and the owner's Sunday rule was lost (Sundays check failed 5/6, due-date-moves 6/6). By a keyword check of the owner's answers, ~17 of Spec Kit's 24 missed checks were decisions it never asked about.
- The plain "ask" arm asked open questions ("What are the daily fees? Is there a grace period? Should a closure on the due date itself affect the count?") and got the decisions.
- Test fix: password test strings first contained "abcd"/"1234"; Haiku legitimately added a no-sequential-runs rule when the owner said "your call", so the strings were changed to neutral ones and all files re-scored (summary uses the fixed tests).

## Caveats
- Small single-module features, not multi-file apps; Spec Kit is designed for bigger features, team review and humans answering clarify. Clarify was run with all questions in one message (Spec Kit asks one at a time).
- Stage prompts are condensed versions of Spec Kit's command files (their scripts, hooks and file layout don't apply to a single API conversation); templates are verbatim.
- The owner is a model with an answer sheet, not a person. n = 3 per cell; 9 runs per arm on the vague tier.
- Over the ~$5 lab guideline ($8.55): the hard and vague tiers were added after the clear tier hit 100% everywhere.
