import json, time, torch, soundfile as sf, numpy as np
torch.set_num_threads(3)
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
mid = "CohereLabs/cohere-transcribe-2.0-nano"
p = AutoProcessor.from_pretrained(mid)
m = AutoModelForSpeechSeq2Seq.from_pretrained(mid, torch_dtype=torch.float32).eval()
print(m.dtype, sum(x.numel() for x in m.parameters())/1e6)
import inspect; print(inspect.signature(p.apply_transcription_request))
c = json.load(open("clips/manifest.json"))["clips"][0]
a, sr = sf.read(c["wav"]); a = a.astype(np.float32)
inp = p.apply_transcription_request(a, language="en", sampling_rate=16000)
print(type(inp), list(inp.keys()))
ci = inp["audio_chunk_index"] if "audio_chunk_index" in inp else None
inp = inp.to(m.device, dtype=m.dtype)
for _ in range(2):
    t = time.time()
    with torch.inference_mode(): o = m.generate(**inp)
    print(time.time() - t, c["dur"])
print(p.decode(o, skip_special_tokens=True, audio_chunk_index=ci))
print(c["ref"])
