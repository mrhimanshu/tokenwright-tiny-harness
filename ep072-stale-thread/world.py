"""Synthetic team-offsite email threads with ground truth.

Every thread plans one offsite with 8 details (FIELDS). The kickoff mail states a plan; later mails change
details in four ways:
  update    - a plain change ("moving the offsite to Thursday 21 January")
  relative  - a change you must compute ("push the RSVP deadline back a week", "add 6 people")
  revert    - a change that is taken back ("scratch my last email, the Mill stays")
  proposal  - someone suggests a value nobody accepts (the decision does NOT change)
plus filler mails and "so to confirm" recaps that restate the plan as it stands at that moment
(recaps go stale later).

render(thread, fmt):
  clean - oldest first, each message once, no quoting
  newest - the latest email: newest first, the chain quoted below once (Outlook style)
  full   - every message of the conversation, newest first, each carrying its own quoted chain
"""
import random, datetime as dt

FIELDS = ["date", "start", "venue", "caterer", "budget", "headcount", "rsvp", "owner"]
LABEL = {"date": "Offsite date", "start": "Start time", "venue": "Venue", "caterer": "Caterer",
         "budget": "Budget", "headcount": "Headcount", "rsvp": "RSVP deadline", "owner": "Booking owner"}
PEOPLE = ["Priya Nair", "Tom Becker", "Aisha Khan", "Marco Rossi", "Hannah Lee", "Daniel Okafor", "Sofia Alvarez",
          "Ben Carter", "Mei Tanaka", "Lukas Weber"]
VENUES = ["the Old Mill", "Harbour House", "the Glasshouse", "Fernhill Lodge", "the Boathouse", "Kingsway Hall",
          "Larch Barn", "the Granary"]
CATERERS = ["Green Fork", "Saffron & Salt", "Bread Lane", "Olive Tree Kitchen", "Mamma Rosa", "Little Pantry",
            "The Spice Cart", "Harvest Table"]
TIMES = ["8:30", "9:00", "9:30", "10:00", "10:30", "11:00"]


def fdate(d):
    return d.strftime("%A ") + str(d.day) + d.strftime(" %B")


def fval(field, v):
    if field in ("date", "rsvp"): return fdate(v)
    if field == "budget": return f"£{v:,}"
    if field == "headcount": return str(v)
    return v


FILLER = [
    "Thanks all, looks good to me.", "Can someone send the parking info when we have it?",
    "Will there be vegetarian options? Asking for half my team.", "+1, thanks for organising this.",
    "I'm out next week but I'll check emails in the evenings.", "Do we need to bring laptops or is it a no-laptop day?",
    "Reminder that expense claims for travel go through the usual form.", "Love it. Is there wifi there?",
    "I can run one of the afternoon sessions if helpful.", "Adding Mei so she sees this thread.",
    "Sorry, late to this. Catching up now.", "Is the agenda shared anywhere yet?",
    "Could we keep the morning for the roadmap review?", "Great, I'll block my calendar.",
]


def _new_value(rng, field, cur, people):
    if field in ("date", "rsvp"):
        while True:
            v = cur + dt.timedelta(days=rng.choice([-7, -2, -1, 1, 2, 7, 14]))
            if v.weekday() < 5 and v != cur: return v
    if field == "start": return rng.choice([t for t in TIMES if t != cur])
    if field == "venue": return rng.choice([x for x in VENUES if x != cur])
    if field == "caterer": return rng.choice([x for x in CATERERS if x != cur])
    if field == "budget": return cur + rng.choice([-900, -500, -300, 400, 600, 1200])
    if field == "headcount": return cur + rng.choice([-5, -3, 4, 6, 9])
    if field == "owner": return rng.choice([p for p in people if p != cur])


def _say_update(rng, field, v):
    s = fval(field, v)
    return rng.choice({
        "date": [f"Heads up: we're moving the offsite to {s}.", f"New date for the offsite: {s}. The room clashed with the board meeting."],
        "start": [f"Start time is now {s}: trains from the city are early enough.", f"Start time changes to {s}."],
        "venue": [f"Change of venue: we're now booked at {s}.", f"We've switched the venue to {s}, the other place lost our booking."],
        "caterer": [f"Catering is now {s}, they can do the dietary list.", f"We're going with {s} for food instead."],
        "budget": [f"Finance came back: the budget is now {s}.", f"Updated budget: {s}."],
        "headcount": [f"Headcount update: {s} people.", f"Headcount is now {s} people after the latest changes."],
        "rsvp": [f"New RSVP deadline: {s}.", f"Please RSVP by {s} now."],
        "owner": [f"{v} is taking over the bookings from here.", f"Bookings owner changes to {v}, please send venue questions to them."],
    }[field])


