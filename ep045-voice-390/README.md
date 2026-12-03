# EP045: can a DIY voice agent hit 390 ms?

Google says Gemini 4 Live reaches first audio in 0.39 s. We built a cascaded voice agent
(Soniox real-time STT with semantic endpointing → Claude streaming → Soniox real-time TTS) and timed
end of caller speech → first reply audio, 8 setups × 10 utterances × 3 rounds (shuffled), from Manchester, 3 Dec 2026.

Headline (median, plain questions): naive 12.2 s · streaming 1.44 s · docs' low-latency endpointing 1.23 s ·
fastest endpointing 1.17 s (but cuts off 9/9 hesitating callers) · + instant "Okay." 0.53 s (fastest settings) / 0.60 s (safe settings, 0 cut-offs).

See DATA.md for the full table. Run: `pip install websockets anthropic numpy`, keys in ~/.config/soniox/key and
~/.config/anthropic/key, then `python make_utts.py && python bench.py 3 results.jsonl && python analyse.py`
(make_utts writes utts/*.pcm; create the `utts/` folder first).

Video: Tokenwright on YouTube.
