# EP078: does Dory's last-loop KV cache cost accuracy?

Tokenwright episode 78 (21 Dec 2026). Tiny Dory-style looped transformers (input layer, one shared layer x loops, output layer) trained on a CPU, then decoded with a per-loop KV cache (exact), Nvidia Dory's last-loop cache (arXiv 2611.03998, sec. 6.1), and last-loop with a streamed prompt.

- `lastloop.py`: model, task, training, the three cache modes, eval (`python lastloop.py --task chain --arch f4 --seed 0`)
- `results.jsonl`: every run; `summary.txt`: means; `DATA.md`: setup, results, discarded runs, limits

Headline: at the trained loop count, -0.3 points for half the cache; at 8 loops, -2.8 (-6.9 with a streamed prompt), and errors compound answer by answer.