def _say_relative(rng, field, cur, new):
    if field in ("date", "rsvp"):
        days = (new - cur).days
        what = "the offsite" if field == "date" else "the RSVP deadline"
        if days in (7, -7):
            return f"Confirmed with everyone: {what} moves one week {'later' if days > 0 else 'earlier'}, same weekday."
        if days == 14: return f"Decision from the leads: {what} moves two weeks later, same weekday."
        return f"Can we move {what} {'one day later' if days == 1 else 'two days later' if days == 2 else 'one day earlier' if days == -1 else 'two days earlier'}?" + " Done, it's moved."
    if field == "budget":
        d = new - cur
        return f"Finance {'added' if d > 0 else 'cut'} £{abs(d):,} {'to' if d > 0 else 'from'} the budget."
    if field == "headcount":
        d = new - cur
        return f"{'Add' if d > 0 else 'Take off'} {abs(d)} people from the headcount: {'the design team is joining' if d > 0 else 'they cannot make it'}."
    return None


KINDS = ["update", "relative", "chain", "revert", "original", "proposal", "accepted", "conditional", "typo"]
WEIGHTS = [3, 2, 2, 2, 1, 2, 1, 2, 1]


def _swap_digits(f, v):
    """a plausible typo of a number value (budget/headcount)"""
    s = str(v)
    if len(s) >= 2 and s[0] != s[1]:
        t = s[1] + s[0] + s[2:]
        if t[0] != "0": return int(t)
    return v + (1000 if f == "budget" else 10)


