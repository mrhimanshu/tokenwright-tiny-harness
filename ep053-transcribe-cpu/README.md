# EP053: Cohere Transcribe 2 Nano vs Whisper on a CPU (no GPU)

Video: Tokenwright, "Cohere Transcribe 2 vs Whisper With No GPU: 4x Faster" (9 Dec 2026).

- `prep.py`: downloads nothing; expects LibriSpeech test-clean/test-other tarballs (openslr.org/12) in `data/`. Picks 30 + 30 clips (seed 53)
  and mixes a babble-noise ladder (10 / 5 / 0 dB) from 3 other test-other speakers. Writes `clips/manifest.json` (here: `clips_manifest.json`).
- `run.py results.jsonl 3`: 150 clips x 3 models (Cohere Nano via transformers main, Whisper large-v3-turbo + small via faster-whisper int8), 3 threads,
  model order shuffled per clip. `results.jsonl` holds every transcript, reference and wall time.
- `score.py`, `paired.py`: WER (Whisper English normalizer + jiwer), speed, per-clip comparisons.
- `extra.py`: batched Nano throughput and a 3.4-minute long-form test (`extra.jsonl`).
- Results: `DATA.md`.

Packages: torch 2.15.0+cpu, transformers 5.28.0.dev0 (git main, needed for cohere_asr_v2), faster-whisper 1.2.1, jiwer.
