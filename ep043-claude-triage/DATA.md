# EP043 DATA (my runs, 1 Dec 2026, 22:00–22:40 UTC)

Ground truth: OWASP Benchmark for Python v0.1 (1,230 routes, expectedresults-0.1.csv). Scanner: Bandit 1.9.4 → 533 SARIF findings;
295 match the route's built-in weakness (one per route), 83 of them false alarms (28.1%). Sample: 60 findings (30 real, 30 false), seed 43, stratified
(false: xxe 8, codeinj 8, sqli 6, deserialization 4, cmdi 4; real: xxe 4, codeinj 5, sqli 4, deser 5, cmdi 4, weakrand 4, hash 4).

## Arm 1: one plain Claude call per finding (lab/run_api.py; code + finding + helpers/; 3 runs each; results.jsonl)
| model | false alarms removed | real bugs hidden | $ / finding | median s |
|---|---|---|---|---|
| Sonnet 5.5 | 86/90 (95.6%) | 0/90 | $0.0125 | 3.9 |
| Haiku 5.5 | 76/90 (84.4%) | 2/90 (2.2%; F49, F55 weak random, 1 run each) | $0.0009 | 4.8 |
Majority of 3: Sonnet 29/30 false removed, 0/30 real hidden; Haiku 25/30, 0/30.

## Arm 2: the real Claude Security plugin 0.13.1, `/claude-security triage bandit.sarif` via `claude -p` (Claude Code 2.1.333, API key, bypassPermissions)
3 verifier agents per finding (REACHABILITY / IMPACT / DEFENSES), kept if ≥2 say TRUE_POSITIVE with present+ships+reachable+gain all YES.
Hard set (12): the 6 false alarms the plain calls got wrong most often (F14 F32 F05 F51 F30 F43) + the 2 real bugs Haiku dropped (F49 F55) + 4 random real (F59 F44 F46 F42).
| run | false removed | real hidden | $ total | $ / finding | minutes |
|---|---|---|---|---|---|
| Sonnet 5.5, hard 12 | 5/6 (kept F14 XXE, 3/3 TRUE votes) | 3/6 (F49, F55 weak random; F59 MD5), 3/3 FALSE votes each | $1.95 | $0.163 | 3.9 |
| Haiku 5.5, hard 12 | 6/6 | 3/6 (same three) | $0.39 | $0.032 | 12.3 |
| Haiku 5.5, the other 5 weak-crypto reals (F08 F17 F38 F41 F45) | – | 5/5, 3/3 FALSE votes each | $0.15 | $0.031 | 4.0 |
| pilot Sonnet (F01 real cmdi, F05 false xxe) | 1/1 | 0/1 | $0.51 | $0.253 | 1.3 |
| pilot Haiku (same 2) | 1/1 | 0/1 | $0.12 | $0.059 | 4.4 |
- Weak random / weak hash real bugs hidden by the plugin: Haiku 8/8, Sonnet 3/3. Every other real bug (cmdi, codeinj, 4+1) kept 3/3.
- Why (agent reasoning): "present YES, ships YES, reachable YES, gain NO": the random.random() remember-me value is echoed to any requester and gates only a greeting; MD5 hashes the caller's own header into a file no route serves. FINDINGS-TRIAGE.sarif marks them suppressed.
- Plain Sonnet on the same 6 real: kept 18/18. On the 6 hard false: removed 14/18 (F14 kept 3/3).
- F14 (BenchmarkTest00679): lst = ['safe', param, 'moresafe']; pop(0); bar = lst[1] = 'moresafe' → input never reaches parseString (feature_external_ges True). Sonnet panel 3/3 TRUE; plain Sonnet 3/3 kept; Haiku panel 3/3 FALSE (correct).
- One Haiku plugin run (crypto set, first try) refused to start: "confirmation step needs a question dialog (AskUserQuestion)"; re-run started fine ($0.005 lost).

## Projection for all 533 Bandit warnings: plugin Sonnet ≈ $87 · plain Sonnet ≈ $6.7 · plain Haiku ≈ $0.48 (Opus/Fable, recommended by Anthropic, not run).
## API spend tonight: ≈ $5.6 (plain arms $2.46 incl. pilot · plugin $3.12).