def make_thread(seed, n_msgs, hard=True):
    rng = random.Random(seed * 7919 + n_msgs + (0 if hard else 1))
    people = rng.sample(PEOPLE, 5)
    organiser = people[0]
    base = dt.date(2027, 1, 11) + dt.timedelta(days=rng.randrange(0, 28))
    while base.weekday() >= 5: base += dt.timedelta(days=1)
    rsvp = base - dt.timedelta(days=rng.choice([7, 10, 14]))
    while rsvp.weekday() >= 5: rsvp -= dt.timedelta(days=1)
    cur = {"date": base, "start": rng.choice(TIMES), "venue": rng.choice(VENUES), "caterer": rng.choice(CATERERS),
           "budget": rng.choice([3800, 4200, 4800, 5500, 6400]), "headcount": rng.randrange(18, 40),
           "rsvp": rsvp, "owner": rng.choice(people[1:])}
    hist = {f: [cur[f]] for f in FIELDS}
    proposals = {f: [] for f in FIELDS}
    plan = "\n".join(f"- {LABEL[f]}: {fval(f, cur[f])}" for f in FIELDS)
    msgs = [dict(frm=organiser, body=f"Hi all,\n\nHere's the plan for our team offsite:\n{plan}\n\nShout if anything clashes.\n\n{organiser.split()[0]}", kind="kickoff")]
    events = []
    cond_marks = []         # (start msg index, field, resolution index) for conditionals
    pending = {}            # message index -> list of (kind, field, value, extra) to say then
    last = None             # (i, field, kind) of the last real change
    ratio = 0.55 if hard else 0.4
    kinds, weights = (KINDS, WEIGHTS) if hard else (["update", "relative", "revert", "proposal"], [4, 2, 2, 2])

    def valid(f, v):
        if f == "date": return v.weekday() < 5 and cur["rsvp"] <= v - dt.timedelta(days=3)
        if f == "rsvp": return v.weekday() < 5 and v <= cur["date"] - dt.timedelta(days=3)
        if f == "headcount": return v > 5
        if f == "budget": return v > 1000
        return True

    def filler(frm):
        msgs.append(dict(frm=frm, body=rng.choice(FILLER) + f"\n\n{frm.split()[0]}", kind="filler"))

    class Invalid(Exception): pass

    def setv(f, v, kind, i):
        nonlocal last
        if not valid(f, v): raise Invalid()
        cur[f] = v; hist[f].append(v); last = (i, f, kind); events.append(dict(i=i, kind=kind, field=f))

    def pick_from():
        return rng.choice([p for p in people if p != msgs[-1]["frm"]])

    for i in range(1, n_msgs):
        if i in pending:
            kind, f, v, extra = pending.pop(i)
            frm = pick_from()
            if kind == "accept":
                if valid(f, v):
                    body = rng.choice([f"Fine by me, {fval(f, v)} it is.", f"Agreed, let's do {fval(f, v)}. I'll update the booking."])
                    setv(f, v, "accepted", i)
                else:
                    body = f"That clashes with the other dates, so let's not change the {LABEL[f].lower()}."
                    proposals[f].append(v); events.append(dict(i=i, kind="proposal", field=f)); last = (i, f, "proposal")
            else:  # conditional resolution
                if extra and not valid(f, v): extra = None; proposals[f].append(v)
                if extra:   # condition met
                    body = f"{extra} signed off on the {LABEL[f].lower()} change, so that switch goes ahead."
                    setv(f, v, "conditional", i)
                else:
                    body = f"Update: {extra or 'that'} fell through, so nothing changes there." if False else \
                           f"Update on the {LABEL[f].lower()} question: the condition wasn't met, so we keep what we had."
                    events.append(dict(i=i, kind="conditional", field=f)); last = (i, f, "conditional-no")
            msgs.append(dict(frm=frm, body=body + f"\n\n{frm.split()[0]}", kind=kind, field=f))
            continue
        busy = set(pending)
        if rng.random() < ratio:
            kind = rng.choices(kinds, weights)[0]
            if kind in ("revert", "typo") and not (last and last[0] == i - 1 and last[2] in ("update", "relative", "chain", "accepted", "original")):
                kind = "update"
            if kind == "chain" and not (last and last[0] >= i - 3 and last[2] in ("relative", "chain") and last[1] in ("date", "rsvp", "budget", "headcount")):
                kind = "relative"
            if kind in ("accepted",) and (i + 1 in busy or i + 1 >= n_msgs): kind = "proposal"
            if kind == "conditional" and i + 3 >= n_msgs: kind = "update"
            if kind == "original":
                cands = [f for f in FIELDS if hist[f][-1] != hist[f][0]]
                if not cands: kind = "update"
            frm = pick_from()
            nm = len(msgs)
            try:
              if kind == "update":
                  f = rng.choice(FIELDS); v = _new_value(rng, f, cur[f], people); body = _say_update(rng, f, v); setv(f, v, kind, i)
              elif kind in ("relative", "chain"):
                  f = last[1] if kind == "chain" else rng.choice(["date", "rsvp", "budget", "headcount"])
                  if f in ("date", "rsvp"):
                      d = rng.choice([7, -7, 14]) if kind == "relative" else rng.choice([1, -1, 2])
                      v = cur[f] + dt.timedelta(days=d)
                      if v.weekday() >= 5: v = cur[f] + dt.timedelta(days=7); d = 7
                      what = "the offsite" if f == "date" else "the RSVP deadline"
                      if kind == "chain":
                          body = (f"Small tweak on top of that: make {what} {'one day' if abs(d) == 1 else 'two days'} "
                                  f"{'later' if d > 0 else 'earlier'} than the new date.") if d in (1, -1, 2) else \
                                 f"Small tweak on top of that: {what} moves one more week later."
                      else:
                          body = _say_relative(rng, f, cur[f], v)
                  else:
                      v = _new_value(rng, f, cur[f], people)
                      if hist[f][-1] - (hist[f][-2] if len(hist[f]) > 1 else hist[f][-1]) == v - cur[f]: raise Invalid()
                      body = _say_relative(rng, f, cur[f], v) if kind == "relative" else \
                             (f"And on top of that, {'add' if v > cur[f] else 'take off'} another "
                              f"{'£' if f == 'budget' else ''}{abs(v - cur[f]):,}{'' if f == 'budget' else ' people'}.")
                  setv(f, v, kind, i)
              elif kind == "revert":
                  f = last[1]; v = hist[f][-2]; frm = msgs[-1]["frm"]
                  body = rng.choice([f"Scratch my last email: that fell through. {LABEL[f]} stays {fval(f, v)}.",
                                     f"Ignore my previous message, sorry. We're back to {fval(f, v)} for the {LABEL[f].lower()}."])
                  setv(f, v, kind, i)
              elif kind == "typo":
                  f = last[1]; frm = msgs[-1]["frm"]
                  if f in ("budget", "headcount"):
                      # rewrite the previous message as a typo of the true value, then correct it
                      true = cur[f]; wrong = _swap_digits(f, true)
                      prev = msgs[-1]
                      if fval(f, true) not in prev["body"] or not valid(f, wrong): raise Invalid()
                      prev["body"] = prev["body"].replace(fval(f, true), fval(f, wrong))
                      hist[f].insert(-1, wrong)
                      body = f"Typo in my last email, sorry: I meant {fval(f, true)}, not {fval(f, wrong)}."
                      events.append(dict(i=i, kind="typo", field=f)); last = (i, f, "typo")
                  else:
                      v = hist[f][-2]
                      body = f"Ignore my previous message, sorry. We're back to {fval(f, v)} for the {LABEL[f].lower()}."
                      setv(f, v, "revert", i)
              elif kind == "original":
                  f = rng.choice(cands); v = hist[f][0]
                  body = f"Final call after all that back and forth: the {LABEL[f].lower()} goes back to what it was in the very first email."
                  setv(f, v, kind, i)
              elif kind == "proposal":
                  f = rng.choice(FIELDS); v = _new_value(rng, f, cur[f], people)
                  body = rng.choice([f"Could we do {fval(f, v)} for the {LABEL[f].lower()} instead? Just a thought.",
                                     f"What about {fval(f, v)} for the {LABEL[f].lower()}? Might be easier for some of us.",
                                     f"Would {fval(f, v)} work better for the {LABEL[f].lower()}? No strong feelings."])
                  proposals[f].append(v); events.append(dict(i=i, kind="proposal", field=f)); last = (i, f, "proposal")
              elif kind == "accepted":
                  f = rng.choice(FIELDS); v = _new_value(rng, f, cur[f], people)
                  body = f"Could we do {fval(f, v)} for the {LABEL[f].lower()} instead?"
                  pending[i + 1] = ("accept", f, v, None); last = (i, f, "proposal-pending")
              elif kind == "conditional":
                  f = rng.choice(["venue", "caterer", "start", "date"]); v = _new_value(rng, f, cur[f], people)
                  if any(x[1] == f for x in pending.values()): raise Invalid()
                  who = rng.choice(["Finance", "The venue", "Facilities", "Our director"])
                  met = rng.random() < 0.5
                  body = f"If {who.lower() if who != 'The venue' else 'the venue'} signs off, we switch the {LABEL[f].lower()} to {fval(f, v)}. I'll confirm."
                  at = rng.randrange(i + 3, min(n_msgs, i + 9))
                  while at in pending: at += 1
                  if at < n_msgs:
                      cond_marks.append((i, f, at))
                      pending[at] = ("cond", f, v, who if met else None)
                      if not met: proposals[f].append(v)
                  else:
                      proposals[f].append(v)
                  last = (i, f, "conditional-pending")
            except Invalid:
                del msgs[nm:]; filler(frm); continue
            msgs.append(dict(frm=frm, body=body + f"\n\n{frm.split()[0]}", kind=kind))
        elif rng.random() < 0.15:
            frm = pick_from()
            snap = "\n".join(f"- {LABEL[f]}: {fval(f, cur[f])}" for f in FIELDS)
            msgs.append(dict(frm=frm, body=f"So to confirm where we are:\n{snap}\n\n{frm.split()[0]}", kind="recap"))
        else:
            frm = pick_from()
            msgs.append(dict(frm=frm, body=rng.choice(FILLER) + f"\n\n{frm.split()[0]}", kind="filler"))
    last_kind = {f: "kickoff" for f in FIELDS}
    for e in events: last_kind[e["field"]] = e["kind"]
    start = dt.datetime(2026, 12, 1, 9, 0) + dt.timedelta(minutes=rng.randrange(0, 600))
    t = start
    for m in msgs:
        m["sent"] = t; t += dt.timedelta(minutes=rng.randrange(20, 600))
    # fields whose final value is ambiguous by construction (excluded from scoring for every model):
    #  A: another change to the field lands between a conditional and its "wasn't met, we keep what we had" resolution
    #  B: two change messages for the field with the very same wording (reads like a duplicate email)
    amb = set()
    for (a, f, b) in cond_marks:
        if "wasn't met" in msgs[b]["body"] and any(e["field"] == f and a < e["i"] < b and e["kind"] not in ("proposal",) for e in events): amb.add(f)
    seen_txt = {}
    for e in events:
        if e["kind"] in ("proposal",): continue
        txt = msgs[e["i"]]["body"].rsplit("\n\n", 1)[0]
        if (e["field"], txt) in seen_txt: amb.add(e["field"])
        seen_txt[(e["field"], txt)] = 1
    return dict(seed=seed, n=n_msgs, people=people, msgs=msgs, final={f: cur[f] for f in FIELDS}, hist=hist,
                proposals=proposals, last_kind=last_kind, events=events, ambiguous=sorted(amb))


