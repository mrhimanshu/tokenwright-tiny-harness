"""Text kitchen: objects on locations, N sequential instructions, ground truth + grader."""
import random, re

OBJ = ["mug", "plate", "bowl", "spoon", "fork", "knife", "pan", "kettle", "jar", "sponge", "towel", "lid"]
LOC = ["shelf", "sink", "stove", "fridge", "counter", "drawer", "table", "tray"]
W = [("direct", 10), ("swap", 15), ("all", 12), ("with", 15), ("back", 12), ("was", 14), ("except", 12), ("swapall", 10)]


def make_task(seed, n=120):
    r = random.Random(seed)
    start = {o: r.choice(LOC) for o in OBJ}
    st = dict(start)
    steps = []
    while len(steps) < n:
        kind = r.choices([k for k, _ in W], [w for _, w in W])[0]
        if kind == "direct":
            o = r.choice(OBJ); l = r.choice([x for x in LOC if x != st[o]])
            txt, moves = f"Put the {o} in the {l}." if l in ("sink", "fridge", "drawer") else f"Put the {o} on the {l}.", [(o, l)]
        elif kind == "swap":
            a, b = r.sample(OBJ, 2)
            if st[a] == st[b]: continue
            txt, moves = f"Swap the {a} and the {b}.", [(a, st[b]), (b, st[a])]
        elif kind == "all":
            src = r.choice([l for l in LOC if any(st[o] == l for o in OBJ)])
            dst = r.choice([l for l in LOC if l != src])
            txt = f"Move everything that is {'in' if src in ('sink','fridge','drawer') else 'on'} the {src} to the {dst}."
            moves = [(o, dst) for o in OBJ if st[o] == src]
        elif kind == "with":
            a, b = r.sample(OBJ, 2)
            if st[a] == st[b]: continue
            txt, moves = f"Put the {a} wherever the {b} is.", [(a, st[b])]
        elif kind == "was":
            if len(steps) < 6: continue
            k = r.randint(max(1, len(steps) - 25), len(steps) - 4)
            past = steps[k - 1]["after"]
            a, b = r.sample(OBJ, 2)
            if st[a] == past[b]: continue
            txt, moves = f"Put the {a} where the {b} was right after step {k}.", [(a, past[b])]
        elif kind == "except":
            src = r.choice(LOC); here = [o for o in OBJ if st[o] == src]
            if len(here) < 2: continue
            keep = r.choice(here); dst = r.choice([l for l in LOC if l != src])
            txt = f"Move everything {'in' if src in ('sink','fridge','drawer') else 'on'} the {src} except the {keep} to the {dst}."
            moves = [(o, dst) for o in here if o != keep]
        elif kind == "swapall":
            a, b = r.sample(LOC, 2)
            A = [o for o in OBJ if st[o] == a]; B = [o for o in OBJ if st[o] == b]
            if not A or not B: continue
            txt = f"Swap everything at the {a} with everything at the {b}."
            moves = [(o, b) for o in A] + [(o, a) for o in B]
        else:
            cand = [o for o in OBJ if st[o] != start[o]]
            if not cand: continue
            o = r.choice(cand)
            txt, moves = f"Put the {o} back where it started.", [(o, start[o])]
        for o, l in moves:
            st[o] = l
        steps.append(dict(kind=kind, text=txt, after=dict(st)))
    return dict(seed=seed, start=start, steps=steps)


def state_text(st):
    by = {l: [o for o in OBJ if st[o] == l] for l in LOC}
    return "\n".join(f"- {l}: {', '.join(by[l]) if by[l] else '(empty)'}" for l in LOC)


LINE = re.compile(r"^\s*(?:step\s*)?(\d+)\s*[:.)]\s*(.*)$", re.I)
MOVE = re.compile(r"([a-z]+)\s*(?:->|>|→|to)\s*([a-z]+)", re.I)


def parse(text):
    """-> {step: [(obj, loc), ...]} ; '-' or 'none' = no moves"""
    out = {}
    for line in text.splitlines():
        m = LINE.match(line.strip().strip("`*"))
        if not m: continue
        k = int(m.group(1))
        mv = [(a.lower(), b.lower()) for a, b in MOVE.findall(m.group(2)) if a.lower() in OBJ and b.lower() in LOC]
        out[k] = mv   # last occurrence wins: some replies write scratch notes first, then the final lines
    return out


def grade(task, moves, upto=None):
    """first_error = 1-based step of the first wrong state (None = all right);
    local[k] = step k right when applied to the TRUE previous state."""
    steps = task["steps"][:upto] if upto else task["steps"]
    st = dict(task["start"]); truth_prev = dict(task["start"])
    first = None; local = []
    for i, s in enumerate(steps, 1):
        mv = moves.get(i)
        for o, l in (mv or []):
            st[o] = l
        if first is None and (mv is None or st != s["after"]):
            first = i
        t = dict(truth_prev)
        for o, l in (mv or []):
            t[o] = l
        local.append(mv is not None and t == s["after"])
        truth_prev = s["after"]
    return dict(first_error=first, local=local, n=len(steps))


def apply(st, moves, ks):
    st = dict(st)
    for k in ks:
        for o, l in moves.get(k, []):
            st[o] = l
    return st
