"""usage: python chain.py <model> <arm: rewrite|tool> <rep> [rounds]
One 100-round edit chain: every round sends Claude's latest file back with the next change. Appends results.jsonl."""
import json, os, sys, time, re
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
C = anthropic.Anthropic(max_retries=8)
from poster import flatten
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}
SHORT = {"claude-haiku-5-5": "h55", "claude-sonnet-5-6": "s56", "claude-opus-5-6": "o56"}
HERE = os.path.dirname(os.path.abspath(__file__))
EDITS = os.environ.get("EDITS", "edits.json")
D = json.load(open(os.path.join(HERE, EDITS)))
SYS_RW = "You edit an SVG poster file for a cafe. Apply exactly the requested change and change nothing else. Reply with the complete updated file in a single ```svg code block and nothing else."
SYS_TOOL = "You edit an SVG poster file for a cafe. Apply exactly the requested change and change nothing else, using the str_replace tool (old_str must match the file exactly and appear once). When the change is made, reply DONE."
TOOL = dict(name="str_replace", description="Replace one exact, unique occurrence of old_str in poster.svg with new_str.",
            input_schema=dict(type="object", properties=dict(old_str=dict(type="string"), new_str=dict(type="string")), required=["old_str", "new_str"]))

PX = "px" in EDITS
if PX:
    SYS_RW = ("You edit a 32x32 pixel-art picture stored as text: 32 lines of 32 characters, one character per pixel "
              "(. background, W white, B brown, C cream, R red, Y yellow, G green, K black). Rows and columns are numbered from 1, top-left. "
              "Apply exactly the requested change and change nothing else. Reply with the complete updated picture in a single ``` code block and nothing else.")
    SYS_TOOL = ("You edit a 32x32 pixel-art picture stored as text: 32 lines of 32 characters, one character per pixel "
                "(. background, W white, B brown, C cream, R red, Y yellow, G green, K black). Rows and columns are numbered from 1, top-left. "
                "Apply exactly the requested change and change nothing else, using the str_replace tool (old_str must match the file exactly and appear once). When the change is made, reply DONE.")
    TOOL["description"] = "Replace one exact, unique occurrence of old_str in picture.txt with new_str."

def call(**p):
    for i in range(8):
        try: return C.messages.create(**p)
        except Exception as e: print("retry", repr(e)[:200], flush=True); time.sleep(10 * (i + 1))
    raise SystemExit("api failed")

def user_msg(doc, ins):
    if PX: return f"Current picture.txt:\n```\n{doc}```\n\nChange: {ins}"
    return f"Current poster.svg:\n```svg\n{doc}```\n\nChange: {ins}"

def extract(text):
    if PX:
        m = re.search(r"```[a-z]*\s*\n(.*?)```", text, re.S)
        return (m.group(1).rstrip("\n") + "\n") if m else None
    m = re.search(r"```(?:svg|xml)?\s*\n(.*?)```", text, re.S) or re.search(r"(<svg\b.*</svg>)", text, re.S)
    new = m.group(1) if m else None
    if new is not None and not new.endswith("\n"): new += "\n"
    return new

def rewrite(model, doc, ins):
    r = call(model=model, max_tokens=8000, system=SYS_RW, messages=[{"role": "user", "content": user_msg(doc, ins)}], output_config={"effort": "low"})
    text = "".join(getattr(b, "text", "") for b in r.content)
    new = extract(text)
    return new, r.usage.input_tokens, r.usage.output_tokens, dict(calls=1, stop=r.stop_reason)

def tool(model, doc, ins):
    msgs = [{"role": "user", "content": user_msg(doc, ins)}]; inp = out = 0; ok = fail = 0
    for turn in range(4):
        r = call(model=model, max_tokens=4000, system=SYS_TOOL, tools=[TOOL], messages=msgs, output_config={"effort": "low"})
        inp += r.usage.input_tokens; out += r.usage.output_tokens
        uses = [b for b in r.content if b.type == "tool_use"]
        if not uses: break
        msgs.append({"role": "assistant", "content": r.content}); res = []
        for u in uses:
            o, n = u.input.get("old_str", ""), u.input.get("new_str", "")
            c = doc.count(o) if o else 0
            if c == 1: doc = doc.replace(o, n, 1); ok += 1; res.append({"type": "tool_result", "tool_use_id": u.id, "content": "OK"})
            else: fail += 1; res.append({"type": "tool_result", "tool_use_id": u.id, "content": f"Error: old_str found {c} times; must match exactly once.", "is_error": True})
        msgs.append({"role": "user", "content": res})
    return doc, inp, out, dict(calls=turn + 1, ok=ok, fail=fail)

