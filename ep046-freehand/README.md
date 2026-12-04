# EP046: Microsoft Freehand vs Claude Code, same Claude model, 164 runs

Video: Tokenwright EP046. Paper: [Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442) (Microsoft Research, 1 Dec 2026), code: [microsoft/FreeHand](https://github.com/microsoft/FreeHand).

- `race.py`: runs Freehand 0.1.2 (`pip install freehand-ai`) and Claude Code 2.1.336 headless on the same task, fresh copy per run,
  grades with the original (or hidden) tests restored. `python race.py <model> <runs> [harnesses] [tasks] [workers]`
- `tasks/`: t1–t5 from EP005, t6_ledger, t7_logs (answer checked by sha256), t8_cache (spec), t9_sweep (10 modules), t10_semver (spec only).
- `taskgen/`: generators for t7/t9 and the hidden tests for t10.
- `results.jsonl`: every run (tokens, cost, turns, seconds, pass). `DATA.md`: the summary. `first_call.json`: the "Reply OK" overhead check.

Freehand has no sandbox and does not ask before running commands: run it in a throwaway folder or a container.
