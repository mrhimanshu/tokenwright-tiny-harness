# EP060: Can Claude read, edit and write sound stored as code? (Qwen-SVG CodeAudio)

Video: Tokenwright on YouTube, "Can Claude Hear Code? Qwen-SVG's Audio-as-Code, Tested" (12 Dec 2026).

- `codec.py`: Python port of the CodeAudio decoder (profile `mdct-r16000-h1024-q9-legacybg`) plus our own encoder (Qwen released none).
- `xcheck.py` + `xcheck_js.mjs`: checks the port against Qwen's own JavaScript player (max abs diff 5.2e-7 on their sample).
- `run.py`: the Claude test (HEAR, TRANSCRIBE, FIND, QUIETER, CUT, WRITE); `analyse.py` -> `summary.json`; results in `results.jsonl`.
- `clips/`: the 6 test sentences (Soniox voice Logan) as WAV and CodeAudio SVG, plus decoded audio.
- `DATA.md`: setup, results table, caveats. Total API spend $4.80.

Not included: Qwen's decoder JavaScript (`decoder_qwen.js`, needed by `run.py` and `xcheck_js.mjs`). Copy the `<script>` from any sample SVG linked in https://github.com/QwenLM/Qwen-SVG (from `function readAudioParameters` up to `window.addEventListener`).
