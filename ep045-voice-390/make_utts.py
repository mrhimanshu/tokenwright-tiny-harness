# Make the 10 "user" utterances (voice Adrian, never used in the video). P = has a mid-sentence pause.
import json, numpy as np, sys
from common import tts_rest, SR
UTTS = [
 ("u01", ["What time does the pharmacy on Main Street close today?"]),
 ("u02", ["Can you move my dentist appointment to Friday morning?"]),
 ("u03", ["How much is a return ticket from Manchester to London?"]),
 ("u04", ["Is it going to rain in Leeds this afternoon?"]),
 ("u05", ["Remind me to call my mum at six."]),
 ("u06", ["What's the difference between a credit card and a debit card?"]),
 ("u07", ["Turn the living room lights down to thirty percent."]),
 ("p08", ["I need a table for", "four people tomorrow at seven."]),
 ("p09", ["My order number is", "eight four two, and it never arrived."]),
 ("p10", ["Could you book me a taxi to", "the airport for five a m?"]),
]
PAUSE = 0.8
def trim(x, thr=300):
    idx = np.where(np.abs(x) > thr)[0]
    return x[max(idx[0]-160,0): idx[-1]+160]
meta = {}
for uid, parts in UTTS:
    segs = []
    for i, p in enumerate(parts):
        a = trim(np.frombuffer(tts_rest(p), dtype=np.int16))
        if i: segs.append(np.zeros(int(PAUSE*SR), np.int16))
        segs.append(a)
    speech = np.concatenate(segs)
    lead = np.zeros(int(0.3*SR), np.int16)
    x = np.concatenate([lead, speech])
    x.tofile(f"utts/{uid}.pcm")
    meta[uid] = {"text": " ".join(parts), "speech_end_s": len(x)/SR, "pause": len(parts) > 1,
                 "pause_at_s": (0.3 + len(segs[0])/SR) if len(parts) > 1 else None}
    print(uid, round(len(x)/SR, 2), meta[uid]["text"])
json.dump(meta, open("utts/meta.json", "w"), indent=1)
