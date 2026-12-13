# EP062: can Claude write working code for its own API?

Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5 each write small Python scripts (official `anthropic` SDK) for 8 everyday tasks.
Every script is then RUN against the live Claude API (anthropic 2.17.0). Worked = exit 0 and the right answer printed.
Two conditions: blind (task only) and changelog (4 Claude Platform release-note entries pasted above the task, `changelog_excerpt.md`).

    python run.py <haiku|sonnet|opus> <blind|changelog> <reps> [threads] [task,task]
    python analyse.py          # tables -> analyse.out, summary.json
    python rawcheck.py         # raw HTTP check of temperature / top_p on the 5.5 models, two API versions

Results: DATA.md (13 Dec 2026, 240 scripts, $2.68). Blind 34/120 worked (28%), with the changelog 102/120 (85%).
Raw: results.jsonl (each script's code, the full model reply, stdout and stderr). The scripts need ANTHROPIC_API_KEY in the environment.
Video: Tokenwright EP062.
