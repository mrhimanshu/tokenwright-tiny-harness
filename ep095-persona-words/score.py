"""DAT scoring (same rules as jayolson dat.py: validate, first 7 unique valid words, mean cosine distance x100)."""
import json, os, re, itertools, sys, numpy as np, statistics as st
from collections import defaultdict, Counter
Z = np.load(os.environ.get("DAT_VECTORS", "dat_vectors.npz"))
V = {w: v for w, v in zip(Z["words"].tolist(), Z["vecs"])}
def validate(word):
    clean = re.sub(r"[^a-zA-Z- ]+", "", word).strip().lower()
    if len(clean) <= 1: return None
    c = [re.sub(r" +", "-", clean), re.sub(r" +", "", clean)] if " " in clean else [clean] + ([re.sub(r"-+", "", clean)] if "-" in clean else [])
    for x in c:
        if x in V: return x
    return None
def cos(a, b):
    a, b = V[a], V[b]; return 1 - float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
def dat(words, minimum=7):
    u = []
    for w in words:
        v = validate(w)
        if v and v not in u: u.append(v)
    if len(u) < minimum: return None
    s = u[:minimum]
    return sum(cos(a, b) for a, b in itertools.combinations(s, 2)) / 21 * 100
if __name__ == "__main__":
    print(dat("arm eyes feet hand head leg body".split()), dat("bag bee burger feast office shoes tree".split()))  # README examples 50 / 80-ish
