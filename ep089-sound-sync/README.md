# EP089: Can Claude time sound effects to the picture?

ChatGPT's new sound generation (Dec 2026) pairs with GPT-6.3 Astra to "sync sounds to visual cues". The hard half of sync is knowing *when* things happen. Here, three Claude models get the frames of a silent clip (2, 6 or 12 per second, each stamped with its time) and are asked for the exact moment of every impact, to the millisecond. No tools, one message.

- `scenes.py`: the 5 synthetic clips with exact impact times (ball, drops, walk, hammer2, lamp; plus the pilot's formula-driven `steps`/`hammer`)
- `run.py`: one API call per run; scoring (one-to-one match within 250 ms; "in sync" = -45..+125 ms, ITU-R BT.1359 detectability)
- `summarize.py`: tables + frame-only baselines (snap to next frame, midpoint); `summary.txt`, `summary.json`, `DATA.md`
- `results.jsonl` (135 runs), `pilot.jsonl` (15 pilot runs), `files/`: every reply with the true times
- `render_seq.py`, `preview.py`: the crisp frames used in the video

Run: `python run.py claude-opus-5-6 ball 1 2` (model, scene, seed, fps). Video: Tokenwright on YouTube. Results in DATA.md.
