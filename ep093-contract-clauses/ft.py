"""Fine-tuned tiny transformer: nlpaueb/legal-bert-small-uncased (35M params) as a cross-encoder over
(clause type + definition, sentence) pairs, trained on CPU. Same pieces, threshold rule and scorer as tiny.py.

    python ft.py --seed 0 [--epochs 2] [--max_pairs 60000]
"""
import argparse, json, random, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tiny import units, unit_labels, reply, TYPES, score, contract_items  # noqa: E402

DEF = {t["name"]: t["definition"] for t in json.load(open(HERE / "data/types.json"))}
MODEL = str(HERE / "legalbert_small")  # nlpaueb/legal-bert-small-uncased @0e23f7a, converted to safetensors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=float, default=2)
    ap.add_argument("--max_pairs", type=int, default=60000)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--maxlen", type=int, default=96)
    a = ap.parse_args()
    tag = f"ft_legalbert_s{a.seed}"
    torch.manual_seed(a.seed)
    torch.set_num_threads(a.threads)
    rng = random.Random(a.seed)
    t0 = time.time()
    dev = [json.loads(l) for l in open(HERE / "data/dev.jsonl")]
    test = [json.loads(l) for l in open(HERE / "data/items.jsonl")]
    devc = {d["contract"] for d in dev}
    train = [json.loads(l) for l in open(HERE / "data/train_contracts.jsonl")]
    train = [c for c in train if c["title"] not in devc]
    U, pos = [], defaultdict(list)  # U: unit texts; pos[t]: unit ids positive for t
    for c in train:
        by_sec = defaultdict(dict)
        for it in contract_items(c, TYPES):
            by_sec[it["section"]][it["type"]] = it
        for k, d in by_sec.items():
            text = d[TYPES[0]]["text"]
            us = units(text)
            base = len(U)
            U.extend(text[s:e][:1500] for s, e in us)
            for t in TYPES:
                for j, y in enumerate(unit_labels(text, us, [tuple(x) for x in d[t]["spans"]])):
                    if y:
                        pos[t].append(base + j)
    anypos = sorted({u for v in pos.values() for u in v})
    pairs = []
    npos = sum(len(v) for v in pos.values())
    ratio = max(1, (a.max_pairs - npos) // max(1, npos))
    for t in TYPES:
        P = set(pos[t])
        pairs += [(t, u, 1) for u in pos[t]]
        k = ratio * len(pos[t])
        other = [u for u in rng.sample(anypos, min(len(anypos), k)) if u not in P][: k // 2]
        rand = [u for u in rng.sample(range(len(U)), k) if u not in P][: k - len(other)]
        pairs += [(t, u, 0) for u in other + rand]
    rng.shuffle(pairs)
    pairs = pairs[: a.max_pairs]
    print(f"units {len(U)} positives {npos} pairs {len(pairs)} ratio {ratio} prep {time.time()-t0:.0f}s", flush=True)

    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL, num_labels=2)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
    bs = 32
    steps = int(len(pairs) * a.epochs / bs)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, s / (0.06 * steps)) * max(0.0, (steps - s) / steps))
    q = lambda t: f"{t}: {DEF[t]}"
    model.train()
    t1 = time.time()
    for step in range(steps):
        b = [pairs[(step * bs + j) % len(pairs)] for j in range(bs)]
        enc = tok([q(t) for t, _, _ in b], [U[u] for _, u, _ in b], truncation="only_second", max_length=a.maxlen,
                  padding=True, return_tensors="pt")
        out = model(**enc, labels=torch.tensor([y for _, _, y in b]))
        out.loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); sched.step(); opt.zero_grad()
        if step % 100 == 0:
            el = time.time() - t1
            print(f"step {step}/{steps} loss {out.loss.item():.4f} {el:.0f}s eta {el/(step+1)*(steps-step-1):.0f}s", flush=True)
    t_train = time.time() - t1
    model.eval()

    @torch.no_grad()
    def predict(items):
        res = []
        for it in items:
            us = units(it["text"])
            texts = [it["text"][s:e][:1500] for s, e in us]
            p = []
            for i in range(0, len(texts), 64):
                enc = tok([q(it["type"])] * len(texts[i:i + 64]), texts[i:i + 64], truncation="only_second",
                          max_length=a.maxlen, padding=True, return_tensors="pt")
                p.extend(torch.softmax(model(**enc).logits, -1)[:, 1].tolist())
            res.append((us, np.array(p)))
        return res

    dp = predict(dev)
    best = None
    for thr in np.arange(0.3, 0.995, 0.01):
        rows = [score.counts(it["text"], [tuple(s) for s in it["spans"]], reply(it["text"], us, p, thr))
                for it, (us, p) in zip(dev, dp)]
        f = score.micro(rows)[2]
        if best is None or f > best[1]:
            best = (float(thr), f)
    t2 = time.time()
    tp = predict(test)
    t_test = time.time() - t2
    rows = []
    for i, (it, (us, p)) in enumerate(zip(test, tp)):
        r = reply(it["text"], us, p, best[0])
        rows.append({"i": i, "type": it["type"], "answer": r, "probs": [round(float(x), 4) for x in p],
                     **score.counts(it["text"], [tuple(s) for s in it["spans"]], r)})
    P, R, F = score.micro(rows)
    sub = set(random.Random(93).sample(range(1223), 400))
    Ps, Rs, Fs = score.micro([r for r in rows if r["i"] in sub])
    summ = {"tag": tag, "model": MODEL, "params": sum(p.numel() for p in model.parameters()), "pairs": len(pairs),
            "epochs": a.epochs, "maxlen": a.maxlen, "threads": a.threads, "threshold": best[0], "dev_f1": best[1], "precision": P,
            "recall": R, "f1": F, "precision_s400": Ps, "recall_s400": Rs, "f1_s400": Fs,
            "train_s": round(t_train), "test_s": round(t_test), "ms_per_item": round(1000 * t_test / len(test), 1)}
    (HERE / "runs" / f"{tag}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
    (HERE / "runs" / f"{tag}.summary.json").write_text(json.dumps(summ, indent=1))
    model.save_pretrained(HERE / f"ckpt_{tag}")
    tok.save_pretrained(HERE / f"ckpt_{tag}")
    print(json.dumps(summ), flush=True)


if __name__ == "__main__":
    main()
