# EP043 · Claude Security plugin triage vs Bandit's false alarms (Tokenwright, 1 Dec 2026)

Question: Anthropic's Claude Security plugin (0.13.1) triages another scanner's SARIF with 3 verifier agents per finding.
How many false alarms does it remove, how many real bugs does it hide, and what does it cost per warning?

- Ground truth: [OWASP Benchmark for Python v0.1](https://github.com/OWASP-Benchmark/BenchmarkPython) (expectedresults-0.1.csv). Scanner: Bandit 1.9.4 (`bandit -r testcode -f sarif`).
- `select_findings.py`: one category-matched Bandit finding per route → 295 findings (83 false alarms); stratified sample of 60 (30 real, 30 false) → `data/sample.jsonl`.
- `run_api.py`: one plain Claude call per finding (Haiku 5.5 / Sonnet 5.5, 3 runs) → `results.jsonl`.
- `make_ws.py` + `run_plugin.sh`: clean workspace (no answer key) + `claude -p "/claude-security:claude-security triage bandit.sarif …" --plugin-dir … --permission-mode bypassPermissions` → `plugin_runs/*/FINDINGS-TRIAGE.*` with every agent vote.
- `analyse.py` → `summary.json`. Results in DATA.md.

Headline: plain Sonnet call removed 86/90 false alarms, hid 0/90 real bugs ($0.0125/finding). The plugin panels hid every weak-random / weak-hash real bug they saw (Haiku 8/8, Sonnet 3/3, all 3-of-3 votes, "gain: NO"), at $0.163 (Sonnet) / $0.032 (Haiku) per finding.
Video: Tokenwright on YouTube.
