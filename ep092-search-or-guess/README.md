# EP092: small local AI and facts: from memory vs real search vs the right page

Tokenwright episode 92 (28 Dec 2026). Claim tested (AlphaSignal deep dive, 27 Dec 2026): small models "rely on search and external knowledge to avoid hallucinations".

- `prep.py` builds the search and right-page contexts (Wikipedia REST API, BM25 passage picker); `qgen.py` + `prep_q.py` let Gemma write its own search query.
- `run.py` asks local models (llama.cpp server) or Claude; `grade.py` grades with SimpleQA's rules (Claude Haiku 5.5); `summarize.py` makes `summary.json`.
- `results.jsonl` = every answer (raw text, confidence, timing); `grades_haiku.json` = every grade. Results and caveats: `DATA.md`.
- Questions: SimpleQA (OpenAI, MIT). Passages in `data/contexts*.jsonl` are from English Wikipedia (CC BY-SA 4.0), fetched 28 Dec 2026.
- Claude "from memory" numbers come from EP064 (`../ep064-confident-wrong` if present).
