"""The tiny model: cut each section into sentence-sized pieces, score each piece for the clause type with a per-type
logistic regression on TF-IDF word n-grams, and quote the pieces above a threshold verbatim in <clause> tags (or NONE).
Trained on the CUAD training contracts minus the dev contracts; the threshold is tuned on /app/dev.jsonl; scored on the
hidden test items with the task's own clauses/score.py.

    python tiny.py [--seed 0] [--tag tiny_tfidf_s0]
"""
import argparse, json, re, sys, time, random
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tb/contract-clauses/environment/workspace"))
from clauses import score  # noqa: E402
from clauses.items import contract_items  # noqa: E402

TYPES = [t["name"] for t in json.load(open(HERE / "data/types.json"))]
SENT = re.compile(r"(?<=[.;:])\s+(?=[A-Z(\"0-9])|\n\s*\n")


def units(text):
    """(start, end) of sentence-sized pieces covering the non-blank text."""
    out, pos = [], 0
    for m in SENT.finditer(text):
        if text[pos:m.start()].strip():
            out.append((pos, m.start()))
        pos = m.end()
    if text[pos:].strip():
        out.append((pos, len(text)))
    # strip whitespace at both ends
    res = []
    for s, e in out:
        seg = text[s:e]
        ls = len(seg) - len(seg.lstrip())
        rs = len(seg.rstrip())
        res.append((s + ls, s + rs))
    return res


def unit_labels(text, us, spans):
    import bisect
    sw = score.words(text)
    starts = [w[1] for w in sw]
    gold = set().union(*score.label_words(sw, spans)) if spans else set()
    lab = []
    for s, e in us:
        lo = bisect.bisect_left(starts, s)
        idx = []
        k = lo
        while k < len(sw) and sw[k][2] <= e:
            idx.append(k); k += 1
        lab.append(1 if idx and sum(k in gold for k in idx) >= 0.5 * len(idx) else 0)
    return lab