def score_px(doc, exp, targets):
    a = doc.rstrip("\n").split("\n"); e = exp.rstrip("\n").split("\n")
    if len(a) != 32 or any(len(x) != 32 for x in a):
        return dict(parse_ok=False, err=f"shape {len(a)} rows, widths {sorted(set(len(x) for x in a))}")
    tg = set(map(tuple, targets))
    diffs = [(r, c) for r in range(32) for c in range(32) if a[r][c] != e[r][c]]
    missed = [d for d in diffs if d in tg]; coll = [d for d in diffs if d not in tg]
    return dict(parse_ok=True, byte_identical=doc.strip() == exp.strip(), edit_ok=not missed, n_collateral=len(coll), extra_elems=0,
                collateral=[f"r{r + 1}c{c + 1}: {e[r][c]} -> {a[r][c]}" for r, c in coll][:20])

def score(doc, exp, targets):
    if PX: return score_px(doc, exp, targets)
    a, ea = flatten(doc); e, _ = flatten(exp)
    if a is None: return dict(parse_ok=False, err=ea)
    tg = set(map(tuple, targets)); tids = {t[0] for t in tg}
    keys = set(a) | set(e)
    diffs = [k for k in keys if a.get(k) != e.get(k)]
    missed = [k for k in diffs if k in tg]
    coll = [k for k in diffs if k not in tg]
    return dict(parse_ok=True, byte_identical=doc.strip() == exp.strip(), edit_ok=not missed, n_collateral=len(coll), extra_elems=ea,
                collateral=[f"{i}.{k}: {e.get((i,k))!r} -> {a.get((i,k))!r}" for i, k in sorted(coll)][:20])

HIST = []
def chat(model, doc, ins):
    """One long conversation: the file is pasted once, then only the change requests; each reply is the full file."""
    if not HIST: HIST.append({"role": "user", "content": [{"type": "text", "text": user_msg(doc, ins)}]})
    else: HIST.append({"role": "user", "content": [{"type": "text", "text": f"Change: {ins}"}]})
    for m in HIST:
        for b in m["content"]: b.pop("cache_control", None)
    HIST[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
    r = call(model=model, max_tokens=8000, system=SYS_RW, messages=HIST, output_config={"effort": "low"})
    text = "".join(getattr(b, "text", "") for b in r.content)
    HIST.append({"role": "assistant", "content": [{"type": "text", "text": text}]})
    new = extract(text)
    u = r.usage; cr = getattr(u, "cache_read_input_tokens", 0) or 0; cw = getattr(u, "cache_creation_input_tokens", 0) or 0
    eff_in = u.input_tokens + 0.1 * cr + 1.25 * cw
    return new, eff_in, u.output_tokens, dict(calls=1, stop=r.stop_reason, ctx=u.input_tokens + cr + cw, cache_read=cr)

def main():
    model, arm, rep = sys.argv[1], sys.argv[2], int(sys.argv[3]); N = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl")); key0 = ("big:" if "big" in EDITS else "px:" if "px" in EDITS else "") + f"{SHORT[model]}|{arm}|{rep}"
    done = [json.loads(l) for l in open(out)] if os.path.exists(out) else []
    done = sorted([d for d in done if d["chain"] == key0], key=lambda d: d["round"])
    doc = done[-1]["doc"] if done else D["base"]; start = len(done)
    if arm == "chat" and start: raise SystemExit("chat chains cannot resume (history is in memory)")
    for r in range(start, N):
        ed = D["edits"][r]; exp = D["states"][r]; t0 = time.time()
        new, i, o, info = {"rewrite": rewrite, "tool": tool, "chat": chat}[arm](model, doc, ed["instruction"])
        s = score(new, exp, ed["targets"]) if new is not None else dict(parse_ok=False, err="no svg in reply")
        if s["parse_ok"]: doc = new  # broken output: the user would retry, so keep the last good file
        pin, pout = PRICE[model]
        rec = dict(chain=key0, model=SHORT[model], arm=arm, rep=rep, round=r + 1, kind=ed["kind"], instruction=ed["instruction"], **s, **info,
                   inp=round(i), out=o, cost=round((i * pin + o * pout) / 1e6, 6), secs=round(time.time() - t0, 1), doc=doc)
        with open(out, "a") as fh: fh.write(json.dumps(rec) + "\n")
        print(key0, r + 1, s.get("edit_ok"), s.get("n_collateral"), s.get("byte_identical"), flush=True)
if __name__ == "__main__": main()
