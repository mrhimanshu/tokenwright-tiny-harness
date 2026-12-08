# EP053 DATA: Cohere Transcribe 2 Nano vs Whisper on a CPU with no GPU (8 Dec 2026, 22:05–23:20 UTC)

Claims checked (Cohere blog 7 Dec 2026, model card): Nano 450M, English Open ASR avg WER 5.22%, CHiME-6 14.92% vs Whisper large-v3 20.29%;
"20,000x+ real time" (batch offline, NVIDIA H200, Fast-GPU-ASR); no CPU numbers published.

## Setup
- Machine: shared cloud container, 4-core VPS capped at 3.6 CPUs / 11 GB, no GPU. Every model got **3 threads** (torch.set_num_threads(3) / faster-whisper cpu_threads=3).
  Host steal at start ~1–6% (vmstat), load 1.3–3.3 (other jobs light).
- Models:
  - **cohere_nano**: CohereLabs/cohere-transcribe-2.0-nano (model.safetensors sha256 4b59b6ce…bedc14, verified), transformers 5.28.0.dev0 (git main), torch 2.15.0+cpu,
    float32, `processor.apply_transcription_request(audio, language="en")` + `model.generate` defaults (verbatim mode, greedy).
  - **whisper_turbo**: mobiuslabsgmbh/faster-whisper-large-v3-turbo (809M), faster-whisper 1.2.1, int8, defaults (beam 5), language en.
  - **whisper_small**: Systran/faster-whisper-small (244M), same settings.
- Audio: LibriSpeech (openslr.org/12, tarball md5 verified), 16 kHz.
  - clean: 30 clips from test-clean, 30 different speakers, 5–20 s each, 288.8 s total (seed 53, `prep.py`).
  - other: 30 clips from test-other (harder speakers), 311.5 s.
  - snr10 / snr5 / snr0: the 30 clean clips + babble = sum of 3 other test-other speakers (3005, 533, 6938; not in either set), RMS-normalised,
    mixed at 10, 5 and 0 dB SNR (random offset per clip).
- Run (`run.py`): one clip at a time (batch 1), warm-up first, the order of the 3 models shuffled per clip (paired timing), 150 clips x 3 models = 450 transcripts
  (`results.jsonl`, with wall time per transcript). WER with jiwer after the Whisper English text normalizer (transformers WhisperTokenizer.normalize) on both sides.

## Speed (all 150 clips, 1,466.5 s of audio)
| model | wall s | x real time | 1 h of audio takes |
|---|---|---|---|
| cohere_nano | 354.5 | **4.14x** | 14.5 min |
| whisper_small | 701.9 | 2.09x | 28.7 min |
| whisper_turbo | 1,363.8 | 1.08x | 55.8 min |
- Paired per clip: Whisper turbo wall / Nano wall median **4.43x** (min 1.59, all 150 clips > 1). Whisper small / Nano median 1.69x (Nano faster on 148 of 150).
- vs the 20,000x H200 headline: 20,000 / 4.14 = ~4,800x slower (script says "five thousand times").

## Accuracy: word errors (S+D+I) / WER %
| set | words | cohere_nano | whisper_turbo | whisper_small |
|---|---|---|---|---|
| clean | 830 | **11** (1.33%) | **11** (1.33%) | 20 (2.41%) |
| other | 859 | **25** (2.91%) | 33 (3.84%) | 55 (6.40%) |
| snr10 | 830 | **23** (2.77%) | 30 (3.61%) | 51 (6.14%) |
| snr5 | 830 | **44** (5.30%) | 78 (9.40%) | 148 (17.83%) |
| snr0 | 830 | 405 (48.80%) | **368** (44.34%) | 512 (61.69%) |
- Per clip, Nano vs turbo (better / tie / worse): clean 6/20/4, other 5/24/1, snr10 6/22/2, snr5 14/13/3, snr0 12/2/16.
- snr5: Nano 44 vs turbo 78 errors = 44% fewer.
- snr0 failure modes:
  - whisper_turbo on 1995-1837-0014: "We knew that it had been a blue day. We knew that it had been a blue day. Green Horn. That one thing sure. Green Horn. ..."
    (ref: "HE STOOD A MOMENT BEWILDERED THEN TURNED AND RUSHED UPON THE ISLAND ..."). "Green Horn" appears in turbo output 1x at snr5, 2x at snr0; small 3x at snr0.
    The babble speaker 3005 reads "GREENHORNS FLATHEADS" (3005-163390-0011).
  - whisper_small on the same clip: empty output after 65.2 s.
  - cohere_nano on 7021-85628-0022: "I'm not really sure because I'm not the specialist, but you do not know that."
    (ref: "AND ALL HIS BROTHERS AND SISTERS STOOD ROUND AND LISTENED WITH THEIR MOUTHS OPEN"; 0 words right). Nano never produced a repeated sentence; no empty outputs.

## Extra (`extra.py`, run alone after the main run)
- Batched throughput, Nano, all 30 clean clips (288.8 s), 3 repeats each: batch 1 = 4.72x (4.52/4.79/4.87), batch 4 = 5.10x, batch 8 = 4.99x.
  Batching barely helps on this CPU (+6–8%). (Batch-1 here is a bit faster than in the main run because nothing else was interleaved.)
- Long-form: the first 20 clean clips joined with 0.7 s silence (201.0 s, 536 words; `clips/long_20.wav`), 3 repeats, order alternated:
  Nano 5.74x real time (5.66/5.46/6.09), 5 errors (0.93% WER) every run; Whisper turbo 1.77x (1.75/1.67/1.88), 4 errors (0.75%). Nano 3.2x faster.
- Note: hyperframes snapshots and narration checks (1 thread, nice 15) ran on the same box during part of `extra.py`; the batch and long-form
  timings may be a few % low. The main 450-transcript run had nothing else of ours running.

## Not tested
- The 2B Transcribe 2 (fp32 would need ~8 GB RAM on a shared 11 GB container); Nano in int8/ONNX builds; other languages; real meetings / phone audio.

## Cost
- $0 API. Downloads: LibriSpeech test-clean + test-other (675 MB), Nano 0.9 GB, Whisper models already cached.
