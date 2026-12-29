import sys, re, numpy as np, subprocess
pat = re.compile(r"^[a-z][a-z-]*[a-z]$")
words = set(l.rstrip("\n") for l in open("words.txt", encoding="utf8") if pat.match(l))
p = subprocess.Popen(["unzip", "-p", "glove.840B.300d.zip"], stdout=subprocess.PIPE)
vocab, vecs = [], []
for line in p.stdout:
    sp = line.find(b" ")
    w = line[:sp].decode("utf8", "replace")
    if w in words:
        vocab.append(w); vecs.append(np.asarray(line[sp+1:].split(), "float32"))
d = {}
for w, v in zip(vocab, vecs):
    d[w] = v  # same as dat.py: later duplicate overwrites
np.savez("dat_vectors.npz", words=np.array(list(d)), vecs=np.stack(list(d.values())))
print("vectors", len(d), "EXTRACTDONE")
