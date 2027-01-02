# EP102 lab: does Claude ask or guess on a vague ticket? (2 Jan 2027, 06:10-06:23 UTC sweep)

## Setup
- `repo/`: "shopkit", a 330-line Python order backend (Money in integer cents, custom errors, event log, config with tax rates, promo codes and the shop timezone, receipt, reports) + CONTRIBUTING.md + 5 visible tests.
- 6 tickets (`tasks.py`), written the way a teammate would (median terse ticket ~100 chars, ~20% of the full spec):
  - build: `refund` (add refunds), `discount` (promo codes at checkout), `lowstock` (stock.low alert), `idem` (duplicate orders on payment retries)
  - fix: `cents` (total a cent off the receipt), `timezone` (late orders on the wrong day)
- Hidden tests (`hidden/`), 3 kinds: `spec` = what the ticket says; `house` = what the codebase/CONTRIBUTING tells you; `ask` = team decisions nobody wrote down (only the teammate / full spec knows). Every hidden test validated: fails on the base repo where expected, passes on a reference solution (`ref/`, `validate.sh`).
- 5 arms: `terse` ticket · `guide` = ticket + diagnosis/design guidance, no answers (Senior SWE-bench Sec. 5 style) · `ask` = ticket + an `ask_teammate` tool ("If anything is unclear, you can ask") · `askplus` = same tool + "Before you write code, list the product decisions the ticket and the code don't settle, and ask the teammate about them. Don't guess requirements." · `full` = every requirement written out.
- Teammate = Claude Haiku 5.5 (effort low) with a fact sheet; told to answer only the question asked, 1-3 sentences, else "No strong opinion, your call."
- Agent tools: list_files, read_file, write_file, edit_file, run_tests (visible tests), finish. Up to 40 turns. effort medium. Haiku 5.5 + Sonnet 5.6 x 5 reps, Opus 5.6 x 3 reps = 390 runs. Cost $19.57 at list prices (incl. teammate).

## Results (solved = every hidden test passes)
| arm | build tickets solved (52 runs) | fix tickets solved (26) | "ask" tests passed (build) |
|---|---|---|---|
| terse | **3 (6%)** | 26 | 54.4% |
| guide | 2 (4%) | 26 | 72.5% |
| ask (tool available) | 11 (21%) | 26 | 66.5% |
| askplus ("list decisions, ask, don't guess") | **49 (94%)** | 26 | 98.4% |
| full spec | 52 (100%) | 26 | 100% |

- `spec` tests ~100% and `house` tests 100% in every arm and model: Claude always did what the ticket said and followed the codebase's conventions (Money, errors, events, config at call time, receipt maths). Both fix tickets were solved in all 130 runs (26 per setup) from the code alone (receipt comment "Finance signed off", SHOP_TZ setting). Every miss was a decision nobody wrote down.
- Per model, solved (all tickets, of 30 / 30 / 18): Haiku terse 13, guide 12, ask 13, askplus 27, full 30 · Sonnet 10, 10, 18, 30, 30 · Opus 6, 6, 6, 18, 18.
- With the tool but no nudge (`ask`), Claude asked in 31 of 52 build runs (Haiku 10/20, Sonnet 11/20, Opus 10/12) and almost always exactly ONE question (30 of 31 asking runs). Solved when it asked: Haiku 3/10, Sonnet 7/11, **Opus 0/10** (it asked about one decision and guessed the rest, e.g. asked "once or every time?" but not "what does reorder level 0 mean?"). Never asked on the fix tickets.
- `askplus`: asked in 78/78 runs (1.6 questions per build run, usually one numbered list of decisions with its own default in brackets). Only misses: Haiku x3 on discount (case-insensitive x2, WELCOME15 x1).
- The cleanest decisions (build, pass rate terse / guide / ask / askplus): reorder_level 0 means "not tracked, never alert" 0/13, 0/13, 0/13, 13/13 · WELCOME15 only on a customer's first order 0/13, 0/13, 4/13, 12/13 · idempotency keys scoped per customer 1/13, 0/13, 2/13, 13/13 · partial refund tax = goods x region rate 3/13, 2/13, 9/13, 13/13 · alert once per crossing 0/13, 13/13, 4/13, 13/13.
- Sonnet's own bracketed defaults were often the wrong guess: "[alert when sold out]" for reorder level 0 (teammate: never alert), "[none]" for usage limits like WELCOME15 once per customer (teammate: first order only).
- Guidance (the paper's fix) raised ask-test passes 54% -> 73% but solved tickets didn't move (6% -> 4%): it pointed at the right topics (once per crossing, restock) but can't tell the model a choice only the team made.
- Cost/time per run (terse -> askplus): Haiku 0.32 -> 0.48 cents, Sonnet 4.6 -> 6.5 cents, Opus 10.7 -> 13.5 cents; median 20 s -> 28 s (Sonnet).
- No `terse` hand-back note used the word "assume"; some (Opus) listed the choices afterwards ("It fires on every checkout that leaves the product low... we can switch to emitting only on crossing").

## Caveats
- My mini repo and my tickets, not Senior SWE-bench's 100 real tasks; 13 runs per cell (3-5 reps).
- The `ask` tests encode choices I made; a different team could choose differently. That's the point: the code can't know.
- The teammate is an AI reading a fact sheet, and it's patient: real teammates answer slower and less completely.
- Raw: results.jsonl (one line per run incl. questions/answers, hidden test results, tokens, cost); runs/ (final repo + transcript per run); summary.json (analyze.py); pilot*.jsonl (pilot runs, before the WELCOME15 test and the refund-return fix).
