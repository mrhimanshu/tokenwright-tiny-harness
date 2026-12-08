"""Pick LibriSpeech clips and build a babble-noise ladder. Output: clips/*.wav (16 kHz) + clips/manifest.json"""
import os, random, json, tarfile, glob
import numpy as np, soundfile as sf
random.seed(53); np.random.seed(53)
D = "data"
for t in ["test-clean", "test-other"]:
    if not os.path.isdir(f"{D}/LibriSpeech/{t}"):
        tarfile.open(f"{D}/{t}.tar.gz").extractall(D)
def utts(split):
    out = []
    for tf in glob.glob(f"{D}/LibriSpeech/{split}/*/*/*.trans.txt"):
        d = os.path.dirname(tf)
        for line in open(tf):
            uid, txt = line.strip().split(" ", 1)
            out.append(dict(uid=uid, spk=uid.split("-")[0], text=txt, path=f"{d}/{uid}.flac"))
    return sorted(out, key=lambda u: u["uid"])
def pick(split, n):
    us = utts(split); random.shuffle(us); seen, got = set(), []
    for u in us:
        if u["spk"] in seen: continue
        a, sr = sf.read(u["path"]); dur = len(a) / sr
        if 5 <= dur <= 20:
            u["dur"] = dur; got.append(u); seen.add(u["spk"])
        if len(got) == n: break
    return got, seen
os.makedirs("clips", exist_ok=True)
N = 30
clean, sp_c = pick("test-clean", N)
other, sp_o = pick("test-other", N)
# babble: 6 other speakers from test-other not used above
pool = [u for u in utts("test-other") if u["spk"] not in sp_o and u["spk"] not in sp_c]
random.shuffle(pool); bab_spk, bab = set(), []
for u in pool:
    if u["spk"] in bab_spk: continue
    bab.append(u); bab_spk.add(u["spk"])
    if len(bab) == 6: break
L = 16000 * 25
babble = np.zeros(L)
for u in bab:
    a, _ = sf.read(u["path"]); a = np.tile(a, int(np.ceil(L / len(a))))[:L]
    babble += a / (np.sqrt(np.mean(a**2)) + 1e-9)
babble /= np.sqrt(np.mean(babble**2))
man = []
for set_name, items in [("clean", clean), ("other", other)]:
    for u in items:
        a, sr = sf.read(u["path"]); assert sr == 16000
        f = f"clips/{set_name}_{u['uid']}.wav"; sf.write(f, a, sr)
        man.append(dict(set=set_name, uid=u["uid"], spk=u["spk"], dur=round(len(a)/sr, 3), ref=u["text"], wav=f))
        if set_name == "clean":
            off = np.random.randint(0, L - len(a))
            n = babble[off:off+len(a)]
            ps = np.mean(a**2)
            for snr in [10, 5, 0]:
                y = a + n * np.sqrt(ps / 10**(snr/10))
                y = y / max(1.0, np.max(np.abs(y)) / 0.99)
                f2 = f"clips/snr{snr}_{u['uid']}.wav"; sf.write(f2, y, sr)
                man.append(dict(set=f"snr{snr}", uid=u["uid"], spk=u["spk"], dur=round(len(a)/sr, 3), ref=u["text"], wav=f2))
json.dump(dict(babble_speakers=sorted(bab_spk), seed=53, clips=man), open("clips/manifest.json", "w"), indent=1)
for s in ["clean", "other", "snr10", "snr5", "snr0"]:
    c = [m for m in man if m["set"] == s]; print(s, len(c), round(sum(m["dur"] for m in c), 1), "s")