def reply(text, us, probs, thr):
    sel = [k for k, p in enumerate(probs) if p >= thr]
    if not sel:
        return "NONE"
    groups, cur = [], [sel[0]]
    for k in sel[1:]:
        if k == cur[-1] + 1:
            cur.append(k)
        else:
            groups.append(cur); cur = [k]
    groups.append(cur)
    return "\n".join(f"<clause>{text[us[g[0]][0]:us[g[-1]][1]]}</clause>" for g in groups)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--grid", action="store_true", help="also screen every (section, type) of the dev contracts")
    ap.add_argument("--frac", type=float, default=1.0, help="share of training contracts to use")
    a = ap.parse_args()
    tag = a.tag or f"tiny_tfidf_s{a.seed}_f{a.frac}"
    t0 = time.time()
    dev = [json.loads(l) for l in open(HERE / "data/dev.jsonl")]
    test = [json.loads(l) for l in open(HERE / "data/items.jsonl")]
    dev_contracts = {d["contract"] for d in dev}
    train = [json.loads(l) for l in open(HERE / "data/train_contracts.jsonl")]
    train = [c for c in train if c["title"] not in dev_contracts]
    rng = random.Random(a.seed)
    rng.shuffle(train)
    train = train[: max(1, int(len(train) * a.frac))]
    # training units: every section of every training contract, labels per type
    X_text, Y = [], defaultdict(list)
    for c in train:
        its = contract_items(c, TYPES)
        by_sec = defaultdict(dict)
        for it in its:
            by_sec[it["section"]][it["type"]] = it
        for k, d in by_sec.items():
            text = d[TYPES[0]]["text"]
            us = units(text)
            X_text.extend(text[s:e] for s, e in us)
            for t in TYPES:
                Y[t].extend(unit_labels(text, us, [tuple(x) for x in d[t]["spans"]]))
    t_prep = time.time() - t0
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=300000, sublinear_tf=True, lowercase=True)
    X = vec.fit_transform(X_text)
    models = {}
    for t in TYPES:
        y = np.array(Y[t])
        if y.sum() == 0:  # no example of this type in a small training share: never quote it
            from sklearn.dummy import DummyClassifier
            models[t] = DummyClassifier(strategy="constant", constant=0).fit(X[:2], [0, 0])
            models[t].predict_proba = lambda Z: np.tile([1.0, 0.0], (Z.shape[0], 1))
            continue
        m = LogisticRegression(C=4.0, max_iter=2000, class_weight="balanced", random_state=a.seed)
        m.fit(X, y)
        models[t] = m
    t_train = time.time() - t0 - t_prep

    def predict(items):
        out = []
        for it in items:
            us = units(it["text"])
            if not us:
                out.append((us, np.array([])))
                continue
            p = models[it["type"]].predict_proba(vec.transform([it["text"][s:e] for s, e in us]))[:, 1]
            out.append((us, p))
        return out

    # threshold on dev (global)
    dp = predict(dev)
    best = None
    for thr in np.arange(0.5, 0.995, 0.01):
        rows = [score.counts(it["text"], [tuple(s) for s in it["spans"]], reply(it["text"], us, p, thr))
                for it, (us, p) in zip(dev, dp)]
        f = score.micro(rows)[2]
        if best is None or f > best[1]:
            best = (float(thr), f)
    thr = best[0]
    t1 = time.time()
    tp = predict(test)
    rows = []
    for i, (it, (us, p)) in enumerate(zip(test, tp)):
        r = reply(it["text"], us, p, thr)
        rows.append({"i": i, "type": it["type"], "answer": r, "maxp": round(float(p.max()), 4) if len(p) else 0.0, **score.counts(it["text"], [tuple(s) for s in it["spans"]], r)})
    t_test = time.time() - t1
    P, R, F = score.micro(rows)
    sub = set(random.Random(93).sample(range(1223), 400))
    Ps, Rs, Fs = score.micro([r for r in rows if r["i"] in sub])
    summ = {"tag": tag, "seed": a.seed, "frac": a.frac, "train_contracts": len(train), "train_units": len(X_text),
            "features": X.shape[1], "threshold": thr, "dev_f1": best[1], "precision": P, "recall": R, "f1": F,
            "f1_s400": Fs, "precision_s400": Ps, "recall_s400": Rs,
            "prep_s": round(t_prep, 1), "train_s": round(t_train, 1), "test_s": round(t_test, 2),
            "ms_per_item": round(1000 * t_test / len(test), 2)}
    out = HERE / "runs"
    out.mkdir(exist_ok=True)
    if a.grid:  # the real-use grid: every section x every type of the 28 dev contracts (never trained on)
        allc = [json.loads(l) for l in open(HERE / "data/train_contracts.jsonl")]
        g = [it for c in allc if c["title"] in dev_contracts for it in contract_items(c, TYPES)]
        gp = predict(g)
        G = []
        for it, (us, p) in zip(g, gp):
            G.append({"type": it["type"], "labels": len(it["spans"]), "maxp": float(p.max()) if len(p) else 0.0, "chars": len(it["text"])})
        stats = {"items": len(G), "labelled": sum(1 for x in G if x["labels"]), "gates": []}
        for gate in [0.05, 0.1, 0.2, 0.3]:
            passed = [x for x in G if x["maxp"] >= gate]
            stats["gates"].append({"gate": gate, "pass": len(passed), "pass_share": len(passed) / len(G),
                                   "labelled_kept": sum(1 for x in passed if x["labels"]),
                                   "labelled_share_kept": sum(1 for x in passed if x["labels"]) / max(1, stats["labelled"])})
        (out / "grid_dev.json").write_text(json.dumps(stats, indent=1))
        print(json.dumps(stats))
    (out / f"{tag}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
    (out / f"{tag}.summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ))


if __name__ == "__main__":
    main()
