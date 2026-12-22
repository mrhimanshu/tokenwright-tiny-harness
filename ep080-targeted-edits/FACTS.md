# EP080 FACTS: "Targeted edits instead of rewriting surrounding code" (Gemini Helium claim), tested on Claude

Checked 22 Dec 2026 (morning run).

## The story
- AlphaSignal briefing, Mon 21 Dec 2026 15:49 UTC, Top News #2 (15,188 likes): "Google DeepMind drops Gemini Helium, a fast model built for coding and complex tasks".
  Email lines: "40% fewer output tokens than Hydrogen at the same intelligence level"; "Makes targeted code edits instead of rewriting everything around it, cutting cancelled or reverted edits by 40%"; "Cuts unrequested actions by more than half"; "$1.50/$7.50 per 1M tokens"; "52% on AutomationBench vs. Hydrogen's 44%".
- Primary: Google blog, Koray Kavukcuoglu, 18 Dec 2026, "Gemini Helium: fast AI for high-volume workloads"
  https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/
  - At default thinking it matches Hydrogen's top intelligence score "while using over 40% fewer output tokens".
  - "faster, more targeted code edits, with 40% fewer developer cancellations or reverts in our live internal coding tests. In existing codebases, Helium helps make targeted changes instead of rewriting surrounding code." Also "reduces repeat file reads by 54%"; cuts live coding costs "by up to 30%" (20-30% at medium thinking).
  - AutomationBench v1.5 (Zapier, Pass^5): Helium 52.0%, Hydrogen 44.0%.
  - Price $1.50 in / $7.50 out per 1M tokens, 1M context (same as Hydrogen).
- These are Google's numbers from internal tests; no independent replication found (22 Dec).

## Why we test it on Claude
- The Gemini key on this box has zero quota (429 "limit 0", EP079 lesson), so Helium itself can't be run.
- The builder question behind the claim: how much does "rewriting the whole file" cost vs a targeted edit, and does a rewrite touch code it shouldn't? That we can measure on Claude Haiku / Sonnet / Opus 5.5 (list prices $1/$5, $3/$15, $5/$25 per 1M in/out).
- YouTube 15-22 Dec: 15+ Helium videos (news, first looks, vs Hydrogen demos); none measures edit format / collateral changes. Our angle is new.

## Test design (lab/)
- 6 real files: CPython 3.11 standard-library modules shlex (350 lines), textwrap (491), heapq (603), fractions (756), calendar (768), statistics (1,390).
- One planted one-line bug per file + a user-style bug report. The perfect fix restores the original file exactly, so every changed line outside the bug line is collateral.
- 4 ways to ask: full (return the whole file), diff (SEARCH/REPLACE blocks), tool (str_replace tool calls, like Claude Code), free (no format instruction).
- Checks: bug check from the report; differential fuzz (1,000-2,600 cases per module) vs the original, counting only cases the bug itself doesn't affect; line diff vs original; output tokens, $, seconds.
