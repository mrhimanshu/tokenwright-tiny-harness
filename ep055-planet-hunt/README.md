# EP055: Can Claude find a hidden planet by writing its own code? (and does it invent one in an empty sky?)

Inspired by Anthropic's 8 Dec 2026 post: Claude Fable 5.2 found the dwarf planet candidate TESS TNO-2 with its own shift-and-stack search.

- `make_sky.py` makes synthetic skies (24 frames, 128x128, ~180 stars, pointing jitter, cosmic rays) with a faint/bright moving object or nothing.
- `baseline.py` is a plain (no-AI) shift-and-stack reference search.
- `hunt.py <haiku|sonnet|opus|fable> <bright|faint|empty> <idx>` runs one agent (Messages API, a local `run_python` tool, max 30 code runs) and scores it.
- `analyse.py` builds `summary.json`. Results and caveats: `DATA.md`. Every message and code output: `transcripts/`. Ground truth: `truth/`.
- Skies regenerate from seeds: `python gen_all.py` (bright 101-106, faint 201-206, empty 301-306).

Video: Tokenwright on YouTube.
