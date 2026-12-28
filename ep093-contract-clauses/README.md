# EP093: TinkerBench contract-clauses: a tiny CPU model vs Claude Haiku, Sonnet and Opus

Tokenwright episode 93 (28 Dec 2026). Claim (AlphaSignal deep dive 27 Dec 2026, from Thinking Machines' TinkerBench, 18 Dec 2026): agent-fine-tuned small models improve 30% at 1% of frontier inference cost.

We ran TinkerBench's public **contract-clauses** task (https://github.com/thinking-machines-lab/tinkerbench, commit ecfd46f) on its hidden test (1,223 items) with the task's own scorer (`clauses/score.py`, micro F1).

Setup: clone tinkerbench, copy `tasks/contract-clauses` to `tb/contract-clauses`, download CUAD v1 from Zenodo (record 4595826) and run `environment/cuad/build_data.py` (output sha256 matches the task's `data.sha256`); put `items.jsonl`, `train_contracts.jsonl`, `dev.jsonl`, `types.json` in `data/`.

- `tiny.py`: sentence pieces + TF-IDF (1-2 grams) + logistic regression per clause type (scikit-learn), threshold tuned on dev; `--frac/--seed` for the learning curve (`curve.sh`), `--grid` screens every section x type of the dev contracts.
- `claude_batch.py`: Claude via the Message Batches API with the task's exact request text.
- `ft.py`: legal-BERT-small (35M) cross-encoder fine-tuned on CPU (short run).
- `cascade.py`: tiny model as a filter in front of Opus/Sonnet (offline, saved replies). `analyze.py`, `make_summary.py` -> `summary.json`, `DATA.md`.
- `runs/`: every reply and score. Contract text: CUAD v1 (The Atticus Project, CC BY 4.0).
