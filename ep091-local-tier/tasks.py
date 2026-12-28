"""24 single-function Python tasks in three tiers (easy / medium / hard).
Each task: spec (shown to the model, includes 3 visible examples), ref (reference implementation),
gen(rng) -> random args for hidden differential tests, edge -> hand-written hidden edge cases.
Visible examples are the router's check ("does it pass the examples you gave it?").
Hidden tests = edge cases + 300 random inputs compared with the reference.
"""
import random, re, string, datetime, fnmatch
from fractions import Fraction

TASKS = {}

def task(name, tier, sig, doc, examples, edge, gen, raises=()):
    def deco(fn):
        ex = "\n".join(f"    {sig.split('(')[0]}({', '.join(map(repr, a))}) -> {r}" for a, r in examples)
        spec = f"Write a Python function:\n\ndef {sig}:\n\n{doc.strip()}\n\nExamples:\n{ex}\n"
        TASKS[name] = dict(name=name, tier=tier, sig=sig, fn=sig.split('(')[0], spec=spec, ref=fn,
                           examples=examples, edge=edge, gen=gen)
        return fn
    return deco

def _words(rng, n, alpha="abcde"):
    return ["".join(rng.choice(alpha) for _ in range(rng.randint(1, 6))) for _ in range(n)]

# ---------------- EASY ----------------
@task("palindrome", "easy", "is_palindrome(s: str) -> bool",
      """Return True if s reads the same forwards and backwards when you ignore case and every
character that is not a letter or a digit (use str.isalnum). The empty string is a palindrome.""",
      [(("A man, a plan, a canal: Panama",), True), (("race a car",), False), (("",), True)],
      [((".,!",),), (("Ab1 1bA",),), (("0P",),), (("ab",),), (("Éé",),)],
      lambda r: ("".join(r.choice("abAB12 ,.!") for _ in range(r.randint(0, 9))) if r.random() < .5 else
                 (lambda h: h + r.choice(["", "x", "1"]) + h[::-1])("".join(r.choice("abcAB1 ,") for _ in range(r.randint(0, 5)))),))
def palindrome(s):
    t = [c.lower() for c in s if c.isalnum()]
    return t == t[::-1]

@task("rle", "easy", "rle_encode(s: str) -> str",
      """Run-length encode s: each maximal run of the same character becomes the character followed by
the run length in decimal. Return "" for "".""",
      [(("aaab",), "'a3b1'"), (("abc",), "'a1b1c1'"), (("",), "''")],
      [(("a" * 12,),), (("1112",),), (("aabbaa",),), (("  x",),)],
      lambda r: ("".join(r.choice("ab1 ") * r.randint(1, 13) for _ in range(r.randint(0, 5))),))
def rle(s):
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]: j += 1
        out.append(f"{s[i]}{j - i}"); i = j
    return "".join(out)

@task("flatten", "easy", "flatten(x: list) -> list",
      """x is a list whose items are ints or (nested, any depth) lists. Return a flat list of all the ints
in left-to-right order.""",
      [(([1, [2, [3, 4]], 5],), "[1, 2, 3, 4, 5]"), (([],), "[]"), (([[[]], [1]],), "[1]")],
      [(([[[[[7]]]], 8],),), (([[], [], []],),), (([0, [0, [0]]],),)],
      lambda r: ((lambda g: g(g, 0))(lambda g, d: [r.randint(-5, 9) if (d > 3 or r.random() < .6) else g(g, d + 1) for _ in range(r.randint(0, 4))]),))
def flatten(x):
    out = []
    for v in x:
        if isinstance(v, list): out.extend(flatten(v))
        else: out.append(v)
    return out

@task("chunk", "easy", "chunk(items: list, n: int) -> list",
      """Split items into consecutive chunks of length n (the last chunk may be shorter). n >= 1.
Return a list of lists; [] for an empty input.""",
      [(([1, 2, 3, 4, 5], 2), "[[1, 2], [3, 4], [5]]"), (([], 3), "[]"), (([1, 2], 5), "[[1, 2]]")],
      [(([1, 2, 3], 1),), (([1, 2, 3], 3),), ((list(range(10)), 4),)],
      lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 12))], r.randint(1, 6)))
def chunk(items, n):
    return [items[i:i + n] for i in range(0, len(items), n)]

