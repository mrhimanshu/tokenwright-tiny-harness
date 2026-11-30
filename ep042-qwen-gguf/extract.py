"""EP042 lab part 2: "structured data extraction" claim. 50 synthetic customer messages (seeded generator, ground truth known),
the model must return JSON {"name","order_id","amount","currency","date"} (date as YYYY-MM-DD, amount as a number).
Arms: q2_k, q4_k_m, q8_0 (llama-cpp-python, Qwen sampling defaults, seed per rep) and haiku (Claude Haiku 5.5, API defaults).
Scores: valid JSON (parses, has all 5 keys) and fields correct (out of 5). 3 reps.

usage: extract.py --arms q2_k,q4_k_m,q8_0,haiku [--n 50] [--reps 3] [--out extract_results.jsonl]
"""
import argparse, json, os, random, re, time
from pathlib import Path

HERE = Path(__file__).parent
QUANTS = {"q2_k": "qwen2.5-1.5b-instruct-q2_k.gguf", "q4_k_m": "qwen2.5-1.5b-instruct-q4_k_m.gguf",
          "q8_0": "qwen2.5-1.5b-instruct-q8_0.gguf"}
SYSTEM = ("Extract the order details from the customer's message. Reply with JSON only, no other text, exactly these keys:\n"
          '{"name": string, "order_id": string, "amount": number, "currency": string (3-letter code), "date": string (YYYY-MM-DD)}')
FIRST = ["Maria", "Tom", "Aisha", "Kenji", "Lucia", "Omar", "Priya", "Daniel", "Sofia", "Liam", "Chen", "Fatima", "Jonas", "Elena", "Ravi"]
LAST = ["Garcia", "Becker", "Khan", "Tanaka", "Rossi", "Haddad", "Sharma", "Okafor", "Novak", "Murphy", "Wei", "Diallo", "Larsen", "Petrova", "Iyer"]
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
CUR = [("EUR", "€", "euros"), ("USD", "$", "dollars"), ("GBP", "£", "pounds"), ("JPY", "¥", "yen")]
TEMPL = [
    "Hi, this is {name}. I was charged {amt_s} for order {oid} on {date_s} but the parcel never came. Can you check?",
    "Order {oid} ({amt_s}) placed {date_s}. Wrong size arrived. Please swap it. Thanks, {name}",
    "Hello support team, I'd like a refund for {oid}. Paid {amt_s} on {date_s}. Kind regards, {name}.",
    "{name} here. Quick one: on {date_s} I ordered something, ref {oid}, total was {amt_s}, and the box was damaged.",
    "Dear team, regarding my purchase from {date_s} (order number {oid}), I paid {amt_s} and was billed twice. {name}",
]


def ordinal(d):
    return f"{d}{'th' if 11 <= d % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(d % 10, 'th')}"


def make_items(n):
    rng = random.Random(4242)
    items = []
    for i in range(n):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        oid = f"{rng.choice(['A', 'B', 'K', 'R', 'TW'])}-{rng.randint(10000, 99999)}"
        code, sym, word = rng.choice(CUR)
        amt = rng.randint(5, 900) if code == "JPY" else round(rng.uniform(5, 400), 2)
        if code == "JPY":
            amt = rng.randint(800, 60000)
        y, m, d = rng.choice([2025, 2026]), rng.randint(1, 12), rng.randint(1, 28)
        fmt = rng.randint(0, 3)
        amt_txt = f"{amt:,}" if code == "JPY" else f"{amt:.2f}"
        amt_s = [f"{sym}{amt_txt}", f"{amt_txt} {code}", f"{amt_txt} {word}", f"{sym}{amt_txt}"][fmt]
        date_s = [f"{d} {MON[m-1]} {y}", f"{MON[m-1]} {ordinal(d)}, {y}", f"{y}-{m:02d}-{d:02d}", f"the {ordinal(d)} of {MON[m-1]} {y}"][rng.randint(0, 3)]
        text = rng.choice(TEMPL).format(name=name, oid=oid, amt_s=amt_s, date_s=date_s)
        items.append({"id": f"x{i:02d}", "text": text,
                      "gold": {"name": name, "order_id": oid, "amount": amt, "currency": code, "date": f"{y}-{m:02d}-{d:02d}"}})
    return items


def score(text, gold):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        j = json.loads(m.group(0)) if m else None
    except Exception:
        j = None
    if not isinstance(j, dict) or not all(k in j for k in gold):
        return False, 0, {}
    f = {}
    f["name"] = str(j["name"]).strip().lower() == gold["name"].lower()
    f["order_id"] = str(j["order_id"]).strip().upper() == gold["order_id"]
    try:
        f["amount"] = abs(float(str(j["amount"]).replace(",", "")) - float(gold["amount"])) < 0.005
    except Exception:
        f["amount"] = False
    f["currency"] = str(j["currency"]).strip().upper() == gold["currency"]
    f["date"] = str(j["date"]).strip() == gold["date"]
    return True, sum(f.values()), f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", default="q2_k,q4_k_m,q8_0,haiku")
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--out", default="extract_results.jsonl")
    a = ap.parse_args()
    items = make_items(a.n)
    json.dump(items, open(HERE / "data" / "extract_items.json", "w"), indent=1)
    arms = a.arms.split(",")
    llms, client = {}, None
    for q in arms:
        if q in QUANTS:
            from llama_cpp import Llama
            llms[q] = Llama(model_path=str(HERE / "models" / QUANTS[q]), n_ctx=2048, n_threads=4, verbose=False, seed=0)
        elif q == "haiku":
            import anthropic
            client = anthropic.Anthropic(api_key=open(os.path.expanduser("~/.config/anthropic/key")).read().strip(), max_retries=8)
    out = HERE / a.out
    done = set()
    if out.exists():
        done = {(r["arm"], r["id"], r["rep"]) for r in map(json.loads, open(out))}
    rng = random.Random(7)
    for rep in range(a.reps):
        for i, it in enumerate(items):
            order = arms[:]
            rng.shuffle(order)
            for arm in order:
                if (arm, it["id"], rep) in done:
                    continue
                t = time.time()
                cost = 0.0
                if arm == "haiku":
                    r = client.messages.create(model="claude-haiku-5-5", max_tokens=8000, system=SYSTEM,
                                               messages=[{"role": "user", "content": it["text"]}])
                    text = "".join(b.text for b in r.content if b.type == "text")
                    nin, nout = r.usage.input_tokens, r.usage.output_tokens
                    cost = (nin * 0.10 + nout * 0.50) / 1e6
                else:
                    r = llms[arm].create_chat_completion(
                        messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": it["text"]}],
                        max_tokens=160, temperature=0.7, top_p=0.8, top_k=20, repeat_penalty=1.05, seed=rep * 100000 + i)
                    text = r["choices"][0]["message"]["content"] or ""
                    nin, nout = r["usage"]["prompt_tokens"], r["usage"]["completion_tokens"]
                dt = time.time() - t
                valid, nf, fields = score(text, it["gold"])
                row = {"arm": arm, "id": it["id"], "rep": rep, "valid": valid, "fields_ok": nf, "fields": fields,
                       "all_ok": nf == 5, "raw": text[:300], "in": nin, "out": nout, "sec": round(dt, 3), "cost": cost, "ts": time.time()}
                with open(out, "a") as f:
                    f.write(json.dumps(row) + "\n")
    print("done")


if __name__ == "__main__":
    main()
