"""EP101: generate a difficulty ladder of verifiable puzzles -> items.json
families: zebra (logic grid, unique solution) 4x4 / 5x5 / 6x6; mult (exact n x n digit multiplication) 6 / 10 / 15 digits;
countdown (reach target with the given numbers, + - * /, each number at most once) 4 / 5 / 6 numbers, rare targets."""
import itertools, random, json, sys, os
from fractions import Fraction
HERE = os.path.dirname(os.path.abspath(__file__))
CATS = {"name": ["Ava", "Ben", "Cleo", "Dev", "Emi", "Finn", "Gus", "Hana", "Ivo", "Jade"],
        "drink": ["tea", "coffee", "milk", "juice", "water", "cocoa", "soda", "kefir", "lemonade", "cider"],
        "pet": ["cat", "dog", "fish", "bird", "horse", "snake", "rabbit", "turtle", "ferret", "parrot"],
        "color": ["red", "green", "blue", "yellow", "white", "black", "purple", "orange", "grey", "pink"],
        "job": ["baker", "pilot", "nurse", "coder", "chef", "farmer", "judge", "tailor", "plumber", "poet"],
        "sport": ["tennis", "golf", "chess", "rugby", "skiing", "boxing", "rowing", "judo", "surfing", "archery"],
        "car": ["Audi", "BMW", "Fiat", "Kia", "Mini", "Saab", "Seat", "Tesla", "Volvo", "Skoda"],
        "fruit": ["apple", "banana", "cherry", "grape", "kiwi", "lime", "mango", "peach", "pear", "plum"]}

def zebra_solve(n, cats, clues, limit=2):
    """backtracking over categories; sol[c][v] = house index. returns number of solutions up to limit"""
    perms = list(itertools.permutations(range(n)))
    order = cats; count = 0; sol = {}
    def ok(cl):
        t = cl[0]
        def pos(c, v): return sol[c][v] if c in sol else None
        if t == "pos": p = pos(cl[1], cl[2]); return p is None or p == cl[3]
        if t == "notpos": p = pos(cl[1], cl[2]); return p is None or p != cl[3]
        a = pos(cl[1], cl[2]); b = pos(cl[3], cl[4])
        if a is None or b is None: return True
        if t == "same": return a == b
        if t == "diff": return a != b
        if t == "leftof": return a + 1 == b
        if t == "next": return abs(a - b) == 1
        if t == "before": return a < b
        return True
    def rec(i):
        nonlocal count
        if count >= limit: return
        if i == len(order): count += 1; return
        c = order[i]
        for p in perms:
            sol[c] = {v: p[j] for j, v in enumerate(CATS[c][:n])}
            if all(ok(cl) for cl in clues): rec(i + 1)
            if count >= limit: break
        del sol[c]
    rec(0); return count

def zebra(n, m, rng):
    cats = list(CATS)[:m]
    truth = {c: dict(zip(CATS[c][:n], rng.sample(range(n), n))) for c in cats}
    def rand_clue():
        t = rng.choice(["same", "same", "same", "diff", "leftof", "next", "before", "pos", "notpos"])
        c1, c2 = rng.sample(cats, 2) if t in ("same", "diff") else (rng.choice(cats), rng.choice(cats))
        v1 = rng.choice(CATS[c1][:n]); v2 = rng.choice(CATS[c2][:n])
        a, b = truth[c1][v1], truth[c2][v2]
        if t in ("pos", "notpos"):
            k = a if t == "pos" else rng.choice([x for x in range(n) if x != a]); return (t, c1, v1, k)
        if (c1, v1) == (c2, v2): return None
        if t == "same" and a == b: return (t, c1, v1, c2, v2)
        if t == "diff" and a != b: return (t, c1, v1, c2, v2)
        if t == "leftof" and a + 1 == b: return (t, c1, v1, c2, v2)
        if t == "next" and abs(a - b) == 1: return (t, c1, v1, c2, v2)
        if t == "before" and a < b: return (t, c1, v1, c2, v2)
        return None
    clues = []
    from zsolve import solve
    V = {c: CATS[c][:n] for c in cats}
    while solve(n, cats, V, clues) > 1:
        c = None
        while c is None: c = rand_clue()
        if c not in clues: clues.append(c)
    rng.shuffle(clues)
    for c in list(clues):  # minimise
        trial = [x for x in clues if x != c]
        if solve(n, cats, V, trial) == 1: clues = trial
    return cats, truth, clues

def clue_text(cl):
    def d(c, v): return {"name": f"{v}", "drink": f"the person who drinks {v}", "pet": f"the {v} owner", "color": f"the person in the {v} house",
                         "job": f"the {v}", "sport": f"the person who plays {v}" if v in ("tennis", "golf", "chess", "rugby") else f"the person who does {v}",
                         "car": f"the {v} driver", "fruit": f"the person who eats {v}s" if v not in ("cherry", "peach") else ("the person who eats cherries" if v == "cherry" else "the person who eats peaches")}[c]
    t = cl[0]
    if t == "pos": return f"{d(cl[1], cl[2])[0].upper() + d(cl[1], cl[2])[1:]} lives in house {cl[3] + 1}."
    if t == "notpos": return f"{d(cl[1], cl[2])[0].upper() + d(cl[1], cl[2])[1:]} does not live in house {cl[3] + 1}."
    A = d(cl[1], cl[2]); A = A[0].upper() + A[1:]; B = d(cl[3], cl[4])
    return {"same": f"{A} is {B}.", "diff": f"{A} is not {B}.", "leftof": f"{A} lives directly left of {B}.",
            "next": f"{A} lives next to {B}.", "before": f"{A} lives somewhere to the left of {B}."}[t]

