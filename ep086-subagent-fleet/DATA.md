# EP086 lab: Opus lead + Haiku subagents ("fleet") vs each model alone (25 Dec 2026, 06:05-06:30 UTC)

## Setup
- Repo: `harbor`, a fictional Python logistics monorepo written for this test (gen.py, seed 86): 562 files, 40 services, 72 routes,
  layered JSON settings, legacy/ copies, tests. Nobody has seen it.
- 13 questions with known answers (questions.json), each with traps (legacy copy, overridden default, unrouted caller, commented code):
  - easy tier (10): one fact found across several files (prod timeout after an override cap and a scale factor = 12 s; which route really
    purges bins; admin-reachable routes = 38 via role groups; failing tests -> vat_cents; express fee to NO = 1781 cents; flag blocked by a
    killswitch = no; SMS gateway calls = 5 x 2 = 10; env var name built from a prefix = HARBOR_RPT_DB_POOL; tables written = 4; crash file = fiscal.py KeyError).
  - hard tier (3 audits over the whole repo, against docs/CONVENTIONS.md): 7 files breaking the HTTP-timeout rule among 26 good callers
    (aliased requests, urlopen, missing timeout, timeout=None, cfg.get with no default, wrapper); 6 settings keys read with [ ] but missing
    from defaults (f-string key, constant key, prod-only key, 2nd key on a line); 6 routes that write audit_events through helper chains.
- Arms (agent.py; Claude API tool loop, bash in a fresh copy of the repo, 25 lead turns / 15 subagent turns, prompt caching on every turn):
  - solo_h55 / solo_s55 / solo_o55: Haiku 5.5 / Sonnet 5.5 / Opus 5.5 alone with bash.
  - fleet: Opus 5.5 lead with NO bash; `delegate(task)` starts a Haiku 5.5 subagent with bash; it only sees the task text; several
    delegate calls in one turn run concurrently. (Kimi's "Pro plans, Flash explores" split.)
  - fleet_p: same, but told to split the work across >= 3 parallel subagents in its first turn (hard tier only).
  - fleet_v: Opus 5.5 lead WITH bash AND delegate (free to verify or delegate).
- n = 3 per question per arm (39 runs per arm; fleet_p 9). Jobs shuffled, 6 at a time. Prices per M tokens: Haiku 0.10/0.50, Sonnet 2/10, Opus 4/20.
- Spend: $9.00 total incl. pilots ($8.02 main sweep + forced-parallel arm $0.98). Over the ~$5 guideline (5 arms x 39 runs).

## Results (summary.json)
| arm | correct (all 39) | easy (30) | hard audits (9) | cost / question | median seconds (all / hard) |
|---|---|---|---|---|---|
| Haiku 5.5 alone | 34/39 (36 if 2 answers with stray "</answer>" tags count) | 29 (30) | 5 (6) | $0.0016 | 6.2 / 13.3 |
| Sonnet 5.5 alone | **39/39** | 30 | 9 | $0.026 | 9.7 / 13.1 |
| Opus 5.5 alone | **39/39** | 30 | 9 | $0.059 | 10.4 / 21.0 |
| Opus lead + Haiku subagents (fleet) | 36/39 | 28 | 8 | $0.043 | 26.6 / 76.9 |
| fleet, forced 3+ parallel subagents | - | - | 9/9 | $0.109 (hard) | - / 82.7 |
| Opus with bash + delegate (fleet_v) | 39/39 | 30 | 9 | $0.058 | 14.0 / 27.0 |

- Fleet vs Opus alone: 28% cheaper per question, 2.6x slower overall (3.7x on audits), 3 more misses.
- Fleet cost split: Opus lead $1.43 of $1.67 (86%); Haiku subagents $0.24. The lead's own tokens are the bill: briefs ~975 output tokens per question
  vs ~1,200 for Opus doing the whole job alone (its exploration input is mostly cheap cache reads: 22.8k input tokens mostly at 0.1x).
- Subagents: ~10 Haiku turns per question in total; Opus used parallel subagents in only 1 of 39 fleet runs when not told to (max 2 at once).
- Forced parallel (3-8 subagents): 9/9 correct on audits, but $0.109 per audit (= Opus alone, $0.106) and median 82.7 s (Opus alone 21.0 s).
- Given bash AND delegate (fleet_v), Opus delegated 0 times in 39 runs.
- Haiku alone failures: a2 keys missed the f-string key and the constant key (2/3 runs), a1 answered paths without "harbor/" once,
  2 runs appended "</answer></invoke>" to the submitted answer (a format slip; the content was right).

## How the fleet failed (runs/)
- q9 tables, 2 of 3 runs answered only "audit_events" (right: inv_stock, inv_moves, inv_reservations, audit_events). Opus's brief told the
  subagent to "exclude dead code: functions never called... modules not imported anywhere". The repo has no entrypoint, so the subagent
  marked class Repo "DEAD" (never instantiated) and dropped its 3 tables. The question only meant "not commented out"; every other arm got 12/12.
  The lead rewrote the question for the worker and the stricter version became the answer.
- a2 keys run 1: the first subagent returned an empty report (ran out of turns); the lead then wrote the grep patterns itself and asked a
  second subagent to "run and report, max ~8 commands"; the pattern covered cfg[...] and settings.load()[...] but not `s[KEY]`, so
  docks.max_slots (read as s[KEY] with KEY = "docks.max_slots") was missed. A third subagent then judged all 5 found files "DEAD".
- 3 of ~50 subagent calls returned no report at all.

## Caveats
- Fictional repo, my traps, n = 3. Real Claude Code Explore subagents have their own prompts; this is a plain API harness.
- Kimi K3.2 Flash itself has no public API yet: this tests the pattern on Claude, not Kimi's numbers.
- Wall time is API latency on a shared box, all arms interleaved; compare medians, not single runs.
