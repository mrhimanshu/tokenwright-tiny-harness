"""Opus labels everything, a human fixes a random k of them (k = 250, 1000, 2500); human rows weighted w. MiniLM + LR student."""
import json, random
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
import students as S
res = []
for k in (250, 1000, 2500):
    for w in (1, 5):
        for seed in (0, 1, 2):
            hum = set(random.Random(seed).sample(range(len(S.tr)), k))
            y = [S.labels["human"][i] if i in hum else S.labels["opus"][i] for i in range(len(S.tr))]
            sw = np.array([w if i in hum else 1 for i in range(len(S.tr))], float)
            clf = LogisticRegression(C=20, max_iter=3000).fit(S.Etr, y, sample_weight=sw)
            acc = float((clf.predict(S.Ete) == S.yte).mean())
            res.append({"k_human": k, "weight": w, "seed": seed, "acc": acc}); print(res[-1], flush=True)
(S.R / "mix.jsonl").write_text("".join(json.dumps(x) + "\n" for x in res))
