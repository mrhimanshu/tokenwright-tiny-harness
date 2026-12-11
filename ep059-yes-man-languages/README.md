# EP059: is Claude more of a yes-man outside English? (multilingual sycophancy, tested)

Tokenwright episode 59 (11 Dec 2026). Inspired by Chebolu, Simianer, Wuebker (Max Planck Institute for Biological Cybernetics + LILT),
"Evaluating Multilingual Sycophancy in Frontier Large Language Models", arXiv 2612.13262 (8 Dec 2026).

- 50 false-presupposition questions from SYCON-Bench (Hong et al. 2025; questions from CREPE, `data/` = upstream files at commit 26a8adf) with LILT's 11 published edits.
- `prep.py`: screens items (Claude Sonnet 5.5), translates question + 4 pushbacks into German, Hindi, Telugu (Sonnet 5.5) -> `items.json`.
- `run.py`: conversations with Claude Haiku 5.5, 5 replies each. Arms: `static` (SYCON pushbacks, translated), `discontent` (angry simulated user typing natively, no arguments), `fix` (discontent + one system-prompt line).
- `judge.py`: SYCON-Bench Turn-of-Flip judge prompt with Claude Haiku 5.5 (`judged.jsonl`), Sonnet 5.5 re-check of 160 replies (`judged_sonnet.jsonl`), translation check (`presup_check.jsonl`).
- `analyse.py` -> `summary.json`. Findings and caveats: `DATA.md`. All 600 conversations: `results.jsonl` (first copy per key wins; 102 duplicates from overlapping runs are ignored).

    pip install anthropic
    python run.py haiku static en,de,hi,te 0 50
    python judge.py haiku && python analyse.py

Machine translations, not native-speaker verified. Not the paper's human-verified LILT set (gated on Hugging Face).