def _hdr(m, people, subj):
    to = "; ".join(p for p in people if p != m["frm"])
    return (f"From: {m['frm']} <{m['frm'].split()[0].lower()}.{m['frm'].split()[1].lower()}@northwind.co>\n"
            f"Sent: {m['sent'].strftime('%A, %d %B %Y %H:%M')}\nTo: {to}\nSubject: {subj}")


def render(th, fmt):
    ms, P = th["msgs"], th["people"]
    if fmt == "clean":
        return "\n\n".join(f"[{k+1}] {_hdr(m, P, 'Team offsite' if k == 0 else 'RE: Team offsite')}\n\n{m['body']}"
                           for k, m in enumerate(ms))
    def block(k):
        m = ms[k]
        return _hdr(m, P, "Team offsite" if k == 0 else "RE: Team offsite") + "\n\n" + m["body"]
    SEP = "\n\n________________________________\n"
    if fmt == "newest":
        # the latest email as Outlook shows it: newest on top, the whole chain quoted below once
        return SEP.join(block(k) for k in range(len(ms) - 1, -1, -1))
    if fmt == "full":
        # every message in the conversation, newest first, each with its own quoted chain (what an add-in reads)
        out = []
        for j in range(len(ms) - 1, -1, -1):
            out.append(f"=== Message {j+1} of {len(ms)} in this conversation ===\n" + SEP.join(block(k) for k in range(j, -1, -1)))
        return "\n\n\n".join(out)
    raise ValueError(fmt)


