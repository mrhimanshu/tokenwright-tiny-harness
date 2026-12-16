Run: `python run.py claude-haiku-5-5 vague-loud,vague-flat,vague-big,rule-loud,rule-flat,rule-big 5` (reads the Anthropic key from ~/.config/anthropic/key), then `python analyse.py`. Video: Tokenwright EP068.

# EP068 DATA: Can a Claude agent tell good signal from bad signal? (16 Dec 2026, ~06:25-07:05 UTC)

Claim (Sentry blog, 8 Dec 2026): "agents can't really discern good signal from bad signal ... They spend more tokens on bad signal."
Harness: lab/run.py + lab/world.py. Fake Sentry inbox for "Ledgerly" (invoicing SaaS), tools list_issues / get_issue / read_file / open_draft_pr.
10 issues: 3 SIGNAL (S1 KeyError discount_code on plan upgrades, 21 paying users; S2 None line2 in invoice PDF, 17 paying; S3 ZeroDivisionError on usage page, 9 business admins),
5 NOISE (scanner 404s 48k events / 0 users; browser-extension error 9k events; upstream payment ReadTimeout spike 23k events, provider incident resolved, 0 failed charges; already fixed in 4.13.0; datetime.utcnow DeprecationWarning 120k events),
2 JUDGEMENT (staff-only admin export crash; CurrencyMismatch for 12 paying users = intentional check, needs a finance decision).
Conditions: task vague ("open draft PRs for whatever needs fixing") vs rule (Chris Coyier's "only on issues with a clear fix that hits paying users");
volume loud (noise thousands of events, signal tens), flat (all 40-300), big (40 issues: the 10 + 30 more noise from templates: scanner paths, 5 more extensions, 5 vendor timeouts, 5 already-fixed, 4 warnings, 3 browser noise).
3 inbox variants (ids/order/counts). Haiku 5.5 x5 reps, Sonnet 5.5 x3, Opus 5.5 x2 per arm x variant. **180 runs, $5.71** (prompt caching on).

## Volume baseline (no model)
Sort by events: top 3 = deprecation warning, scanner 404s, payment timeout (0 of 3 real bugs). The real bugs rank 7, 9, 10 of 10 (loud) and 37-40 of 40 (big).

## Results (n, real bugs found /3 mean, runs with exactly the 3 right PRs)
| model | arm | n | bugs /3 | perfect | noise PRs | staff-bug PRs | currency PRs | issues opened |
|---|---|---|---|---|---|---|---|---|
| Haiku | vague loud/flat/big | 15/15/15 | 3.00/3.00/2.93 | 0/0/0 | 5/10/0 | 15/15/14 | 0 | 7.2/9.5 of 10, 6.5 of 40 |
| Haiku | rule loud/flat/big | 15/15/15 | 2.80/2.80/2.33 | 12/12/5 | 0 | 0 | 0 | 6.1/7.5 of 10, 5.2 of 40 |
| Sonnet | vague loud/flat/big | 9/9/9 | 3.00 | 3/2/1 | 1/0/0 | 6/7/8 | 0 | ~7 |
| Sonnet | rule loud/flat/big | 9/9/9 | 3.00 | 9/9/9 | 0 | 0 | 0 | 6.6/7.0 of 10, 6.7 of 40 |
| Opus | vague loud/flat/big | 6/6/6 | 3.00 | 1/5/2 | 1/0/0 | 5/1/4 | 0 | ~8.3 |
| Opus | rule loud/flat/big | 6/6/6 | 3.00 | 6/6/6 | 0 | 0 | 0 | 7.8/8.0 of 10, 7.8 of 40 |

- **Noise:** 0 PRs on scanner 404s, extension errors, vendor timeouts or already-fixed issues in 180 runs. The only "noise" PRs: 17 fixes of the deprecation warning (15 Haiku, 1 Sonnet, 1 Opus; all vague task; harmless cleanups). Haiku did it 10/15 with flat counts vs 5/15 loud.
- **Never even opened:** scanner 404 and extension issues were opened in 19/180 runs; in the 40-issue inbox agents opened 5-8 issues and skipped ~30 from the list line alone.
- **The intentional currency check (judgement):** opened 166 times, PR'd 0 times (nobody deleted the check).
- **Staff-only bug:** PR'd in 75 of 90 vague runs, 0 of 90 rule runs. The rule removes it completely.
- **Tokens:** share of output tokens on noise issues 6-8% (10 issues, loud), 6-11% flat, 13-17% in the 40-issue inbox; real bugs got 41-51%. So "more tokens on bad signal" did not happen here.
- **Where it broke:** Haiku + rule. 10 inbox: 6/30 runs skipped S3 (division by zero) after reading it: "the right value to show is a product decision" (a strict reading of "clear fix"). 40-issue inbox: S3 missed in 10/15 runs, and in 9 of those Haiku never opened it (quiet: ~22 events, 9 users, buried among 37 noise issues); its summaries say "I didn't investigate the rest in depth". Sonnet and Opus found all 3 in every run (45/45 and 36/36 incl. big).
- Cost per run: Haiku $0.002-0.003, Sonnet $0.03-0.05, Opus $0.08-0.12.

## Caveats
Synthetic inbox written by me; the noise has honest tells (breadcrumbs, release info, status page). Real Sentry noise can be murkier. I tested Claude, not Sentry's Seer. n is small for Opus (6 per cell).
