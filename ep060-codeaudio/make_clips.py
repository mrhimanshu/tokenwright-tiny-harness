"""Make 6 test clips: Soniox Logan sentence, own silence trimmed, padded with a known lead/tail; encode as CodeAudio."""
import json, os, numpy as np, codec, random
random.seed(60)
SENT = [l.split("] ",1)[1].strip() for l in open("clips_tts/script.md") if l.startswith("[a_")]
meta = []
for i, s in enumerate(SENT, 1):
    x = codec.read_wav16k(f"clips_tts/vo/a_{i}.wav")
    env = np.convolve(np.abs(x), np.ones(160)/160, "same")
    on = np.nonzero(env > 0.02 * env.max())[0]
    x = x[max(0, on[0]-80): on[-1]+80]
    x = x / np.max(np.abs(x)) * 0.5
    lead = round(random.uniform(0.4, 1.0), 2); tail = 0.5
    y = np.concatenate([np.zeros(int(lead*16000)), x, np.zeros(int(tail*16000))])
    cid = f"c{i}"
    codec.write_wav(f"clips/{cid}.wav", y)
    svg = codec.encode(y, lang="en")
    open(f"clips/{cid}.svg", "w").write(svg)
    d, _ = codec.decode(svg)
    codec.write_wav(f"clips/{cid}_decoded.wav", d)
    snr = 10*np.log10(np.sum(y**2)/np.sum((y-d[:len(y)]*(np.max(np.abs(y))/max(1e-9,np.max(np.abs(d)))))**2))
    meta.append(dict(id=cid, text=s, lead_s=lead, speech_end_s=round(lead+len(x)/16000, 3), dur_s=round(len(y)/16000, 3),
                     svg_bytes=len(svg.encode()), svg_lines=svg.count("\n")+1, cosine_rows=svg.count("<cosine"), snr_db=round(float(snr), 2)))
    print(meta[-1])
json.dump(meta, open("clips/clips.json", "w"), indent=1)