@task("roman_to_int", "easy", "roman_to_int(s: str) -> int",
      """Convert a valid Roman numeral (I V X L C D M, standard subtractive forms such as IV, IX, XL, XC,
CD, CM) between 1 and 3999 to an int.""",
      [(("III",), 3), (("MCMXCIV",), 1994), (("XL",), 40)],
      [(("MMMCMXCIX",),), (("CDXLIV",),), (("I",),)],
      lambda r: (_to_roman(r.randint(1, 3999)),))
def roman_to_int(s):
    v = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000); t = 0
    for i, c in enumerate(s):
        t += -v[c] if i + 1 < len(s) and v[s[i + 1]] > v[c] else v[c]
    return t

def _to_roman(n):
    out = ""
    for val, sym in [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= val: out += sym; n -= val
    return out

@task("second_largest", "easy", "second_largest(nums: list) -> int | None",
      """Return the second largest DISTINCT value in nums, or None if there are fewer than two distinct values.""",
      [(([3, 1, 4, 4],), 3), (([5, 5],), None), (([],), None)],
      [(([-1, -2],),), (([7],),), (([2, 2, 1, 1],),), (([0, -5, 0],),)],
      lambda r: ([r.randint(-4, 4) for _ in range(r.randint(0, 7))],))
def second_largest(nums):
    s = sorted(set(nums))
    return s[-2] if len(s) >= 2 else None

@task("caesar", "easy", "caesar(s: str, k: int) -> str",
      """Shift every ASCII letter in s by k places in the alphabet, wrapping around and keeping its case.
k may be negative or larger than 26. Every other character is unchanged.""",
      [(("abc", 1), "'bcd'"), (("Zz!", 1), "'Aa!'"), (("Hello", -27), "'Gdkkn'")],
      [(("xyz", 52),), (("Mixed 123", 13),), (("", 5),), (("é a", 1),)],
      lambda r: ("".join(r.choice(string.ascii_letters + " !1é") for _ in range(r.randint(0, 10))), r.randint(-80, 80)))
def caesar(s, k):
    out = []
    for c in s:
        if "a" <= c <= "z": out.append(chr((ord(c) - 97 + k) % 26 + 97))
        elif "A" <= c <= "Z": out.append(chr((ord(c) - 65 + k) % 26 + 65))
        else: out.append(c)
    return "".join(out)

@task("most_common_word", "easy", "most_common_word(text: str) -> str",
      """Words are maximal runs of ASCII letters (a-z, A-Z); compare them case-insensitively. Return the most
frequent word in lowercase. If several words tie, return the one that comes first alphabetically.
Return "" if there are no words.""",
      [(("The cat and the hat.",), "'the'"), (("b a B A c",), "'a'"), (("123 !!",), "''")],
      [(("don't Don T t",),), (("x",),), (("Zeta zeta ALPHA alpha",),)],
      lambda r: (" ".join(r.choice(["a", "A", "b", "B", "c", "it's", "1", "-", "ab", "aB"]) for _ in range(r.randint(0, 10))),))
def most_common_word(text):
    from collections import Counter
    c = Counter(w.lower() for w in re.findall(r"[A-Za-z]+", text))
    if not c: return ""
    m = max(c.values())
    return min(w for w, v in c.items() if v == m)

# ---------------- MEDIUM ----------------
@task("merge_intervals", "medium", "merge_intervals(intervals: list) -> list",
      """intervals is a list of [start, end] pairs of ints with start <= end, in any order. Merge every pair of
intervals that overlap or touch (e.g. [1, 3] and [3, 5]) and return the merged intervals as a list of
[start, end] lists sorted by start.""",
      [(([[1, 3], [2, 6], [8, 10]],), "[[1, 6], [8, 10]]"), (([[5, 7], [1, 5]],), "[[1, 7]]"), (([],), "[]")],
      [(([[1, 4], [2, 3]],),), (([[0, 0], [0, 0]],),), (([[1, 2], [3, 4]],),), (([[-5, -1], [-1, 0]],),)],
      lambda r: ([sorted([r.randint(-6, 12), r.randint(-6, 12)]) for _ in range(r.randint(0, 6))],))
def merge_intervals(intervals):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out

@task("int_to_roman", "medium", "int_to_roman(n: int) -> str",
      """Convert 1 <= n <= 3999 to a Roman numeral using the standard subtractive forms (IV, IX, XL, XC, CD, CM).""",
      [((4,), "'IV'"), ((1994,), "'MCMXCIV'"), ((3999,), "'MMMCMXCIX'")],
      [((1,),), ((49,),), ((444,),), ((2000,),)],
      lambda r: (r.randint(1, 3999),))
def int_to_roman(n):
    return _to_roman(n)

@task("parse_duration", "medium", "parse_duration(s: str) -> int",
      """Parse a duration such as "1h30m" into seconds. The format is one or more parts, each a non-empty run of
decimal digits followed by a unit: d (86400 s), h (3600), m (60), s (1). Units must appear in the order
d, h, m, s and each at most once. No spaces, signs or other characters are allowed. Raise ValueError
for anything else (including the empty string).""",
      [(("1h30m",), 5400), (("2d5s",), 172805), (("90s",), 90)],
      [(("0s",),), (("m",),), (("1m1h",),), (("1h1h",),), (("",),), (("1H",),), ((" 1h",),), (("1.5h",),), (("10",),), (("-1s",),), (("007m",),), (("1d2h3m4s",),)],
      lambda r: ("".join(f"{r.randint(0, 120)}{u}" for u in sorted(r.sample("dhms", r.randint(1, 4)), key="dhms".index)) if r.random() < .6 else
                 "".join(r.choice(["1", "2", "0", "d", "h", "m", "s", "x", " ", ""]) for _ in range(r.randint(0, 6))),))
def parse_duration(s):
    m = re.fullmatch(r"(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", s)
    if not s or not m: raise ValueError(s)
    d, h, mi, se = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se

@task("version_compare", "medium", "version_compare(a: str, b: str) -> int",
      """Compare two version strings made of non-negative integers separated by dots ("1.2.10"). Compare part by
part numerically; a missing part counts as 0, so "1.2" == "1.2.0". Return -1 if a < b, 0 if equal, 1 if a > b.""",
      [(("1.2.10", "1.2.9"), 1), (("1.0", "1"), 0), (("0.9", "0.10"), -1)],
      [(("1.0.0.0", "1"),), (("01.2", "1.2"),), (("2", "10"),), (("1.0.1", "1"),)],
      lambda r: (".".join(str(r.choice([0, 0, 1, 2, 9, 10, 11])) for _ in range(r.randint(1, 4))), ".".join(str(r.choice([0, 0, 1, 2, 9, 10, 11])) for _ in range(r.randint(1, 4)))))
def version_compare(a, b):
    x, y = [int(p) for p in a.split(".")], [int(p) for p in b.split(".")]
    n = max(len(x), len(y)); x += [0] * (n - len(x)); y += [0] * (n - len(y))
    return (x > y) - (x < y)

@task("wrap_text", "medium", "wrap_text(text: str, width: int) -> list",
      """Greedy word wrap. Words are the results of text.split(). Fill each line with as many words as fit
(joined by single spaces) without exceeding width characters. A word longer than width goes on a line by
itself, unbroken. Return the list of lines ([] if there are no words). width >= 1.""",
      [(("the quick brown fox", 10), "['the quick', 'brown fox']"), (("a verylongword b", 4), "['a', 'verylongword', 'b']"), (("   ", 5), "[]")],
      [(("aaa bbb", 7),), (("aaa bbb", 6),), (("x", 1),), (("a\tb\nc", 3),)],
      lambda r: (" ".join(_words(r, r.randint(0, 9), "abcdefgh")) + r.choice(["", " ", "  x"]), r.randint(1, 12)))
def wrap_text(text, width):
    lines, cur = [], ""
    for w in text.split():
        if not cur: cur = w
        elif len(cur) + 1 + len(w) <= width: cur += " " + w
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

@task("spiral", "medium", "spiral_order(matrix: list) -> list",
      """matrix is a rectangular list of lists (possibly empty, or with empty rows). Return its elements in clockwise
spiral order starting at the top-left corner.""",
      [(([[1, 2, 3], [4, 5, 6], [7, 8, 9]],), "[1, 2, 3, 6, 9, 8, 7, 4, 5]"), (([[1, 2], [3, 4], [5, 6]],), "[1, 2, 4, 6, 5, 3]"), (([],), "[]")],
      [(([[1, 2, 3, 4]],),), (([[1], [2], [3]],),), (([[], []],),), (([[1, 2, 3], [4, 5, 6]],),)],
      lambda r: ((lambda R, C: [[r.randint(0, 9) for _ in range(C)] for _ in range(R)])(r.randint(0, 5), r.randint(0, 5)),))
def spiral(matrix):
    if not matrix or not matrix[0]: return []
    top, bot, left, right, out = 0, len(matrix) - 1, 0, len(matrix[0]) - 1, []
    while top <= bot and left <= right:
        out += [matrix[top][j] for j in range(left, right + 1)]
        out += [matrix[i][right] for i in range(top + 1, bot + 1)]
        if top < bot: out += [matrix[bot][j] for j in range(right - 1, left - 1, -1)]
        if left < right: out += [matrix[i][left] for i in range(bot - 1, top, -1)]
        top, bot, left, right = top + 1, bot - 1, left + 1, right - 1
    return out

@task("eval_rpn", "medium", "eval_rpn(tokens: list) -> int",
      """Evaluate an expression in reverse Polish notation. tokens are ints written as strings (possibly negative,
e.g. "-3") and the operators + - * /. Division truncates toward zero (like C, not like Python's //).
The input is always valid and never divides by zero.""",
      [((["2", "1", "+", "3", "*"],), 9), ((["4", "13", "5", "/", "+"],), 6), ((["-7", "2", "/"],), -3)],
      [((["5"],),), ((["7", "-2", "/"],),), ((["-3", "-4", "*"],),), ((["1", "2", "-"],),)],
      lambda r: (_rpn(r),))
def eval_rpn(tokens):
    st = []
    for t in tokens:
        if t in "+-*/" and len(t) == 1:
            b, a = st.pop(), st.pop()
            st.append(a + b if t == "+" else a - b if t == "-" else a * b if t == "*" else int(a / b) if abs(a) < 2**52 else _tdiv(a, b))
        else: st.append(int(t))
    return st[0]

def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q

def _rpn(r):
    while True:
        toks, depth = [], 0
        for _ in range(r.randint(1, 6)):
            toks.append(str(r.randint(-9, 9))); depth += 1
            while depth >= 2 and r.random() < .5:
                toks.append(r.choice("+-*/")); depth -= 1
        while depth >= 2: toks.append(r.choice("+-*/")); depth -= 1
        try:
            st = []
            for t in toks:
                if t in "+-*/":
                    b, a = st.pop(), st.pop()
                    if t == "/" and b == 0: raise ZeroDivisionError
                    st.append(a + b if t == "+" else a - b if t == "-" else a * b if t == "*" else _tdiv(a, b))
                else: st.append(int(t))
            return toks
        except ZeroDivisionError:
            continue

@task("group_anagrams", "medium", "group_anagrams(words: list) -> list",
      """Group words that are anagrams of each other (same letters, same counts; case-sensitive). Each group is a
sorted list; return the groups sorted by their first word. Duplicates stay (["a", "a"] is one group of two).""",
      [((["eat", "tea", "tan", "ate", "nat", "bat"],), "[['ate', 'eat', 'tea'], ['bat'], ['nat', 'tan']]"), (([],), "[]"), ((["a", "a"],), "[['a', 'a']]")],
      [((["ab", "ba", "Ab"],),), ((["", ""],),), ((["abc"],),)],
      lambda r: (_words(r, r.randint(0, 8), "abc"),))
def group_anagrams(words):
    g = {}
    for w in words: g.setdefault("".join(sorted(w)), []).append(w)
    return sorted(sorted(v) for v in g.values())

# ---------------- HARD ----------------
@task("eval_expr", "hard", "eval_expr(s: str) -> Fraction",
      """Evaluate an arithmetic expression exactly and return a fractions.Fraction. The expression has non-negative
integer literals, + - * /, parentheses, unary minus (e.g. "-(2+3)", "2*-3", "--4") and arbitrary spaces.
* and / bind tighter than + and -; operators of equal precedence are left-associative ("8/4/2" == 1).
Division is exact (Fraction). Raise ZeroDivisionError when dividing by zero. Do not use eval().""",
      [(("1 + 2 * 3",), "Fraction(7, 1)"), (("(1+2)/4",), "Fraction(3, 4)"), (("2*-3",), "Fraction(-6, 1)")],
      [(("8/4/2",),), (("10-4-3",),), (("--4",),), (("-(2+3)*2",),), (("  7  ",),), (("2-(-3)",),), (("1/3+1/6",),), (("-2*-2",),)],
      lambda r: (_expr(r, 0),))
def eval_expr(s):
    toks = re.findall(r"\d+|[-+*/()]", s); pos = [0]
    def peek(): return toks[pos[0]] if pos[0] < len(toks) else None
    def take(): pos[0] += 1; return toks[pos[0] - 1]
    def expr():
        v = term()
        while peek() in ("+", "-"):
            v = v + term() if take() == "+" else v - term()
        return v
    def term():
        v = unary()
        while peek() in ("*", "/"):
            if take() == "*": v = v * unary()
            else:
                d = unary()
                if d == 0: raise ZeroDivisionError
                v = v / d
        return v
    def unary():
        if peek() == "-": take(); return -unary()
        if peek() == "(":
            take(); v = expr(); take(); return v
        return Fraction(int(take()))
    return expr()

def _expr(r, d):
    k = r.random()
    if d > 2 or k < .3: return str(r.randint(0, 12))
    if k < .4: return "-" + _expr(r, d + 1)
    if k < .5: return "(" + _expr(r, d + 1) + ")"
    sp = r.choice(["", " "])
    return _expr(r, d + 1) + sp + r.choice("+-*/") + sp + _expr(r, d + 1)

@task("business_days", "hard", "add_business_days(start: str, n: int, holidays: list) -> str",
      """start is an ISO date "YYYY-MM-DD". Business days are Monday-Friday that are not in holidays (a list of
ISO date strings). Return the ISO date that is n business days after start (n may be negative: before
start; n == 0: return start itself if it is a business day, otherwise the next business day after it).
start itself does not count as one of the n days, and start need not be a business day.""",
      [(("2026-12-24", 1, ["2026-12-25"]), "'2026-12-28'"), (("2026-12-26", 0, []), "'2026-12-28'"), (("2026-01-05", -1, []), "'2026-01-02'")],
      [(("2026-12-27", -1, []),), (("2026-12-31", 2, ["2027-01-01"]),), (("2026-12-25", 0, ["2026-12-25"]),), (("2024-02-28", 1, ["2024-02-29"]),), (("2026-03-02", -5, ["2026-02-27"]),)],
      lambda r: ((datetime.date(2026, 1, 1) + datetime.timedelta(days=r.randint(0, 400))).isoformat(), r.randint(-12, 12),
                 [(datetime.date(2026, 1, 1) + datetime.timedelta(days=r.randint(0, 420))).isoformat() for _ in range(r.randint(0, 40))]))
def business_days(start, n, holidays):
    h = set(holidays); d = datetime.date.fromisoformat(start)
    ok = lambda x: x.weekday() < 5 and x.isoformat() not in h
    if n == 0:
        while not ok(d): d += datetime.timedelta(days=1)
        return d.isoformat()
    step = 1 if n > 0 else -1; left = abs(n)
    while left:
        d += datetime.timedelta(days=step)
        if ok(d): left -= 1
    return d.isoformat()

@task("lru_hits", "hard", "lru_hits(capacity: int, ops: list) -> list",
      """Simulate an LRU cache of the given capacity (>= 0). ops is a list of ("get", key) or ("put", key, value)
tuples. "get" returns the value or -1 and marks the key as most recently used if present. "put" inserts or
updates the key and marks it most recently used; if the cache then holds more than capacity keys, evict the
least recently used key. With capacity 0 nothing is ever stored. Return the list of results of the "get"
operations in order.""",
      [((2, [("put", 1, 1), ("put", 2, 2), ("get", 1), ("put", 3, 3), ("get", 2)]), "[1, -1]"), ((0, [("put", 1, 1), ("get", 1)]), "[-1]"), ((1, [("get", 5)]), "[-1]")],
      [((1, [("put", 1, 1), ("put", 1, 2), ("get", 1)]),), ((2, [("put", 1, 1), ("put", 2, 2), ("put", 1, 9), ("put", 3, 3), ("get", 2), ("get", 1)]),)],
      lambda r: (r.randint(0, 3), [("get", r.randint(0, 4)) if r.random() < .45 else ("put", r.randint(0, 4), r.randint(0, 99)) for _ in range(r.randint(0, 14))]))
def lru_hits(capacity, ops):
    from collections import OrderedDict
    c = OrderedDict(); out = []
    for op in ops:
        if op[0] == "get":
            if op[1] in c: c.move_to_end(op[1]); out.append(c[op[1]])
            else: out.append(-1)
        else:
            if capacity == 0: continue
            c[op[1]] = op[2]; c.move_to_end(op[1])
            if len(c) > capacity: c.popitem(last=False)
    return out

@task("longest_parens", "hard", "longest_valid_parentheses(s: str) -> int",
      """s contains only "(" and ")". Return the length of the longest contiguous substring that is a valid
(well-formed) parentheses string.""",
      [(("(()",), 2), ((")()())",), 4), (("",), 0)],
      [(("()(()",),), (("()(())",),), (("((((",),), (("(()())",),), ((")(",),)],
      lambda r: ("".join(r.choice("()") for _ in range(r.randint(0, 16))),))
def longest_parens(s):
    st, best = [-1], 0
    for i, c in enumerate(s):
        if c == "(": st.append(i)
        else:
            st.pop()
            if not st: st.append(i)
            else: best = max(best, i - st[-1])
    return best

@task("human_bytes", "hard", "human_bytes(n: int) -> str",
      """Format a byte count n >= 0. If n < 1024 return f"{n} B". Otherwise pick the largest unit among KiB, MiB, GiB,
TiB, PiB (powers of 1024) such that n / unit >= 1 (use PiB for anything larger) and show the value with exactly
one decimal, rounded HALF UP computed exactly (not with float rounding): e.g. 1075 B = 1.0498... KiB -> "1.0 KiB",
1126.4 -> "1.1". If rounding produces 1024.0 and a larger unit exists, show "1.0" of the next unit instead.""",
      [((1023,), "'1023 B'"), ((1536,), "'1.5 KiB'"), ((1048575,), "'1.0 MiB'")],
      [((0,),), ((1024,),), ((1075,),), ((1076,),), ((1024**5 * 2000,),), ((1024**4 - 1,),), ((1024 * 1023 + 972,),), ((1024 * 1023 + 973,),)],
      lambda r: (max(0, r.choice([r.randint(0, 5000), r.randint(0, 1024**3), r.randint(0, 1024**6), r.randint(1, 9) * 1024**r.randint(1, 5) + r.randint(-60, 60) * 1024**r.randint(0, 4) // 10])),))
def human_bytes(n):
    if n < 1024: return f"{n} B"
    units = ["KiB", "MiB", "GiB", "TiB", "PiB"]
    k = 1
    while k < 5 and n >= 1024 ** (k + 1): k += 1
    def fmt(k):
        u = 1024 ** k
        tenths = (n * 10 * 2 + u) // (2 * u)   # round half up of n*10/u
        return tenths
    t = fmt(k)
    if t >= 10240 and k < 5:
        k += 1; t = fmt(k)
    return f"{t // 10}.{t % 10} {units[k - 1]}"

@task("csv_line", "hard", "parse_csv_line(line: str) -> list",
      """Parse one CSV line into a list of field strings. Fields are separated by commas. A field that starts with a
double quote is quoted: it ends at the next double quote that is not doubled; inside it, "" stands for one ",
and commas are literal. After a quoted field's closing quote the next character must be a comma or the end of
the line, otherwise raise ValueError. An unterminated quoted field raises ValueError. Unquoted fields are taken
literally (a quote in the middle of an unquoted field is just a character). "" (empty line) gives [""].""",
      [(('a,"b,c",d',), "['a', 'b,c', 'd']"), (('"he said ""hi"""',), "['he said \"hi\"']"), (("a,,",), "['a', '', '']")],
      [(('"x"y',),), (('"abc',),), (('a"b,c',),), (('"",""',),), (("",),), ((',"a"',),), (('" , "',),)],
      lambda r: (",".join(r.choice(['a', 'b c', '', '"q"', '"x,y"', '"a""b"', 'a"b', '"', '"z"w']) for _ in range(r.randint(1, 4))),))
def csv_line(line):
    out, i, n = [], 0, len(line)
    while True:
        if i < n and line[i] == '"':
            i += 1; buf = []
            while True:
                if i >= n: raise ValueError("unterminated")
                if line[i] == '"':
                    if i + 1 < n and line[i + 1] == '"': buf.append('"'); i += 2; continue
                    i += 1; break
                buf.append(line[i]); i += 1
            out.append("".join(buf))
            if i == n: return out
            if line[i] != ",": raise ValueError("junk after quote")
            i += 1
        else:
            j = line.find(",", i)
            if j < 0: out.append(line[i:]); return out
            out.append(line[i:j]); i = j + 1

@task("topo_sort", "hard", "topo_sort(deps: dict) -> list",
      """deps maps each node (a string) to a list of nodes it depends on. Nodes that appear only inside the lists are
nodes too. Return every node exactly once, ordered so that each node comes after all of its dependencies; when
several nodes are ready at the same time, take the alphabetically smallest first. Raise ValueError if there is a
cycle (a node depending on itself counts).""",
      [(({"b": ["a"], "c": ["a"]},), "['a', 'b', 'c']"), (({"a": ["b"], "b": ["a"]},), "ValueError"), (({},), "[]")],
      [(({"x": []},),), (({"a": ["a"]},),), (({"d": ["b", "c"], "b": ["a"], "c": ["a"]},),), (({"z": ["y"], "a": []},),)],
      lambda r: ({k: r.sample("abcdefg", r.randint(0, 2)) for k in r.sample("abcdefg", r.randint(0, 6))},))
def topo_sort(deps):
    import heapq
    nodes = set(deps)
    for v in deps.values(): nodes |= set(v)
    indeg = {n: 0 for n in nodes}; rev = {n: [] for n in nodes}
    for n, ds in deps.items():
        for d in set(ds): indeg[n] += 1; rev[d].append(n)
    h = [n for n in nodes if indeg[n] == 0]; heapq.heapify(h); out = []
    while h:
        n = heapq.heappop(h); out.append(n)
        for m in rev[n]:
            indeg[m] -= 1
            if indeg[m] == 0: heapq.heappush(h, m)
    if len(out) != len(nodes): raise ValueError("cycle")
    return out

@task("glob_match", "hard", "glob_match(pattern: str, name: str) -> bool",
      """Return True if name matches the whole pattern. Pattern syntax: * matches any run of characters (including
none), ? matches exactly one character, [abc] matches one character in the set, ranges like [a-f] are allowed,
[!abc] matches one character NOT in the set, and a "]" right after "[" or "[!" is a literal member of the set.
A "[" with no closing "]" is a literal "[". Every other character matches itself (case-sensitive). No
special treatment of "/" or leading dots.""",
      [(("*.py", "main.py"), True), (("a?c", "abbc"), False), (("[!a-c]x", "dx"), True)],
      [(("[]]", "]"),), (("[!]]", "a"),), (("[", "["),), (("a[b", "a[b"),), (("*a*b", "xaxb"),), (("", ""),), (("**", ""),), (("[a-]", "-"),)],
      lambda r: ("".join(r.choice(["a", "b", "*", "?", "[ab]", "[!a]", "[a-c]", "[]a]", "[", "-"]) for _ in range(r.randint(0, 5))),
                 "".join(r.choice("abc-[]") for _ in range(r.randint(0, 6)))))
def glob_match(pattern, name):
    return fnmatch.fnmatchcase(name, pattern)

def hidden_cases(name, n_random=300, seed=91):
    T = TASKS[name]; r = random.Random(seed * 1000 + sum(map(ord, name)))
    cases = [a for (a, *_) in T["edge"]] + [a for a, _ in T["examples"]]
    seen = set()
    for _ in range(n_random * 4):
        a = T["gen"](r); k = repr(a)
        if k in seen: continue
        seen.add(k); cases.append(a)
        if len(seen) >= n_random: break
    return cases

def expected(name, args):
    import copy
    try: return ("ok", TASKS[name]["ref"](*copy.deepcopy(args)))
    except Exception as e: return ("raise", type(e).__name__)
