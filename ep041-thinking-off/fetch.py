"""Fetch 3 public classification test sets from the HF datasets-server and sample 100 items each (seed 41).
banking77 test (77 intents), SST-2 validation (2 labels), ANLI round-3 test (3 labels)."""
import json, random, time, urllib.request
from pathlib import Path

OUT = Path(__file__).parent / "data"
SETS = {
    "banking77": ("PolyAI/banking77", "default", "test"),
    "sst2": ("stanfordnlp/sst2", "default", "validation"),
    "anli": ("facebook/anli", "plain_text", "test_r3"),
}


def get(url):
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(url, timeout=60))
        except Exception as e:
            print("retry", e); time.sleep(3 * (i + 1))
    raise SystemExit("fetch failed " + url)


for name, (ds, cfg, split) in SETS.items():
    base = f"https://datasets-server.huggingface.co/rows?dataset={ds}&config={cfg}&split={split}"
    first = get(base + "&offset=0&length=100")
    labels = next(f for f in first["features"] if f["name"] == "label")["type"]["names"]
    total = first["num_rows_total"]
    rows = [r["row"] for r in first["rows"]]
    for off in range(100, total, 100):
        rows += [r["row"] for r in get(base + f"&offset={off}&length=100")["rows"]]
    rnd = random.Random(41)
    sample = rnd.sample(range(len(rows)), 100)
    with open(OUT / f"{name}.jsonl", "w") as f:
        for i in sample:
            r = rows[i]
            item = {"set": name, "id": f"{name}-{i}", "gold": labels[r["label"]]}
            if name == "anli":
                item["text"] = f"Premise: {r['premise']}\nHypothesis: {r['hypothesis']}"
            else:
                item["text"] = r.get("text") or r.get("sentence")
            f.write(json.dumps(item) + "\n")
    json.dump(labels, open(OUT / f"{name}_labels.json", "w"))
    print(name, ds, split, "rows", len(rows), "labels", len(labels))
