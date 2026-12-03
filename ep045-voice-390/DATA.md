# EP045 DATA: can a DIY voice agent hit Gemini 4 Live's 390 ms? (my runs, 3 Dec 2026, 22:11–22:55 UTC)

Box: Quill cloud VPS, Manchester GB, 4 vCPU. Parts: Soniox STT stt-rt-v6 (semantic endpointing) → Claude (streaming, thinking off)
→ Soniox TTS tts-rt-v2 (WebSocket, voice Juliet, 24 kHz pcm). Fake caller = Soniox voice Adrian, 16 kHz, streamed in 20 ms chunks at real time.
Clock: end of caller speech (last sample delivered) → first reply audio chunk received. Raw: lab/results.jsonl (210 turns),
lab/results_hesitation.jsonl (63), lab/results_tuned_ack.jsonl (30). Code: lab/bench.py, lab/analyse.py → lab/analyse.txt, lab/summary.json.
Utterances: u01–u07 plain questions; p08–p10 two TTS halves with a 0.8 s dead-silent gap; h11–h13 one TTS call with "um"/"..." (longest pause 0.92/0.46/0.36 s).
Each of 7 arms × 10 utterances × 3 rounds, arm order shuffled per utterance. Median of the 21 plain-question turns (u01–u07 × 3) unless noted.

| arm | what | total median | p10–p90 | endpoint wait | Claude 1st token (after end) | TTS 1st audio | <390 | <1 s |
|---|---|---|---|---|---|---|---|---|
| naive | full transcript → full answer (non-streaming) → REST TTS whole file, cold | **12,242 ms** | 9,564–17,409 | 469 | (full answer 903) | 9,887 (REST, 12.2 s of audio) | 0/21 | 0/21 |
| stream_cold | streaming, TTS socket opened when reply starts | 1,664 | 1,512–1,792 | 459 | 528 | 356 (+connect) | 0 | 0 |
| stream | streaming, sockets pre-opened, default endpointing | **1,441** | 1,321–1,649 | 460 | 523 | 455 | 0 | 0 |
| tuned | + Soniox docs' low-latency endpoint (level 2, sens 0.3, max 1500) | **1,234** | 1,190–1,330 | 237 | 532 | 460 | 0 | 0 |
| tuned_sonnet | tuned, Claude Sonnet 5.5 | 1,555 | 1,293–1,911 | 233 | 647 | 651 | 0 | 0 |
| max | every endpoint knob fastest (level 3, sens 0.5, max 500) | **1,168** | 994–1,773 | 120 | 544 | 459 | 0 | 3/21 |
| max_ack | max + instant "Okay." stream | **534** | 349–1,140 | 161 | 530 | "Okay" 340 after end | **5/21** (best 294) | 18/21 |
| tuned_ack | tuned + instant "Okay." (run after the hesitation test) | **603** (u only; 586 incl. h) | 420–700 range | 257 | 509 | "Okay" 340 after end | 0/21 | **21/21** |

- With "Okay.", the real answer's first audio still lands ~0.9 s after the endpoint (max_ack 908 ms, tuned_ack 888 ms).
- Floor: after the endpoint fires, Claude Haiku first token + TTS first audio ≈ 1.0 s (stream 980, tuned 997, max 999 ms median).
- Opening the TTS socket late: +223 ms (1,664 vs 1,441).

## Cut-offs (agent answered before the caller finished)
- Dead-silent 0.8 s gap (p08–p10): 9/9 cut in EVERY arm, default included. Harsh case: the first half was synthesized as a complete sentence.
  Example (stream, p08): heard "I need a table for—" → reply "Sure, I can help with that. How many people is the table for, and what day and time would you like?"
- Natural hesitation (h11–h13): naive/stream_cold/stream/tuned/tuned_sonnet/tuned_ack 0/9 each; max 9/9, max_ack 9/9
  (heard "I need a table for—", "My order number is 8.", "Could you book me a taxi to—").
- So max buys ~66 ms over tuned (1,168 vs 1,234) and interrupts every hesitating caller.

## Not tested / caveats
- Gemini 4 Live itself: our Gemini key has 0 quota (429). Google's 0.39 s is their number; they don't define the clock start.
- One network location (Manchester), one evening; latencies depend on region. Fake caller is TTS, not a human.
- Costs: ~300 Haiku + 30 Sonnet short calls (< $0.10) + Soniox STT/TTS minutes (a few cents).
