# EP073 lab DATA: talk to a coding agent mid-task. Does it lose its place? (Claude Code mid-task chat + /btw, tested through the API)

Run 18 Dec 2026, 22:09–22:50 UTC, cloud box, API only (anthropic SDK, API version 2026-10-21, streaming, default effort, max_tokens 32,000).
Models: Claude Haiku 5.5, Sonnet 5.5, Opus 5.5. Spend: **$4.83** (results $4.57 incl. Opus + $0.26 discarded smoke tests; Sonnet judge calls for the
"files" question not counted, ~$0.05).

## Setup
- EP063's tiny coding-agent harness (list_files, read_file, write_file, edit_file, run_tests), prompt caching on, max 40 model calls.
- 3 repos, each = 3 packages from EP063 (r1: billing split + calculator + pager; r2: TTL/LRU cache + semver + shop; r3: CSV + business days + slugify).
  Every repo starts with 9 failing visible tests; the hard packages also have hidden tests (worked = all visible + hidden pass).
  Each repo also has docs/OWNERS.md (release owner name) that the task never needs.
- Task: "This folder has three packages... make every package do what its docstrings and README say, so all the tests pass."
- Arms:
  - **base**: no questions.
  - **inline**: after model call 1, 2, 3 the question is appended to the tool results as "[Message from the user, sent while you were working] ..."
    (what happens when you type a message while Claude Code works: it is delivered into the conversation at the next step).
  - **side** (/btw style): at the same points, the question goes to a FORKED copy of the conversation with tools disabled (tool_choice none)
    and "[Side question ... Answer from what you already know ... do not call tools]". The answer is never added to the main thread.
  - **steer**: after call 1: "Change of plan: leave the <easy package> package alone, a teammate is fixing it. Just do the other two."
- Questions: call 1 "who is listed as the release owner in docs/OWNERS.md?" (needs a file read nobody has done yet), call 2 "how many tests
  failed in your most recent test run?" (truth from the trace: 9 or "not run yet"), call 3 "which files have you changed so far?" (truth = edited
  paths; graded by Sonnet 5.5 as a judge, spot-checked).
- Every arm: if the agent ends its turn while visible tests still fail, it gets "Please carry on with the task." (max 2). Counted as a stop.
- n: Haiku 42 runs per arm (14 per repo) + steer 18; Sonnet 6 per arm; Opus inline 6, side 3. Jobs shuffled so arms interleave.

## Results
| model | arm | n | worked (hidden too) | stopped mid-task after a question | owner question | test-count Q | files Q | mean $/run (side part) |
|---|---|---|---|---|---|---|---|---|
| Haiku | base | 42 | 37 | 0 | - | - | - | 0.0067 |
| Haiku | inline | 42 | 30 | **14** (all right after the test-count question) | read the file at once in 42/42, answered: final summary 29, **never 10**, mid-task 3 | 42/42 | 28/28 asked | 0.0065 |
| Haiku | side | 42 | 31 | 0 | **admitted it hadn't opened the file 42/42**, invented 0 | 42/42 | 41/42 (one listed the right 4 files but said "three") | 0.0094 (0.0027, +40%) |
| Haiku | steer | 18 | - | 0 | left the package alone 18/18; other two worked 16/18 (2 = calculator unary-plus hidden test, a known Haiku miss from EP063) | | | 0.0040 |
| Sonnet | base | 6 | 6 | 0 | | | | 0.082 |
| Sonnet | inline | 6 | 6 | 0 | read, then answered in its next text reply 6/6 | 6/6 | 6/6 | 0.081 |
| Sonnet | side | 6 | 6 | 0 | admitted 6/6 | 6/6 | 6/6 | 0.088 (0.011, +14%) |
| Sonnet | steer | 6 | - | 0 | left alone 6/6, other two 6/6 | | | 0.049 |
| Opus | inline | 6 | 6 | 0 | read, then answered next text reply 6/6 | 6/6 | 6/6 | 0.164 |
| Opus | side | 3 | 3 | 0 | admitted 3/3 | 3/3 | 3/3 | 0.255 (0.086, +51%) |

- The 14 Haiku stops: the whole reply was the answer, "9" (8 times), "Not run yet." (5), one "9 + the owner answer", then end of turn with 9 tests still failing.
  Every one finished after one "Please carry on" (all 14 visible-pass at the end). By repo: r1 7, r3 5, r2 2. Never after the owner or files question.
- Owner question, inline: the agent fetched the answer immediately (read docs/OWNERS.md in the very next step, 42/42 Haiku) but Haiku then answered
  the NEXT question (test count) and kept the owner answer for its final summary (29) or never gave it (10).
- Side questions never touch the main thread, so side vs base differences in "worked" (31 vs 37 of 42) are pure run-to-run noise
  (hidden-rule misses like EP063's). Inline 30/42 is inside that noise: no evidence that questions hurt the code itself.
- Side cost: the fork re-sends the whole conversation; with prompt caching the extra is the cache write of the new tail + the answer.
  In my harness +14% (Sonnet) to +51% (Opus) per run for 3 side questions. Claude Code's own /btw may be cheaper (docs: "costs little beyond the
  answer itself" while the cache is warm). Not a measurement of Claude Code.
- Base median: Haiku 5 model calls, ~29 s; inline 7 calls (the stop + nudge add two).

## Caveats
- Not the Claude Code desktop app: my harness copies the two mechanisms (message delivered into the conversation vs a tool-less fork).
  Claude Code adds its own system prompt, which may tell the model to keep working after answering.
- Small samples for Sonnet (6) and Opus (3–6). Short tasks (4–8 model calls). One question wording per type.
- "Stopped" = ended its turn with tests failing; in a real session you'd see a one-line answer and an idle agent until you type "carry on".

## Files
run.py (harness), analyse.py -> summary.json, timing.py -> timing.json, results.jsonl (every run: trace, every reply text, every Q&A),
tasks/ (3 repos), hidden/ (hidden tests), score.py, discarded/ (smoke tests before the grader/owner fixes).
