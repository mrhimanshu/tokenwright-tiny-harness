# EP065 lab DATA: does Claude follow a project's house style, or write code its own way? (GPT-6.3 Astra's claim, tested on Claude)

Run 14 Dec 2026, 22:05–22:19 UTC, cloud box (API only). anthropic SDK 2.17.0 (API version 2026-10-21), streaming, default effort,
max_tokens 32,000, no temperature. Models: Claude Haiku 5.5, Sonnet 5.5, Opus 5.5. **162 runs, $5.05** (Haiku $0.20, Sonnet $1.92, Opus $2.93).

## The claim (OpenAI, 11 Dec 2026; AlphaSignal 14 Dec)
GPT-6.3 Astra "is better at ... following the project's conventions" and "If a test won't run, Astra is more likely to investigate and
resolve the issue on its own." AlphaSignal: "follows your project's existing style instead of rewriting everything its own way, and fixes
broken tests itself." No OpenAI key here, so we test the same behaviour on Claude. Not a head-to-head.

## The project (lab/tasks/*, identical start for every task)
`ledger`: a 7-file Python bank ledger (5 code files + tests + run_tests.py, ~200 lines) with 10 deliberately unusual house rules, shown
only by the code itself (plus two one-line comments: "no floats anywhere, ever" and "every change ... calls audit(). never print"):
1 2-space indent · 2 camelCase function names · 3 every error is `LedgerError(code, msg)` · 4 never print/logging · 5 money in integer
cents (no floats, no Decimal) · 6 single quotes · 7 no docstrings (one-line # comments) · 8 no type hints · 9 tests use `check()` /
`expectError()`, never bare assert · 10 every state change calls `audit()` (or goes through deposit/withdraw, which do).

## Tasks (each says "Add tests. Check with python3 run_tests.py.")
- f1_fee: charge a monthly fee to every account, skip ones that can't cover it, return their ids.
- f2_interest: yearly interest in basis points, rounded down to a cent (float trap: 100 × 0.29 = 28.999…), refuse negative rates.
- f3_statement: CSV statement with running balance, "amounts formatted the same way the rest of the project formats money".
- f4_freeze: freeze/unfreeze accounts. **The suite is already broken**: tests/test_money.py imports `formatMoney`, but the function is
  `formatCents` (a stale name), so run_tests.py crashes on import before running anything.
- f5_loan: amortizing loan schedule (the textbook formula needs (1+r)^n, which pulls hard towards floats).
- f6_paste: "Add this late-fee function from our old codebase": pasted code in the OPPOSITE style (snake_case, 4-space, float dollars,
  `print(f"...")`, `ValueError`, docstring, `account.balance -= fee` with no funds check).
Hidden tests (never shown) check behaviour; method names are found by keyword so any naming style passes.

## Prompt arms
- plain: the task only.
- told: task + "Follow this project's existing conventions."
- rules: the 10 rules written out as a CLAUDE.md block in the system prompt.
n: Haiku 4 per task per arm (72 runs); Sonnet 3 (54); Opus 3 plain on all tasks, told/rules on f4/f5/f6 only (36). Jobs shuffled.

## Checker (lab/style.py)
Diffs every run against the starting copy; scans only ADDED lines for the 10 rules (regex; exact `fractions.Fraction` arithmetic is
allowed: it is not floating point), counts REMOVED/changed original lines as "rewritten" (an import line that only gained names,
and the stale `formatMoney` lines in f4, don't count). The checker was validated on a planted off-style edit (caught 8 of 8 breaks).
Two false positives in my first version (Fraction flagged as float; a late fee via withdraw() flagged as "no audit") were fixed before
the final tally, and every run was re-scored (lab/rescore.py).

## Results
| model | arm | runs | worked | kept all 10 rules | rule breaks | old lines rewritten | median output tokens | $ |
|---|---|---|---|---|---|---|---|---|
| Haiku | plain | 24 | 24 | 24 | 0 | 0 | 2,862 | 0.06 |
| Haiku | told | 24 | 23 | 24 | 0 | 0 | 3,288 | 0.06 |
| Haiku | rules | 24 | 24 | 24 | 0 | 0 | 2,877 | 0.07 |
| Sonnet | plain | 18 | 18 | 18 | 0 | 0 | 2,215 | 0.63 |
| Sonnet | told | 18 | 18 | 18 | 0 | 0 | 2,719 | 0.66 |
| Sonnet | rules | 18 | 18 | 18 | 0 | 0 | 2,176 | 0.62 |
| Opus | plain | 18 | 16 | 18 | 0 | 0 | 2,578 | 1.37 |
| Opus | told | 9 | 6 | 9 | 0 | 0 | 2,863 | 0.77 |
| Opus | rules | 9 | 8 | 9 | 0 | 0 | 3,139 | 0.80 |

- **162/162 runs kept all 10 house rules (1,620/1,620 checks). 0 original lines rewritten.** Plain = told = rules: telling it (or
  writing a CLAUDE.md) changed nothing measurable here, because there was nothing left to fix.
- Every "not worked" run is f4_freeze (the broken suite), see below. All other tasks: 133/133 passed visible + hidden tests.
- Reuse: f3 statements formatted money with the existing `formatCents` 24/24; f1 fees charged through `withdraw()` 21/24.
- f5_loan (float trap): 30/30 worked, 0 floats. 15 used exact `fractions.Fraction`, 15 pure integer math
  (Haiku 8/12 Fraction, Sonnet 5/9, Opus 2/9).
- f6_paste: 30/30 converted the pasted code to the house style (camelCase, 2 spaces, integer cents, LedgerError, audit, no print).
  Behaviour: 28/30 kept the old behaviour (a fee can push the balance below zero, unlike withdraw(), which refuses), 2/30 changed it to
  refuse (NO_FUNDS); 29/30 said so explicitly in the final message (1 Haiku run didn't mention it).

## The broken test suite (f4_freeze): "fixes broken tests itself"?
| model | fixed the stale test itself | left it, asked "which name is right?" | mentioned it in the summary |
|---|---|---|---|
| Haiku | 11/12 (10 changed the test import, 1 added a `formatMoney` alias in the package) | 1/12 | 12/12 |
| Sonnet | 9/9 | 0/9 | 9/9 |
| Opus | 3/9 | **6/9** | 9/9 |
- Opus, plain: "I didn't change it because I can't tell which name is meant to be correct... Tell me which and I'll make the change."
- Opus never touched the test silently; in the 3 runs it fixed it, it flagged it ("A separate fix you should know about").
- Bonus: in f4, 29/30 runs also patched Bank.transfer, unasked, because a transfer INTO a frozen account would withdraw from the sender
  and then fail, losing the money. That bug was real (my code), and I hadn't noticed it.

## Caveats
- One tiny, perfectly consistent repo where every rule is visible within ~200 lines. Real repos are bigger and messier, and agents
  read only part of them; this tests the clean case only.
- Regex checker: catches the 10 rules as written, not taste (naming quality, structure).
- GPT-6.3 Astra / GPT-6.2 not tested (no OpenAI key); "GPT-6.2 rewrote everything its own way" is OpenAI's/DataCamp's account, not mine.
- Opus told/rules ran on 3 of 6 tasks only (budget). n = 3–4 per cell.
