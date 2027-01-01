"""EP101 sudoku ladder: L1 ~36 clues (singles), L2 minimal but solvable by singles, L3 minimal and NOT solvable by singles (needs harder logic / search)."""
import random
def cands(g, i):
    r, c = divmod(i, 9); b = (r // 3) * 27 + (c // 3) * 3
    used = {g[r * 9 + k] for k in range(9)} | {g[k * 9 + c] for k in range(9)} | {g[b + (k // 3) * 9 + k % 3] for k in range(9)}
    return [d for d in range(1, 10) if d not in used]
def count(g, limit=2):
    g = list(g); n = 0
    def rec():
        nonlocal n
        best = None
        for i in range(81):
            if g[i] == 0:
                cs = cands(g, i)
                if not cs: return
                if best is None or len(cs) < len(best[1]): best = (i, cs)
                if len(cs) == 1: break
        if best is None: n += 1; return
        i, cs = best
        for d in cs:
            g[i] = d; rec(); g[i] = 0
            if n >= limit: return
    rec(); return n
def full(rng):
    g = [0] * 81
    def rec(i):
        if i == 81: return True
        cs = cands(g, i); rng.shuffle(cs)
        for d in cs:
            g[i] = d
            if rec(i + 1): return True
        g[i] = 0
        return False
    rec(0); return g
UNITS = [[r * 9 + c for c in range(9)] for r in range(9)] + [[r * 9 + c for r in range(9)] for c in range(9)] + \
        [[(br * 3 + r) * 9 + bc * 3 + c for r in range(3) for c in range(3)] for br in range(3) for bc in range(3)]
def singles(g):
    g = list(g); ch = True
    while ch:
        ch = False
        for i in range(81):
            if g[i] == 0:
                cs = cands(g, i)
                if len(cs) == 1: g[i] = cs[0]; ch = True
        for u in UNITS:
            for d in range(1, 10):
                if d in [g[i] for i in u]: continue
                spots = [i for i in u if g[i] == 0 and d in cands(g, i)]
                if len(spots) == 1: g[spots[0]] = d; ch = True
    return 0 not in g
def make(rng, level):
    while True:
        sol = full(rng); g = list(sol); order = list(range(81)); rng.shuffle(order)
        target = 36 if level == 1 else 0
        for i in order:
            if sum(1 for x in g if x) <= target: break
            keep = g[i]; g[i] = 0
            if count(g) != 1 or (level == 2 and not singles(g)): g[i] = keep
        s = singles(g)
        if level in (1, 2) and s: return g, sol
        if level == 3 and not s: return g, sol
def item(rng, level, idx):
    g, sol = make(rng, level)
    rows = "\n".join(" ".join(str(x) if x else "." for x in g[r * 9:r * 9 + 9]) for r in range(9))
    prompt = ("Solve this sudoku (dots are empty cells). Fill every empty cell so that each row, each column and each 3x3 box contains the digits 1-9 exactly once. "
              "It has exactly one solution. You have no code or tools.\n\n" + rows +
              "\n\nEnd your reply with the completed grid: 9 lines of 9 digits each (no spaces), as the last 9 lines.")
    return dict(id=f"sudoku{level}_{idx}", family="sudoku", level=level, size={1: "36 clues", 2: f"{sum(1 for x in g if x)} clues, singles", 3: f"{sum(1 for x in g if x)} clues, hard"}[level],
                prompt=prompt, answer="".join(map(str, sol)), clues=sum(1 for x in g if x))
if __name__ == "__main__":
    import json, sys, time
    rng = random.Random(1011); out = []
    for L in (1, 2, 3):
        for i in range(int(sys.argv[1])):
            t = time.time(); out.append(item(rng, L, i)); print(out[-1]["id"], out[-1]["clues"], round(time.time() - t, 1), flush=True)
    json.dump(out, open("sudoku_items.json", "w"), indent=1)
