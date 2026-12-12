# EP060 lab DATA: can Claude read, edit and write sound stored as code? (12 Dec 2026, 06:00–06:23 UTC)

## Setup
- Format: Qwen-SVG CodeAudio, profile `mdct-r16000-h1024-q9-legacybg` (16 kHz, 64 ms hop, 2048-sample sine-window MDCT, q in -9..9, 11 noise bands).
- Decoder: `codec.py` is a port of the JavaScript player inside Qwen's sample SVGs (`decoder_qwen.js`, copied verbatim). On Qwen's own sample it matches their JS output to 5.2e-7 max abs difference (`xcheck.py`, run with node 26).
- Encoder: ours (Qwen released none). MDCT with the decoder's kernel, per-frame integer gain, coefficients with |q| < 3 dropped, dropped-bin energy written to the noise bands.
- Clips: 6 sentences, Soniox TTS voice Logan, padded with a random 0.4–1.0 s lead and 0.5 s tail. 2.5–3.2 s, 45–52 lines, 8.8–21.7 KB each (`clips/clips.json`).
- Codec size (all 6 clips, 16.9 s): CodeAudio 36.6 kb/s (qmin 3, the files Claude saw), 66.9 kb/s (qmin 2); MP3 32k 33.8 kb/s; Opus 12k 9.6 kb/s; WAV 256 kb/s. Qwen's own sample: 20.4 kb/s. Whisper base.en on decoded audio: qmin 3 2/6 word-perfect (all recognisable), qmin 2 6/6 (`codec_data.json`).
- Models: claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5 at API defaults (adaptive thinking; default effort). System prompt = format summary + file skeleton + the exact decoder JS. The clip was sent in the user turn (prompt-cached). Every edit or written file was played through the decoder and measured; nothing was graded by eye.
- Tasks: HEAR (pick the spoken sentence from 4; chance 25%), TRANSCRIBE (no options; word-error rate), FIND (speech start/end, pass ±0.15 s), QUIETER (exactly -6 dB, pass ±0.5 dB with residual < -20 dB), CUT (silent from T to end: after-T level < -40 dB and before-T error < -20 dB), WRITE (1.0 s 440 Hz tone + 0.5 s silence; pass ±25 cents, duration ±0.05 s, ≥80% energy within ±7 Hz, tail < -40 dB).
- n: Haiku and Sonnet 6 clips × 2 reps for HEAR/FIND/QUIETER/CUT, 6 WRITE runs, 6 TRANSCRIBE (1 rep). Opus (budget): HEAR and TRANSCRIBE 6 × 1, WRITE 3. Opus was not run on FIND/QUIETER/CUT.

## Results (summary.json)
| Task | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
|---|---|---|---|
| HEAR (4 options) | 2/12 (11 replies said it was a guess) | 11/12 | 5/6 |
| TRANSCRIBE (no options), words right | 1/45 ("Hello, how are you?" ×5) | 1/45 ("Oh no, he saw us.") | 0/45 |
| FIND ±0.15 s | 12/12 (max err 0.097 s) | 12/12 (max 0.064 s) | n/a |
| QUIETER -6 dB | 12/12 (all exactly -6.0, noise layer too) | 12/12 | n/a |
| CUT | 10/12 (one left a -26 dB whisper, one edit didn't match the file) | 12/12 | n/a |
| WRITE 440 Hz | 5/6 (4× one bin, 437.5 Hz, -9.9 cents; 1 invalid band) | 5/6 (4× ~440.0 Hz by computing real MDCT coefficients; 1 reply with no file) | 3/3 (2× 437.5 Hz shortcut, 1× 439.99 Hz) |

- How Sonnet "heard": it looked for fricative noise (high bins, 3.5–8 kHz) and its position: "only B begins with an s" (Seven blue cups), "strong high-frequency noise at the end fits the z of rains". Phonetic detective work on the options, not decoding.
- QUIETER method: most replies changed each segment's gainDb by -6 and noiseGain 0.5 → 0.25 (Haiku 9/12, Sonnet 10/12); the rest edited the band knots.
- Cost: Sonnet CUT median 11,496 output tokens and 68.5 s per cut ($1.37 for 12). Sonnet WRITE median 17,641 output tokens, 121 s.
- Total API spend: $4.80 (summary.json total_usd). Smoke test (old prompt without the file skeleton) kept in discarded/.

## Caveats
- Files come from our encoder (built to Qwen's format, played by Qwen's decoder). Qwen's own encoder may produce different (likely sparser, 20 kb/s) files.
- HEAR options differ in length and sounds, which helps detective reasoning; TRANSCRIBE removes that.
- Small n (6 clips); Opus reduced to keep the budget.
