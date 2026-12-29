# EP095: Big Five personas on the two-agent Divergent Association Task, re-run on Claude

Video: Tokenwright EP095. Paper tested: arXiv 2612.11008 (Makino & Sakai, 7 Dec 2026).

- `run.py <model> <n> [arms]` generates runs (Anthropic API, effort low) into results.jsonl (resumable; every reply text kept).
- `extract_glove.py` keeps the GloVe 840B 300d vectors (stanfordnlp/glove on Hugging Face) for the DAT dictionary words. It needs `words.txt` from https://github.com/jayolson/divergent-association-task.
- `score.py` applies the official DAT rules (first 7 unique valid words, mean cosine distance x 100). `analyze.py` writes summary.json.
- Results and caveats: DATA.md. Total Claude spend: $2.16 for 810 runs.
