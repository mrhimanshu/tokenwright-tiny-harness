# EP041: turn thinking off for classification? Tested on Claude 5.5

Tokenwright episode 41 (30 Nov 2026). The tip (AlphaSignal, 27 Nov 2026, on Qwen3.5-9B): "disable reasoning mode with
enable_thinking=False to get faster, shorter responses for tasks like classification."
I tested it on Claude Haiku / Sonnet / Opus 5.5: 3 public datasets (SST-2, banking77, ANLI R3) × 100 items × 3 runs, 8,100 API calls, $4.77.
Results: DATA.md (thinking off ≈ default on accuracy and a third cheaper on Haiku; high effort +5 points; max_tokens 256 with thinking on returned no label on 41 of 900 calls).

```
python fetch.py                                         # sample 100 items per set from the HF datasets-server (seed 41)
python run.py --arms haiku_off,haiku_low,haiku_med,haiku_high,haiku_med_cap256,sonnet_off,sonnet_low,sonnet_high --reps 3 --n 100
python run.py --arms opus_low,opus_med --reps 3 --n 50 --out results_opus.jsonl
python analyse.py
```
Needs `pip install anthropic` and a key in ~/.config/anthropic/key. Each results row has the arm, item id, gold label, prediction, stop reason,
token counts, wall seconds and cost.
