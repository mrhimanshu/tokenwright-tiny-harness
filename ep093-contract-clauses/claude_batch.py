"""Run Claude on TinkerBench contract-clauses items with the task's exact request (call_model.INSTRUCTIONS), via the
Message Batches API. One reply per item, scored with the task's own clauses/score.py.

    python claude_batch.py submit <model> <tag> [--subset 400] [--rep 0]
    python claude_batch.py collect <tag>
"""
import json, os, random, sys, time
from pathlib import Path
import anthropic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tb/contract-clauses/environment/workspace"))
from clauses import score  # noqa: E402

TYPES = {t["name"]: t["definition"] for t in json.load(open(HERE / "data/types.json"))}
# copied verbatim from tb/contract-clauses/environment/workspace/call_model.py
INSTRUCTIONS = """You review commercial contracts for a legal team. Below is one section of a contract (section {k} of {n}; the contract was cut into sections of about 3,000 tokens at line breaks, so a clause may start or end at the edge).

Clause type: {type}
What it covers: {definition}

Find every passage in this section that a lawyer would mark as a "{type}" clause. Quote each passage exactly as it appears in the section (the same words in the same order), usually the whole sentence, or only the responsive part of a long sentence. Put each passage in its own <clause>...</clause> tags. If the section has no such passage, reply with the single word NONE.

<section>
{text}
</section>"""
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}  # $/M list
OUT = HERE / "runs"
OUT.mkdir(exist_ok=True)


def items():
    return [json.loads(l) for l in open(HERE / "data/items.jsonl")]


def subset(n):
    return sorted(random.Random(93).sample(range(1223), n))


def client():
    return anthropic.Anthropic(api_key=Path(os.path.expanduser("~/.config/anthropic/key")).read_text().strip())


def submit(model, tag, n=None):
    its = items()
    idx = subset(n) if n else list(range(len(its)))
    reqs = []
    for i in idx:
        it = its[i]
        text = INSTRUCTIONS.format(k=it["section"] + 1, n=it["sections"], type=it["type"],
                                   definition=TYPES[it["type"]], text=it["text"])
        reqs.append({"custom_id": f"i{i}", "params": {"model": model, "max_tokens": 4096,
                                                      "messages": [{"role": "user", "content": text}]}})
    b = client().messages.batches.create(requests=reqs)
    meta = {"tag": tag, "model": model, "batch": b.id, "n": len(idx), "idx": idx, "submitted": time.time()}
    (OUT / f"{tag}.meta.json").write_text(json.dumps(meta))
    print(tag, b.id, len(idx))


def collect(tag):
    meta = json.loads((OUT / f"{tag}.meta.json").read_text())
    c = client()
    while True:
        b = c.messages.batches.retrieve(meta["batch"])
        if b.processing_status == "ended":
            break
        print(tag, b.request_counts, flush=True)
        time.sleep(60)
    its = items()
    rows, ti, to = [], 0, 0
    for r in c.messages.batches.results(meta["batch"]):
        i = int(r.custom_id[1:])
        it = its[i]
        spans = [tuple(s) for s in it["spans"]]
        if r.result.type != "succeeded":
            rows.append({"i": i, "type": it["type"], "error": r.result.type, "answer": None,
                         **score.counts(it["text"], spans, None)})
            continue
        m = r.result.message
        text = "".join(b.text for b in m.content if b.type == "text")
        if m.stop_reason == "max_tokens":
            text_scored = None  # cut off = unreadable, as the task's rule
        else:
            text_scored = text
        ti += m.usage.input_tokens
        to += m.usage.output_tokens
        rows.append({"i": i, "type": it["type"], "stop": m.stop_reason, "in": m.usage.input_tokens,
                     "out": m.usage.output_tokens, "answer": text, **score.counts(it["text"], spans, text_scored)})
    rows.sort(key=lambda x: x["i"])
    (OUT / f"{tag}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
    p, rr, f = score.micro(rows)
    pi, po = PRICE[meta["model"]]
    cost = (ti * pi + to * po) / 1e6
    summ = {"tag": tag, "model": meta["model"], "n": len(rows), "precision": p, "recall": rr, "f1": f,
            "in_tokens": ti, "out_tokens": to, "cost_list_usd": cost, "cost_batch_usd": cost / 2,
            "errors": sum(1 for x in rows if x.get("error")), "cutoff": sum(1 for x in rows if x.get("stop") == "max_tokens"),
            "unreadable": sum(1 for x in rows if x["verdict"] == "unreadable")}
    (OUT / f"{tag}.summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ))


if __name__ == "__main__":
    if sys.argv[1] == "submit":
        n = int(sys.argv[sys.argv.index("--subset") + 1]) if "--subset" in sys.argv else None
        submit(sys.argv[2], sys.argv[3], n)
    else:
        collect(sys.argv[2])
