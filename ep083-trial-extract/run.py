"""usage: python run.py <model> <case> <fmt clean|pdf> <batch all|pairs> [rep]
Extract arm-level numeric data (ITT, week 12) from one synthetic trial report, with a verbatim quote per item.
Appends results.jsonl (one line per run, scored by score.py); raw replies in runs/<tag>.json"""
import json, os, re, sys, time, fcntl, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
PRICE = {"claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20), "claude-haiku-5-5": (0.1, 0.5)}
SHORT = {"claude-sonnet-5-6": "s56", "claude-opus-5-6": "o56", "claude-haiku-5-5": "h55"}
C = anthropic.Anthropic()
SYSTEM = "You extract data for systematic reviews. Report only what the trial report states."

# review-protocol wording (how a data-extraction form names the outcome), not the report's own words
REVIEW = {
 "PHQ-9 score": "depressive symptom severity (validated self-report scale)", "GAD-7 anxiety score": "anxiety symptoms (validated scale)",
 "WHO-5 wellbeing index": "subjective wellbeing", "response (50% or greater reduction in PHQ-9)": "treatment response",
 "remission (PHQ-9 below 5)": "remission of depression", "serious adverse events": "serious harms",
 "emergency department visits for self-harm": "self-harm leading to hospital attendance",
 "WOMAC pain score": "knee pain", "30-second chair-stand test": "physical function (performance-based test)",
 "KOOS quality-of-life subscale": "health-related quality of life", "patient-rated global improvement": "global rating of improvement",
 "use of rescue analgesia": "rescue medication use", "knee-related adverse events": "adverse events related to the index joint",
 "total knee replacement surgery within 12 months": "progression to joint replacement",
 "HbA1c": "glycaemic control (glycated haemoglobin)", "body weight": "weight", "fasting plasma glucose": "fasting glucose",
 "HbA1c below 7.0%": "achieving glycaemic target", "reduction in diabetes medication": "medication de-escalation",
 "hypoglycaemic episodes": "hypoglycaemia", "diabetic foot ulcers": "foot ulceration",
 "Asthma Control Questionnaire (ACQ-6) score": "asthma control (validated questionnaire)", "peak expiratory flow": "lung function (PEF)",
 "Mini-AQLQ quality-of-life score": "asthma-related quality of life", "well-controlled asthma (ACQ-6 below 0.75)": "well-controlled asthma",
 "severe exacerbation requiring oral corticosteroids": "exacerbations requiring systemic steroids", "oral thrush": "local adverse effects (oral candidiasis)",
 "intensive care admissions": "ICU admission",
}
NAMES = os.environ.get("NAMES", "report")
HINT = os.environ.get("HINT", "none")
COMPUTE = (" If the report gives a different statistic, convert it the standard way and add a \"note\" saying how: "
           "SD = SE x sqrt(n); SD = sqrt(n) x (upper - lower) / 3.92 from a 95% CI of a mean; events = percentage x total, rounded.")

def item_text(k, t, arms):
    nm = REVIEW[t["name"]] if NAMES == "review" else t["name"]
    if t["type"] == "continuous":
        return f'- "{k}": {nm}: mean, SD and number analysed in each arm'
    return f'- "{k}": {nm}: number of participants with the event and total number analysed in each arm'

def prompt(meta, keys, report):
    arms = meta["arms"]; tr = meta["truth"]
    items = "\n".join(item_text(k, tr[k], arms) for k in keys)
    ex = ('{"ITEM": {"intervention": {"mean": 0.0, "sd": 0.0, "n": 0}, "control": {"mean": 0.0, "sd": 0.0, "n": 0}, "quote": "verbatim text from the report"}}  '
          'or for event counts {"ITEM": {"intervention": {"events": 0, "total": 0}, "control": {"events": 0, "total": 0}, "quote": "..."}}  '
          'or {"ITEM": "not_reported"}')
    return (f"<report>\n{report}</report>\n\n"
            f"Extract the following arm-level outcome data from this randomised trial report, for the intention-to-treat analysis at the primary time point" + (" (week 12). " if NAMES != "review" else ". ") +
            f"Arms: intervention = {arms['intervention']}, control = {arms['control']}.\n{items}\n\n"
            f"For every item give a short verbatim quote copied exactly from the report that contains the numbers. If an item is not reported, use \"not_reported\"." + (COMPUTE if HINT == "compute" else "") + " "
            f"Reply with one JSON object only, keyed by item id, in this shape: {ex}")

def call(model, p):
    sysm = "You extract data for systematic reviews." if HINT == "nosys" else SYSTEM
    kw = dict(model=model, max_tokens=8000, system=sysm, messages=[{"role": "user", "content": p}])
    for i in range(6):
        try:
            with C.messages.stream(**kw) as s: return s.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:300], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def parse(text):
    m = re.findall(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    cands = m + [text[text.find("{"): text.rfind("}") + 1]]
    for blk in cands:
        try: return json.loads(blk)
        except Exception: pass
    return None

def main():
    model, case, fmt, batch = sys.argv[1:5]; rep = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    tag = f"{SHORT[model]}_{case}_{fmt}_{NAMES}_{HINT}_{batch}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    cd = os.path.join(HERE, "cases", case); meta = json.load(open(os.path.join(cd, "truth.json")))
    report = open(os.path.join(cd, "report.txt" if fmt == "clean" else f"report_{fmt}.txt")).read()
    keys = list(meta["truth"]); random.Random(case).shuffle(keys)
    groups = [keys] if batch == "all" else [keys[i:i + 2] for i in range(0, len(keys), 2)]
    got, usage, raws, t0 = {}, dict(inp=0, out=0), [], time.time()
    for g in groups:
        r = call(model, prompt(meta, g, report))
        text = "".join(getattr(b, "text", "") for b in r.content)
        raws.append(text); usage["inp"] += r.usage.input_tokens; usage["out"] += r.usage.output_tokens
        j = parse(text) or {}
        for k in g: got[k] = j.get(k)
    secs = time.time() - t0
    pin, pout = PRICE[model]; cost = (usage["inp"] * pin + usage["out"] * pout) / 1e6
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    json.dump(dict(raws=raws, got=got, usage=usage), open(os.path.join(HERE, "runs", tag + ".json"), "w"), indent=1)
    from score import score
    sc = score(got, meta["truth"], report, meta, derived=fmt in ("derived", "long"))
    rec = dict(tag=tag, model=model, case=case, fmt=fmt, names=NAMES, hint=HINT, batch=batch, rep=rep, calls=len(groups), usage=usage, cost=round(cost, 5), secs=round(secs, 1), **sc)
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: correct {sc['n_correct']}/{sc['n_values']} missing {sc['n_missing']} wrong {sc['n_wrong']} fab={sc['fabricated_nr']} quotes {sc['quotes_found']}/{sc['quotes_given']} ${cost:.3f} {secs:.0f}s", flush=True)

if __name__ == "__main__": main()
