# EP077: Looped transformers. Do loops make a model reason better but not know more?

Tokenwright episode 77. Nvidia's Dory1.0-4B and Thinking Machines' Inkling 2 Mini run the same middle layers several times per token
(more depth, no more weights), and the claim is that loops improve reasoning but not factual knowledge. This trains 33 tiny transformers
from scratch on a 4-core CPU (PyTorch, no GPU) to test both halves: one shared layer run 1/2/4 times vs 4 separate layers, an
Inkling-style input/looped-middle/output layout, and a Dory-style "choose the loops at inference" model.

- `loop.py`: `KMAX=4 python loop.py --task hops|facts --arch u1|u2|u4|uR|plain4|loop1|loop4 --seed 0 [--steps --lr --n_ent --bs]`
- `sweep2.sh`: the final sweep; `summarize.py` -> `summary.json`, `summary.txt`
- `results.jsonl`: every model x eval loop count (accuracy per step count, params, train time, inference time)
- `DATA.md`: setup, results, discarded runs, limits

Headline (mean of 3 seeds): reasoning 78.4% (1 layer x1) -> 82.9% (x4) vs 89.7% (4 separate layers, same compute);
knowledge 8.7% -> 11.4% vs 39.7%. 4 loops cost 3.5x the inference time. Tiny models, not Dory or Inkling.
