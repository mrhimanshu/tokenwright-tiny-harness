# EP040: does Claude need the "standing rules" memory fix?

Tokenwright episode 40 (29 Nov 2026). Paper: "RAG in a Trenchcoat" (arXiv 2611.22179, UChicago + UC Berkeley).
Their fix (one extra LLM call that pins the user's standing rules at the top of the prompt) took GPT-4.1 mini from 52.6% to 94.7% on their rule test.
I ran their own 40 RA+/RA- scenarios with their prompts word for word and Claude as the reader. Results: DATA.md.

Data and prompts come from https://github.com/Jingyu6/rag-in-a-trenchcoat (Apache-2.0, commit e9652c4). To re-run, copy
`adversarial/data/ra_positive.jsonl`, `adversarial/data/ra_negative.jsonl`, `generations/table4_presentation.csv` and `generations/table2_probes.csv`
into `data/`; `bridge_extract_system_prompt.txt` is their observer prompt from `bridge/extraction.py`.

```
python run.py extract            # BM25 top-3, standing rules + generic summaries (Haiku 5.5)
python run.py notes              # Bridge-style observation notes per session (their prompt)
python run.py answer --model haiku --reps 3 --max_tokens 8000
python run.py answer --model sonnet --arms bridge,bridge_rules --reps 1 --max_tokens 8000
python run.py judge --judge haiku
python run.py judge --judge sonnet --sample 150
python run.py calib --judge haiku   # our grader vs the paper's Gemini verdicts on their own answers
python analyse.py haiku
```
Files: results.jsonl (1,160 answers), judged_*.jsonl (verdicts), calib_haiku.jsonl, contexts.jsonl (retrieval + extracted rules), notes.jsonl.
API key is read from ~/.config/anthropic/key. Total spend ≈ $5.
