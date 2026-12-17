# EP070: typed vs spoken coding requests (Claude Code voice chat, tested on the transcript)

12 small Python functions with exact rules + hidden tests. Each request typed, dictated and rambled; spoken by Soniox TTS, transcribed by faster-whisper large-v3-turbo and base.en; answered by Claude Haiku 5.5 / Sonnet 5.5 / Opus 5.5. 720 runs, $3.17.

Results and caveats: [DATA.md](DATA.md). Video: Tokenwright on YouTube.

Pipeline: `make_spoken.py` (spoken.json) → `speak.py tts` + `speak.py asr` (transcripts.json; audio not committed) → `sweep.sh` / `run.py` (results_*.jsonl) → `analyse.py`.
Keys are read from ~/.config/anthropic/key and ~/.config/soniox/key.
