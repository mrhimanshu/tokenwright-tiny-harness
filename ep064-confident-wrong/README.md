# EP064: how often is Claude confidently wrong?

Tokenwright episode 64 (14 Dec 2026). AlphaSignal's Qwen4 deep dive quoted a community test: "1.3% confident wrong answers".
We asked the same of Claude 5.5 (Haiku, Sonnet, Opus) on 300 SimpleQA questions, every answer ending with "Confidence: N%",
with a plain prompt and a "say I don't know" prompt. 2,800 answers.

- `run.py` asks the questions (needs the SimpleQA CSV in `data/`: huggingface.co/datasets/basicv8vc/SimpleQA, simple_qa_test_set.csv)
- `grade.py` grades with the SimpleQA rules (Claude Haiku 5.5; `grades_sonnet.json` = 100-answer check with Sonnet 5.5, 97/100 agree)
- `analyse.py`, `audit.py` (hand audit: 4 disputed questions removed) make the tables in `DATA.md`
- `results.jsonl` = every reply (text, parsed answer, confidence, tokens, cost)

Headline: confidently wrong (graded wrong, said >= 80%) 1.2-2.9% of answers; "say I don't know" cut wrong answers up to 5x but not the confident ones.
