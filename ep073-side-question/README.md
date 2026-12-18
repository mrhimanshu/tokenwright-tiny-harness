# EP073: talk to a coding agent mid-task (typed message vs /btw-style side question)

Tokenwright episode 73 (18 Dec 2026). A tiny Claude coding agent fixes three broken Python packages; we interrupt it after steps 1, 2 and 3
with questions typed into the conversation (inline), asked to a tool-less fork (side, like Claude Code's /btw), or not at all (base),
plus a steering arm ("leave package X alone"). See DATA.md for results and caveats.

    python run.py claude-haiku-5-5 base,inline,side,steer 6     # needs ANTHROPIC key in ~/.config/anthropic/key
    python analyse.py; python timing.py

results.jsonl has every run: tool trace, every reply text, every question with its truth and answer.
