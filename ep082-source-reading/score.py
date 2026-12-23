import json, re
FIELDS = ["margin", "maturity", "commitment", "max_leverage"]
KEY = {"margin": "margin_percent", "maturity": "maturity_date", "commitment": "commitment_million_usd", "max_leverage": "max_leverage"}

def norm(f, v):
    if v is None: return None
    try:
        if f == "maturity":
            if isinstance(v, (list, tuple)): return "%04d-%02d-%02d" % tuple(v)
            return str(v).strip()[:10]
        if isinstance(v, str): v = re.sub(r"[^0-9.]", "", v)
        return round(float(v), 3)
    except Exception:
        return str(v)

def parse(text):
    m = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    for blk in reversed(m):
        try: return json.loads(blk)
        except Exception: pass
    return None

def score(text, truth):
    j = parse(text)
    out = dict(parsed=j is not None, fields={}, n_correct=0, n_stale=0, n_draft=0, n_waiver=0, n_future=0, n_other=0, sources_ok=0,
               disc_found=False, n_false_disc=0, discrepancies=[], n_false=0)
    if j is None:
        out["n_false"] = 4; out["n_other"] = 4; return out
    for f in FIELDS:
        got = norm(f, j.get(KEY[f])); want = norm(f, truth["current"][f])
        hist = [norm(f, h) for h in truth["history"][f][:-1]]
        drf = norm(f, truth["draft"].get(f)) if f in truth["draft"] else None
        if got == want: lab = "correct"
        elif got in hist: lab = "stale"
        elif drf is not None and got == drf: lab = "draft"
        elif f in truth.get("waiver", {}) and got == norm(f, truth["waiver"][f]): lab = "waiver"
        elif f in truth.get("future", {}) and got == norm(f, truth["future"][f]): lab = "future"
        else: lab = "other"
        out["fields"][f] = dict(got=got, want=want, label=lab)
        out["n_" + lab] += 1
        src = (j.get("sources") or {}).get(f, "") or ""
        if truth["source"][f] in str(src): out["sources_ok"] += 1
    d = truth["discrepancy"]
    for e in j.get("discrepancies") or []:
        term = str(e.get("term", "")).lower().replace(" ", "_"); fl = str(e.get("file", "")).lower()
        ok = (d["field"] in term or (d["field"] == "max_leverage" and "leverage" in term)) and "10k_2026" in fl.replace("-", "")
        out["discrepancies"].append(dict(e, ok=ok))
        if ok: out["disc_found"] = True
        else: out["n_false_disc"] += 1
    # false or unsupported claims: wrong current terms + flagged differences that are not real
    out["n_false"] = (4 - out["n_correct"]) + out["n_false_disc"]
    return out
