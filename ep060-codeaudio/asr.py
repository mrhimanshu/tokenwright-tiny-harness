import sys, json
from faster_whisper import WhisperModel
m = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=2)
for p in sys.argv[1:]:
    segs, _ = m.transcribe(p, beam_size=5, language="en")
    print(json.dumps({"file": p, "text": " ".join(s.text.strip() for s in segs)}))
