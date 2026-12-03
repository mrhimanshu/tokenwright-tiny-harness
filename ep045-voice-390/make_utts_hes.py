# Natural hesitations: one TTS call per sentence, the pause comes from "um" / an ellipsis inside the sentence.
import json, numpy as np
from common import tts_rest, SR
H = [("h11", "I need a table for, um... four people, tomorrow at seven."),
     ("h12", "My order number is... eight four two, and it never arrived."),
     ("h13", "Could you book me a taxi to, uh, the airport, for five a m?")]
meta = json.load(open("utts/meta.json"))
for uid, text in H:
    a = np.frombuffer(tts_rest(text), dtype=np.int16)
    idx = np.where(np.abs(a) > 300)[0]; a = a[max(idx[0]-160, 0): idx[-1]+160]
    fr = 320; rms = np.array([np.sqrt(np.mean(a[i:i+fr].astype(float)**2)) for i in range(0, len(a)-fr, fr)])
    quiet = rms < 150; best = cur = 0
    for q in quiet:
        cur = cur + 1 if q else 0; best = max(best, cur)
    x = np.concatenate([np.zeros(int(0.3*SR), np.int16), a]); x.tofile(f"utts/{uid}.pcm")
    meta[uid] = {"text": text, "speech_end_s": len(x)/SR, "pause": True, "pause_at_s": None, "longest_pause_s": best*fr/SR, "hesitation": True}
    print(uid, round(len(x)/SR, 2), "longest internal pause", best*fr/SR, "s")
json.dump(meta, open("utts/meta_all.json", "w"), indent=1)
