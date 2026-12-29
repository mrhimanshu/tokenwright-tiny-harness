"""Claude as the teacher: label Banking77 queries (25 per request) with Claude, via the Message Batches API.

    python teach.py pilot <model>
    python teach.py submit <model> <split> <tag>      # split = train | test
    python teach.py collect <tag>
"""
import csv, json, os, random, re, sys, time
from pathlib import Path
import anthropic

HERE = Path(__file__).resolve().parent
CATS = json.load(open(HERE / "data/categories.json"))
PER = 25
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-opus-5-6": (4, 20), "claude-opus-5-5": (4, 20), "claude-sonnet-5-6": (2, 10)}
EFFORT = {"claude-opus-5-6": "low", "claude-opus-5-5": "low"}
OUT = HERE / "runs"

PROMPT = """You label customer messages sent to a mobile banking app's support chat. Each message gets exactly one intent from this list of 77:

{cats}

Messages:
{msgs}

Reply with one line per message, in order, formatted as: number|intent
Use only intent names from the list, written exactly as shown. No other text."""


def rows(split):
    return [(r["text"], r["category"]) for r in csv.DictReader(open(HERE / f"data/{split}.csv"))]


def chunks(split):
    n = len(rows(split))
    idx = list(range(n))
    random.Random(94).shuffle(idx)
    return [idx[i:i + PER] for i in range(0, n, PER)]


def build(split, ids):
    rs = rows(split)
    msgs = "\n".join(f"{k + 1}. {rs[i][0].strip()}" for k, i in enumerate(ids))
    return PROMPT.format(cats="\n".join(CATS), msgs=msgs)


def params(model, text):
    p = {"model": model, "max_tokens": 16000, "messages": [{"role": "user", "content": text}]}
    if model in EFFORT:
        p["output_config"] = {"effort": EFFORT[model]}
    return p


def client():
    return anthropic.Anthropic(api_key=Path(os.path.expanduser("~/.config/anthropic/key")).read_text().strip())


def parse(text, ids):
    got = {}
    for line in text.splitlines():
        m = re.match(r"\s*(\d+)\s*[|:.)-]\s*([A-Za-z_?]+)", line)
        if m:
            k = int(m.group(1)) - 1
            if 0 <= k < len(ids):
                got[ids[k]] = m.group(2).strip()
    return got


def pilot(model):
    c = client()
    ch = chunks("train")[:2]
    for ids in ch:
        m = c.messages.create(**params(model, build("train", ids)))
        text = "".join(b.text for b in m.content if b.type == "text")
        got = parse(text, ids)
        rs = rows("train")
        acc = sum(got.get(i) == rs[i][1] for i in ids) / len(ids)
        print(model, m.stop_reason, m.usage.input_tokens, m.usage.output_tokens, "parsed", len(got), "agree", acc)
        print(text[:300])


def submit(model, split, tag):
    reqs = [{"custom_id": f"c{j}", "params": params(model, build(split, ids))} for j, ids in enumerate(chunks(split))]
    b = client().messages.batches.create(requests=reqs)
    meta = {"tag": tag, "model": model, "split": split, "batch": b.id, "n": len(reqs), "submitted": time.time()}
    (OUT / f"{tag}.meta.json").write_text(json.dumps(meta))
    print(tag, b.id, len(reqs))


def collect(tag):
    meta = json.loads((OUT / f"{tag}.meta.json").read_text())
    c = client()
    while True:
        b = c.messages.batches.retrieve(meta["batch"])
        if b.processing_status == "ended":
            break
        print(tag, b.request_counts, flush=True)
        time.sleep(60)
    ch = chunks(meta["split"])
    rs = rows(meta["split"])
    labels, ti, to, errs = {}, 0, 0, 0
    for r in c.messages.batches.results(meta["batch"]):
        ids = ch[int(r.custom_id[1:])]
        if r.result.type != "succeeded":
            errs += 1
            continue
        m = r.result.message
        ti += m.usage.input_tokens
        to += m.usage.output_tokens
        text = "".join(x.text for x in m.content if x.type == "text")
        labels.update(parse(text, ids))
    out = []
    for i, (t, y) in enumerate(rs):
        lab = labels.get(i)
        out.append({"i": i, "text": t, "human": y, "claude": lab, "valid": lab in CATS})
    (OUT / f"{tag}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in out))
    pi, po = PRICE[meta["model"]]
    cost = (ti * pi + to * po) / 1e6
    agree = sum(x["claude"] == x["human"] for x in out) / len(out)
    s = {"tag": tag, "model": meta["model"], "split": meta["split"], "n": len(out), "agree_with_human": agree,
         "missing": sum(x["claude"] is None for x in out), "invalid": sum(not x["valid"] for x in out),
         "errors": errs, "in_tokens": ti, "out_tokens": to, "cost_list_usd": cost, "cost_batch_usd": cost / 2}
    (OUT / f"{tag}.summary.json").write_text(json.dumps(s, indent=1))
    print(json.dumps(s))


if __name__ == "__main__":
    a = sys.argv
    {"pilot": lambda: pilot(a[2]), "submit": lambda: submit(a[2], a[3], a[4]), "collect": lambda: collect(a[2])}[a[1]]()
