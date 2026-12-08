"""Transcribe every clip with every model on CPU. Model order shuffled per clip (paired timing).
Usage: run.py <out.jsonl> <threads> [models,comma] [sets,comma]. Resumable."""
import sys, os, json, time, random
import numpy as np, soundfile as sf
out, TH = sys.argv[1], int(sys.argv[2])
MODELS = sys.argv[3].split(",") if len(sys.argv) > 3 else ["cohere_nano", "whisper_turbo", "whisper_small"]
SETS = sys.argv[4].split(",") if len(sys.argv) > 4 else ["clean", "other", "snr10", "snr5", "snr0"]
os.environ["OMP_NUM_THREADS"] = str(TH)
import torch; torch.set_num_threads(TH)
man = json.load(open("clips/manifest.json"))["clips"]
done = set()
if os.path.exists(out):
    for l in open(out): r = json.loads(l); done.add((r["model"], r["set"], r["uid"]))
M = {}
def load(name):
    t = time.time()
    if name == "cohere_nano":
        from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
        mid = "CohereLabs/cohere-transcribe-2.0-nano"
        p = AutoProcessor.from_pretrained(mid)
        m = AutoModelForSpeechSeq2Seq.from_pretrained(mid, dtype=torch.float32).eval()
        def f(a):
            inp = p.apply_transcription_request(a, language="en")
            ci = inp.get("audio_chunk_index") if hasattr(inp, "get") else None
            inp = inp.to(m.device, dtype=m.dtype)
            with torch.inference_mode():
                o = m.generate(**inp)
            return p.decode(o, skip_special_tokens=True, audio_chunk_index=ci)[0] if ci is not None else p.decode(o, skip_special_tokens=True)[0]
    else:
        from faster_whisper import WhisperModel
        path = {"whisper_turbo": "mobiuslabsgmbh/faster-whisper-large-v3-turbo", "whisper_small": "Systran/faster-whisper-small",
                "whisper_base": "Systran/faster-whisper-base.en"}[name]
        w = WhisperModel(path, device="cpu", compute_type="int8", cpu_threads=TH)
        def f(a):
            segs, _ = w.transcribe(a.astype(np.float32), language="en")
            return " ".join(s.text.strip() for s in segs)
    print(f"loaded {name} in {time.time()-t:.1f}s", flush=True)
    return f
for n in MODELS: M[n] = load(n)
# warm-up
a0, _ = sf.read(man[0]["wav"])
for n in MODELS: M[n](a0)
rng = random.Random(7)
clips = [c for c in man if c["set"] in SETS]
with open(out, "a") as fo:
    for i, c in enumerate(clips):
        a, sr = sf.read(c["wav"]); a = a.astype(np.float32)
        order = MODELS[:]; rng.shuffle(order)
        for n in order:
            if (n, c["set"], c["uid"]) in done: continue
            t = time.perf_counter(); hyp = M[n](a); wall = time.perf_counter() - t
            fo.write(json.dumps(dict(model=n, set=c["set"], uid=c["uid"], dur=c["dur"], wall=round(wall, 4), threads=TH,
                                     hyp=hyp, ref=c["ref"], ts=time.time())) + "\n"); fo.flush()
        print(i + 1, len(clips), c["set"], c["uid"], flush=True)
print("RUNDONE", flush=True)
