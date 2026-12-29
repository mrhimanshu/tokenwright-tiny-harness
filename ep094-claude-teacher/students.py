"""Train tiny students on Banking77 train queries with labels from humans, Claude Haiku or Claude Opus; score on the
human-labelled test set (3,080). Writes runs/students.jsonl + runs/students_summary.json.

    .venv/bin/python students.py
"""
import csv, json, pickle, random, time, io
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_union, make_pipeline
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
R = HERE / "runs"
CATS = json.load(open(HERE / "data/categories.json"))


def rows(split):
    return [(r["text"], r["category"]) for r in csv.DictReader(open(HERE / f"data/{split}.csv"))]


tr, te = rows("train"), rows("test")
Xtr = [t for t, _ in tr]
Xte = [t for t, _ in te]
yte = np.array([y for _, y in te])
labels = {"human": [y for _, y in tr]}
for src in ("haiku", "opus"):
    d = {json.loads(l)["i"]: json.loads(l) for l in open(R / f"{src}_train.jsonl")}
    labels[src] = [d[i]["claude"] if d[i]["valid"] else None for i in range(len(tr))]
teacher_test = {}
for src in ("haiku", "opus"):
    d = [json.loads(l) for l in open(R / f"{src}_test_r0.jsonl")]
    teacher_test[src] = np.array([x["claude"] for x in d])

# embeddings (cached)
emb_f = R / "emb_minilm.npz"
if not emb_f.exists():
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    t0 = time.time()
    Etr = m.encode(Xtr, batch_size=128, normalize_embeddings=True, show_progress_bar=False)
    t1 = time.time()
    Ete = m.encode(Xte, batch_size=128, normalize_embeddings=True, show_progress_bar=False)
    t2 = time.time()
    np.savez(emb_f, tr=Etr, te=Ete, enc_train_s=t1 - t0, enc_test_s=t2 - t1)
E = np.load(emb_f)
Etr, Ete = E["tr"], E["te"]


def fit_tfidf(X, y):
    vec = make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1),
                     TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2))
    clf = make_pipeline(vec, LogisticRegression(C=20, max_iter=3000))
    clf.fit(X, y)
    return clf


def run(student, src, n, seed):
    idx = [i for i in range(len(tr)) if labels[src][i] is not None]
    if n < len(idx):
        idx = sorted(random.Random(seed).sample(idx, n))
    y = [labels[src][i] for i in idx]
    t0 = time.time()
    if student == "tfidf":
        clf = fit_tfidf([Xtr[i] for i in idx], y)
        fit = time.time() - t0
        t1 = time.time(); pred = clf.predict(Xte); pt = time.time() - t1
        size = len(pickle.dumps(clf))
    else:
        clf = LogisticRegression(C=20, max_iter=3000)
        clf.fit(Etr[idx], y)
        fit = time.time() - t0
        t1 = time.time(); pred = clf.predict(Ete); pt = time.time() - t1
        size = len(pickle.dumps(clf))
    acc = float((pred == yte).mean())
    out = {"student": student, "labels": src, "n": len(idx), "seed": seed, "acc": acc, "fit_s": fit,
           "predict_s": pt, "size_bytes": size}
    for t in ("haiku", "opus"):
        out[f"agree_{t}_test"] = float((pred == teacher_test[t]).mean())
        wrong = teacher_test[t] != yte
        out[f"copies_{t}_mistakes"] = float((pred[wrong] == teacher_test[t][wrong]).mean())
        out[f"n_{t}_wrong"] = int(wrong.sum())
    return out, pred


if __name__ == "__main__":
    res = []
    preds = {}
    for student in ("tfidf", "minilm"):
        for src in ("human", "haiku", "opus"):
            for n in (250, 1000, 2500, 100000):
                seeds = [0] if n >= 100000 else [0, 1, 2]
                for s in seeds:
                    o, p = run(student, src, n, s)
                    res.append(o)
                    if n >= 100000:
                        preds[f"{student}_{src}"] = p.tolist()
                    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in o.items()}), flush=True)
    (R / "students.jsonl").write_text("".join(json.dumps(x) + "\n" for x in res))
    (R / "student_preds_full.json").write_text(json.dumps(preds))