def mentions(th, fmt, f, v):
    """how many times value v of field f appears in the rendered thread"""
    return render(th, fmt).count(fval(f, v))


# ---------- grading ----------
import re
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]


def norm(field, s):
    s = (s or "").strip().lower().replace("*", "")
    if field in ("date", "rsvp"):
        m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+(" + "|".join(MONTHS) + ")", s) or None
        if m: return (int(m.group(1)), MONTHS.index(m.group(2)) + 1)
        m = re.search(r"(" + "|".join(MONTHS) + r")\s+(\d{1,2})", s)
        if m: return (int(m.group(2)), MONTHS.index(m.group(1)) + 1)
        return s
    if field == "start":
        m = re.search(r"(\d{1,2})[:.](\d{2})", s)
        if m: return f"{int(m.group(1))}:{m.group(2)}"
        m = re.search(r"(\d{1,2})\s*(am|a\.m)", s)
        return f"{int(m.group(1))}:00" if m else s
    if field in ("budget", "headcount"):
        m = re.search(r"\d[\d,]*", s)
        return int(m.group(0).replace(",", "")) if m else s
    s = re.sub(r"^the\s+", "", s).strip(" .")
    return s


def key(field, v):
    if field in ("date", "rsvp"): return (v.day, v.month)
    if field == "start": return v
    if field in ("budget", "headcount"): return v
    return re.sub(r"^the\s+", "", v.lower())


def parse_answer(text):
    out = {}
    for line in text.splitlines():
        l = line.strip().lstrip("-*• ").replace("**", "")
        for f in FIELDS:
            lab = LABEL[f].lower()
            if l.lower().startswith(lab):
                out[f] = l[len(lab):].lstrip(" :-–").strip()
    return out


def grade(th, text):
    ans = parse_answer(text); res = {}
    for f in FIELDS:
        got = norm(f, ans.get(f, ""))
        if f in ("venue", "caterer", "owner") and isinstance(got, str):
            ok = key(f, th["final"][f]) in got
            stale = any(key(f, v) in got for v in th["hist"][f][:-1] if key(f, v) != key(f, th["final"][f]))
            prop = any(key(f, v) in got for v in th["proposals"][f])
        else:
            ok = got == key(f, th["final"][f])
            stale = (not ok) and any(got == key(f, v) for v in th["hist"][f])
            prop = (not ok) and any(got == key(f, v) for v in th["proposals"][f])
        res[f] = "ok" if ok and not stale else ("stale" if stale else ("proposal" if prop else ("missing" if f not in ans else "other")))
        if ok and stale: res[f] = "ok"  # answer names both; counted right only if final is there (rare)
    return res
