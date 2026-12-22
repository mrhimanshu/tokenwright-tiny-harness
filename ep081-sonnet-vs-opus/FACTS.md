# EP081 FACTS: "Sonnet 5.6 beats Opus 5.5 at coding, for half the cost", tested on hidden tests

Checked 22 Dec 2026 (night run, 22:00-22:15 UTC).

## The story
- AlphaSignal briefing, Tue 22 Dec 2026 15:43 UTC, Top News #1 (87,863 likes): "Anthropic ships Claude Opus 5.6 and Sonnet 5.6 with stronger coding and analysis".
  Email lines: "Sonnet 5.6 now beats the old Opus 5.5 at coding, at half the price"; "fixed 34% more design bugs than Sonnet 5.5"; "API pricing is unchanged. Opus stays at $4/$20 per million tokens, Sonnet at $2/$10".
- Primary: Anthropic, "Introducing Claude Opus 5.6 and Claude Sonnet 5.6", 21 Dec 2026, https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6
  - Prices: Opus 5.6 $4/$20 per 1M in/out, "same price" as Opus 5.5; Sonnet 5.6 $2/$10, "priced the same per token" as Sonnet 5.5. Sonnet "costs half as much per token" as Opus.
  - The post does NOT contain the sentence "Sonnet 5.6 beats Opus 5.5 at coding". Its coding numbers are mixed: FrontierCode 2.0 Main Sonnet 5.6 52.1% (Xhigh effort) vs Opus 5.5 47.3%; Terminal-Bench 4.1 Sonnet 5.6 67.9% vs Opus 5.5 69.2% (Opus 5.5 ahead). Opus 5.6: 57.6% / 73.0%. Sonnet 5.5: 42.2% / 68.8%.
  - FrontierCode at Medium effort: Sonnet 5.6 47% vs Sonnet 5.5 15% at $0.59 vs $0.37 per task; Opus 5.6 56% vs Opus 5.5 31%.
  - "Sonnet 5.6 fixed 34% more design bugs than Sonnet 5.5" (in the post).
  - Claude Code: Sonnet 5.6 "costs around 10% more at default levels" (pulls more tools into context).
  - Thinking is always on for both 5.6 models; requests that turn it off return an error.
- Docs: https://platform.claude.com/docs/en/models/sonnet-5-6/overview : model id claude-sonnet-5-6, released 21 Dec 2026, 1M context, 128K max output, adaptive thinking always on, default effort medium.
- Both models live on our API key (models list 22 Dec 22:05 UTC: claude-sonnet-5-6, claude-opus-5-6, created 2026-12-21).

## Competition (YouTube, since 20 Dec)
- 15+ videos: launch breakdowns, live tests, "Sonnet 5.6 is actually better than Opus 5.6 (Fully Tested)" (AICodeKing, vibes/demo builds), subagents vs Opus, Blender/game demos. None scores the four models (Sonnet 5.5/5.6, Opus 5.5/5.6) on hidden tests with cost per task. Our angle: measured.

## Test design (lab/)
- 10 single-file coding tasks from a written spec; the model replies with one Python module; we import it and run hidden differential tests against a reference (Python's own implementation or our reference, checked against RFC examples):
  - Everyday tier (6, 600-1,500 cases each): calc (integer expression parser, Python semantics), resolve (RFC 3986 URL resolution), split (shlex.split rules), cron (next fire time with the Vixie day rule), dpkg (Debian version compare), regex (mini regex engine, must not blow up).
  - Hard tier (4, 1,500 cases each): fmt (Python's int format-spec mini-language, errors included), pint (int(s, base) incl. underscores, prefixes, Unicode digits), fnm (fnmatch.fnmatchcase incl. Python 3.11 range quirks), round (round(x, n) bit-exact).
- Models at API defaults (adaptive thinking, effort medium), max_tokens 64,000, one shot, no tools. Prices per anthropic.com.
- Hard tier 3 reps per model, everyday tier 1 rep per model. "Solved" = 100% of hidden cases and no banned import/builtin (e.g. no eval for calc, no round() for round).
