# EP066: how many still frames does Claude need to understand a video?

Tokenwright episode 66 (15 Dec 2026). GPT-6.3 Astra (OpenAI, 11 Dec 2026) reads video natively "instead of extracting individual frames". Claude takes video only as still images, so this measures how many evenly spaced frames Claude Haiku / Sonnet / Opus 5.5 need on 44 synthetic 10-second clips with known answers (bounce count, wheel direction, a 0.3 s flash, order of 4 lights, a car race), and whether tiling frames into one contact sheet is a cheap substitute.

- `clips.py` draws the clips; `run.py <model> <conds> <reps>` asks Claude (needs ANTHROPIC_API_KEY); `analyse.py` makes the tables.
- Results: `DATA.md`, raw answers in `results.jsonl`.
- Headline: 64 separate frames = 100% (Haiku 132/132, Sonnet 44/44, 8.2K input tokens); 8 frames = 46% / 59%; one 8x8 sheet of 64 frames (640x480, ~850 tokens) = 96% (Haiku). On wheels where the frames alias, Claude followed the frames: 1 of 56 answers right.