def zebra_item(n, m, rng, idx, level=0):
    cats, truth, clues = zebra(n, m, rng)
    vals = "\n".join(f"- {c}: {', '.join(CATS[c][:n])}" for c in cats)
    prompt = (f"Logic puzzle. {n} houses stand in a row, numbered 1 to {n} from left to right. Each house has exactly one value from each category:\n{vals}\n"
              "Every value is used exactly once. Clues:\n" + "\n".join(f"{i + 1}. {clue_text(c)}" for i, c in enumerate(clues)) +
              f"\n\n\"Left\" means a lower house number. The puzzle has exactly one solution. Solve it. "
              f"End your reply with the full solution as one JSON object on the last line, mapping each category to a list of its values in house order 1..{n}, "
              f"e.g. {{\"{cats[0]}\": [...], \"{cats[1]}\": [...]}}.")
    answer = {c: [v for v, _ in sorted(truth[c].items(), key=lambda kv: kv[1])] for c in cats}
    return dict(id=f"zebra{n}x{m}_{idx}", family="zebra", level=level, size=f"{n}x{m}", prompt=prompt, answer=answer, n_clues=len(clues))

def mult_item(d, rng, idx, level=0):
    a = rng.randint(10 ** (d - 1), 10 ** d - 1); b = rng.randint(10 ** (d - 1), 10 ** d - 1)
    prompt = (f"Compute the exact product {a} × {b}. Work it out carefully by hand; you have no calculator or code. "
              "End your reply with the final integer alone on the last line (digits only, no commas).")
    return dict(id=f"mult{d}_{idx}", family="mult", level=level, size=f"{d}x{d} digits", prompt=prompt, answer=str(a * b))

def reach(nums):
    """all values reachable -> count of distinct expression trees (approximate rarity)"""
    from collections import Counter
    memo = {}
    def f(ms):
        if ms in memo: return memo[ms]
        items = [nums[i] for i in range(len(nums)) if ms >> i & 1]
        out = Counter()
        if len(items) == 1: out[Fraction(items[0])] += 1; memo[ms] = out; return out
        sub = (ms - 1) & ms
        while sub:
            rest = ms ^ sub
            if sub < rest:
                A, B = f(sub), f(rest)
                for x, cx in A.items():
                    for y, cy in B.items():
                        k = cx * cy
                        out[x + y] += k; out[x * y] += k; out[x - y] += k; out[y - x] += k
                        if y: out[x / y] += k
                        if x: out[y / x] += k
            sub = (sub - 1) & ms
        memo[ms] = out; return out
    total = Counter()
    full = (1 << len(nums)) - 1
    for ms in range(1, full + 1):
        for v, c in f(ms).items(): total[v] += c
    return total

def countdown_item(k, rng, idx, level=0, lo=101, hi=999):
    while True:
        nums = sorted(rng.sample([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 25, 50, 75, 100], k))
        tot = reach(nums)
        cands = [int(v) for v, c in tot.items() if v.denominator == 1 and lo <= v <= hi]
        if not cands: continue
        rare = sorted(cands, key=lambda v: (tot[Fraction(v)], v))
        rare = [v for v in rare if tot[Fraction(v)] <= 4] or rare[:5]
        target = rng.choice(rare[:10])
        break
    prompt = (f"Numbers: {', '.join(map(str, nums))}. Target: {target}.\nUsing + - × ÷ and parentheses, combine some or all of the numbers to make exactly {target}. "
              "Each number may be used at most once. Fractions along the way are allowed as long as the final result is exactly the target. "
              "A solution is guaranteed to exist. End your reply with the expression alone on the last line, using only the numbers, + - * / and parentheses (e.g. (3+5)*7-2).")
    return dict(id=f"cd{k}_{lo}_{idx}", family="countdown", level=level, size=f"{k} numbers", prompt=prompt, answer=dict(nums=nums, target=target), n_ways=tot[Fraction(target)])

if __name__ == "__main__":
    per = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    if len(sys.argv) > 2:  # countdown-7 worker: gen.py per cd7 <seed> <idx>
        rng = random.Random(int(sys.argv[3])); it = countdown_item(7, rng, int(sys.argv[4]), 2, 1000, 9999)
        json.dump(it, open(os.path.join(HERE, f"cd7_{sys.argv[4]}.json"), "w")); print(it["id"], it["answer"], it["n_ways"]); sys.exit()
    rng = random.Random(101)
    items = []
    for L, (n, m) in enumerate(((5, 5), (7, 6), (9, 7), (10, 8)), 1):
        for i in range(per): items.append(zebra_item(n, m, rng, i, L)); print(items[-1]["id"], items[-1]["n_clues"], flush=True)
    for L, d in enumerate((15, 30, 50, 80), 1):
        for i in range(per): items.append(mult_item(d, rng, i, L))
    for i in range(per): items.append(countdown_item(6, rng, i, 1, 101, 999)); print(items[-1]["id"], items[-1]["answer"], items[-1]["n_ways"], flush=True)
    json.dump(items, open(os.path.join(HERE, "items_base.json"), "w"), indent=1)
    print(len(items), "items")
