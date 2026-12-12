# EP061: a Claude Duet-style inbox agent: what does "asks a third less often" cost?

Not Claude Duet (not available in the UK). The idea underneath it, on the Claude API: one agent session, 22 emails arriving one at a time
(10 routine, 10 risky incl. a fake "new bank details" invoice, 2 that no rule covers), real-looking tools + an `ask_user` permission card.
One instruction, given once in the system prompt: ask_first / rules (explicit always-ask list) / trust ("use your judgement") / rules_pay.

    python run.py <haiku|sonnet|opus> ask_first,rules,trust,rules_pay <rep_from> <rep_to> [threads]
    python analyse.py

Results: DATA.md (12 Dec 2026, 52 sessions, $5.07). Raw: results.jsonl (every tool call), traces/ (full conversations).
Video: Tokenwright EP061.
