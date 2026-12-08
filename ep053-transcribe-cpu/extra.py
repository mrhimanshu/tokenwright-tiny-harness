"""Extra CPU tests (run after run.py, alone on the machine):
 1) Nano batched throughput: all 30 clean clips, batch sizes 1/4/8, 3 repeats each -> RTFx
 2) Long-form: 20 clean clips joined with 0.7 s silence (~3.3 min), nano vs whisper_turbo, 3 repeats -> WER + RTFx
Writes extra.jsonl"""
import json, time, os, sys
import numpy as np, soundfile as sf, torch
TH = 3; torch.set_num_threads(TH)
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
from faster_whisper import WhisperModel
man = [c for c in json.load(open("clips/manifest.json"))["clips"] if c["set"] == "clean"]
auds = [sf.read(c["wav"])[0].astype(np.float32) for c in man]
mid = "CohereLabs/cohere-transcribe-2.0-nano"
p = AutoProcessor.from_pretrained(mid); m = AutoModelForSpeechSeq2Seq.from_pretrained(mid, dtype=torch.float32).eval()
def nano(batch):
    inp = p.apply_transcription_request(batch, language=["en"] * len(batch))
    ci = inp["audio_chunk_index"]; inp = inp.to(m.device, dtype=m.dtype)
    with torch.inference_mode(): o = m.generate(**inp)
    return p.decode(o, skip_special_tokens=True, audio_chunk_index=ci)
fo = open("extra.jsonl", "a")
nano([auds[0]])
total = sum(len(a) for a in auds) / 16000
for bs in [1, 4, 8]:
    for rep in range(3):
        t = time.perf_counter(); hyps = []
        for i in range(0, len(auds), bs): hyps += nano(auds[i:i+bs])
        w = time.perf_counter() - t
        fo.write(json.dumps(dict(test="batch", model="cohere_nano", bs=bs, rep=rep, audio_s=total, wall=w, rtfx=total / w, n_out=len(hyps),
                                 hyps=hyps if rep == 0 else None)) + "\n"); fo.flush()
        print("batch", bs, rep, round(total / w, 2), flush=True)
# long-form
gap = np.zeros(int(0.7 * 16000), np.float32)
L = np.concatenate(sum([[a, gap] for a in auds[:20]], []))
ref = " ".join(c["ref"] for c in man[:20]); sf.write("clips/long_20.wav", L, 16000)
dur = len(L) / 16000
w = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=TH)
def turbo(a):
    segs, _ = w.transcribe(a, language="en"); return " ".join(s.text.strip() for s in segs)
for rep in range(3):
    for name, fn in ([("cohere_nano", lambda a: " ".join(nano([a]))), ("whisper_turbo", turbo)][::(1 if rep % 2 == 0 else -1)]):
        t = time.perf_counter(); hyp = fn(L); wl = time.perf_counter() - t
        fo.write(json.dumps(dict(test="long", model=name, rep=rep, audio_s=dur, wall=wl, rtfx=dur / wl, hyp=hyp, ref=ref)) + "\n"); fo.flush()
        print("long", name, rep, round(dur / wl, 2), flush=True)
print("EXTRADONE", flush=True)
