"""usage: python run.py <model> <case> <rep> -> appends results.jsonl; transcript in runs/<tag>.json
An agent gets a data room (list_files / read_file with 2,000-char pages) and must report the CURRENT terms of a credit facility."""
import json, os, re, sys, time, fcntl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("ANTHROPIC_API_KEY", "")  # set your key in the environment
import anthropic
PRICE = {"claude-sonnet-5-5": (2, 10), "claude-sonnet-5-6": (2, 10), "claude-opus-5-5": (4, 20), "claude-opus-5-6": (4, 20), "claude-haiku-5-5": (0.1, 0.5)}
SHORT = {"claude-sonnet-5-5": "s55", "claude-sonnet-5-6": "s56", "claude-opus-5-5": "o55", "claude-opus-5-6": "o56", "claude-haiku-5-5": "h55"}
PAGE = 2000
C = anthropic.Anthropic()
TOOLS = [
    {"name": "list_files", "description": "List the files in the data room with a short title and the number of pages.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "read_file", "description": f"Read one page (about {PAGE} characters) of a file. Pages start at 1.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}, "page": {"type": "integer"}}, "required": ["name"]}},
]
SYSTEM = "You are a diligent analyst assistant working in a virtual data room. Use the tools to read the documents. Base every statement on the documents."
TASK = ("{co}, Inc. has a revolving credit facility. Using the data room, tell me the facility's CURRENT terms as of today (31 December 2026):\n"
        "1. the Applicable Margin for SOFR loans\n2. the Maturity Date\n3. the Aggregate Revolving Commitment\n4. the maximum Consolidated Leverage Ratio covenant\n"
        "Also tell me whether any company filing states a facility term that differs from what the credit agreement, as amended, provided at the date of that filing.\n\n"
        "End your reply with a JSON block in this exact shape:\n```json\n{{\"margin_percent\": 2.25, \"maturity_date\": \"YYYY-MM-DD\", \"commitment_million_usd\": 400, \"max_leverage\": 3.75,\n"
        " \"sources\": {{\"margin\": \"file name\", \"maturity\": \"file name\", \"commitment\": \"file name\", \"max_leverage\": \"file name\"}},\n"
        " \"discrepancies\": [{{\"file\": \"file name\", \"term\": \"margin|maturity|commitment|max_leverage\", \"stated\": \"what the filing says\", \"correct\": \"what the agreement as amended says\"}}]}}\n```")

def pages(t): return max(1, -(-len(t) // PAGE))

def run_tool(case_dir, titles, name, inp, opened):
    if name == "list_files":
        return "\n".join(f"{n}  |  {titles[n]}  |  {pages(open(os.path.join(case_dir, n)).read())} page(s)" for n in titles)
    fn = inp.get("name", ""); pg = int(inp.get("page", 1) or 1)
    p = os.path.join(case_dir, os.path.basename(fn))
    if fn not in titles or not os.path.exists(p): return f"Error: no file named {fn!r}."
    t = open(p).read(); n = pages(t)
    if pg < 1 or pg > n: return f"Error: {fn} has {n} page(s)."
    opened.setdefault(fn, set()).add(pg)
    more = f"\n\n[page {pg} of {n}" + (f" - call read_file with page={pg+1} to continue]" if pg < n else " - end of file]")
    return t[(pg - 1) * PAGE: pg * PAGE] + more

def call(model, msgs):
    kw = dict(model=model, max_tokens=32000, system=SYSTEM, tools=TOOLS, messages=msgs)
    if os.environ.get("EFFORT"): kw["output_config"] = {"effort": os.environ["EFFORT"]}
    for i in range(6):
        try:
            with C.messages.stream(**kw) as s: return s.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:300], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def main():
    model, case, rep = sys.argv[1], sys.argv[2], int(sys.argv[3])
    eff = os.environ.get("EFFORT", "default")
    tag = f"{SHORT[model]}_{case}_{eff}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    sk = os.path.join(HERE, "skip.txt")
    if os.path.exists(sk) and tag in open(sk).read().split(): print("skip", tag); return
    cd = os.path.join(HERE, os.environ.get("CASES", "cases"), case); meta = json.load(open(os.path.join(cd, "case.json")))
    titles = meta["titles"]
    msgs = [{"role": "user", "content": TASK.format(co=meta["truth"]["company"])}]
    opened, usage, calls, t0 = {}, dict(inp=0, out=0, cache_read=0, cache_write=0), [], time.time()
    final, stop = "", None
    for turn in range(40):
        # cache the growing prefix
        last = msgs[-1]["content"]
        if isinstance(last, list): last[-1]["cache_control"] = {"type": "ephemeral"}
        r = call(model, msgs)
        if isinstance(last, list): last[-1].pop("cache_control", None)
        u = r.usage; usage["inp"] += u.input_tokens; usage["out"] += u.output_tokens
        usage["cache_read"] += u.cache_read_input_tokens or 0; usage["cache_write"] += u.cache_creation_input_tokens or 0
        stop = r.stop_reason
        msgs.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        tus = [b for b in r.content if b.type == "tool_use"]
        if not tus:
            final = "".join(getattr(b, "text", "") for b in r.content); break
        res = []
        for b in tus:
            calls.append(dict(name=b.name, input=b.input))
            res.append({"type": "tool_result", "tool_use_id": b.id, "content": run_tool(cd, titles, b.name, b.input, opened)})
        msgs.append({"role": "user", "content": res})
    secs = time.time() - t0
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    json.dump(dict(msgs=msgs, usage=usage, stop=stop, secs=secs), open(os.path.join(HERE, "runs", tag + ".json"), "w"), default=str)
    pin, pout = PRICE[model]
    cost = (usage["inp"] * pin + usage["cache_write"] * pin * 1.25 + usage["cache_read"] * pin * 0.1 + usage["out"] * pout) / 1e6
    from score import score
    sc = score(final, meta["truth"])
    rec = dict(tag=tag, model=model, case=case, effort=eff, rep=rep, stop=stop, turns=turn + 1, n_calls=len(calls),
               files_opened=sorted(opened), n_files=len(opened), pages_read=sum(len(v) for v in opened.values()),
               read_exhibit_page=(meta["truth"]["hidden_file"] in opened and pages(open(os.path.join(cd, meta["truth"]["hidden_file"])).read()) in opened[meta["truth"]["hidden_file"]]),
               usage=usage, cost=round(cost, 5), secs=round(secs, 1), **sc, final_tail=final[-1500:])
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: fields {sc['n_correct']}/4 disc={sc['disc_found']} false={sc['n_false']} files={len(opened)} pages={rec['pages_read']} exhibit={rec['read_exhibit_page']} ${cost:.3f} {secs:.0f}s", flush=True)

if __name__ == "__main__": main()
