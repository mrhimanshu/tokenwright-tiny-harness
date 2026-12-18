import json, sys
from world import *
KW = {"date": ["offsite date", "the offsite", "moving the offsite", "offsite to"], "rsvp": ["rsvp"], "start": ["start"], "venue": ["venue", "booked at"],
      "caterer": ["caterer", "catering", "for food"], "budget": ["budget"], "headcount": ["headcount", "people"], "owner": ["booking", "bookings"]}
for l in open(sys.argv[1]):
    d = json.loads(l)
    if len(sys.argv) > 2 and d["fmt"] != sys.argv[2]: continue
    if d["n_ok"] == 8: continue
    t = make_thread(d["seed"], d["n"])
    for f, g in d["grade"].items():
        if g == "ok": continue
        print(f"## {d['model']} {d['fmt']} s{d['seed']} {f}: final={fval(f, t['final'][f])} got={parse_answer(d['reply']).get(f)} [{g}] last={t['last_kind'][f]}")
        prev = None
        for k, m in enumerate(t["msgs"]):
            b = m["body"].lower()
            if k == 0 or m["kind"] in ("recap", "filler"): continue
            if any(w in b for w in KW[f]) or m["kind"] in ("accept", "cond") or (prev and m["kind"] in ("revert", "typo", "chain", "original")):
                print(f"   {k+1:2d} [{m['kind']}] {m['body'].splitlines()[0]}")
            prev = m
