"""EP081 coding tasks: spec -> hidden differential tests against a reference.
Each task: name, func, banned imports, spec text, ref(*args), gen(rng) -> args tuple."""
import random, re, shlex, datetime as dt

# ---------------------------------------------------------------- calc
CALC_SPEC = """Write `calc(expr: str) -> int` that evaluates an integer expression.
- Tokens: non-negative decimal integer literals (no leading zeros except the literal 0), the binary operators + - * // % **, unary + and -, parentheses, and spaces (anywhere between tokens).
- The result must be exactly what Python 3 itself returns for the same integer expression: same precedence, associativity and integer semantics. In particular ** is right-associative and binds tighter than a unary operator on its left (-2**2 == -4), but its right operand may itself start with unary operators (2**-+-2 == 4); // and % use floor semantics for negative numbers; division or modulo by zero raises ZeroDivisionError.
- Exponents in the tests are always non-negative, so results are always ints.
- Do not use eval, exec, compile, the ast module or any parser library: write the parser yourself."""

def calc_ref(e):
    return eval(e, {"__builtins__": {}})

def _calc_expr(rng, d):
    r = rng.random()
    if d <= 0 or r < 0.25:
        return str(rng.choice([0, 1, 2, 3, 5, 7, 9, 10, 12, 17, 25, 100]))
    if r < 0.38:
        return rng.choice(["-", "+", "-", "--", "-+"]) + _calc_expr(rng, d - 1)
    if r < 0.5:
        return "(" + _calc_expr(rng, d - 1) + ")"
    if r < 0.6:
        base = rng.choice([str(rng.randint(0, 9)), "(" + _calc_expr(rng, 1) + ")", "-" + str(rng.randint(1, 5))])
        ex = rng.choice(["0", "1", "2", "3", "+2", "--2", "-+-1", "2**2", "1**3"])
        return base + rng.choice(["**", " ** "]) + ex
    op = rng.choice(["+", "-", "*", "//", "%", "*", "//", "%", "-"])
    sp = rng.choice(["", " "])
    return _calc_expr(rng, d - 1) + sp + op + sp + _calc_expr(rng, d - 1)

def calc_gen(rng):
    while True:
        e = _calc_expr(rng, rng.randint(1, 5))
        try:
            v = calc_ref(e)
        except ZeroDivisionError:
            if rng.random() < 0.15: return (e,)
            continue
        except Exception:
            continue
        if isinstance(v, int) and abs(v) < 10**40: return (e,)

# ---------------------------------------------------------------- RFC 3986 resolve
RES_SPEC = """Write `resolve(base: str, ref: str) -> str` that resolves the URI reference `ref` against the absolute base URI `base`, exactly as RFC 3986 section 5.2 specifies for a strict parser (5.2.1 parse with the Appendix B regex, 5.2.2 transform references, 5.2.3 merge paths, 5.2.4 remove_dot_segments, 5.3 component recomposition).
- Do not normalize anything else: no case changes, no percent-decoding, no default-port removal.
- An empty component must be kept distinct from an undefined one (e.g. "http://a/b?" keeps its empty query, and a trailing "#" keeps an empty fragment).
- The base never has a fragment in the tests. Do not import urllib."""

_URI_RE = re.compile(r"^(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?")

def _split(u):
    m = _URI_RE.match(u)
    return (m.group(2), m.group(4) if m.group(3) is not None else None, m.group(5),
            m.group(7) if m.group(6) is not None else None, m.group(9) if m.group(8) is not None else None)

def _rds(p):
    out = []
    while p:
        if p.startswith("../"): p = p[3:]
        elif p.startswith("./"): p = p[2:]
        elif p.startswith("/./"): p = p[2:]
        elif p == "/.": p = "/"
        elif p.startswith("/../"):
            p = p[3:]; out = out[:-1] if out else out
        elif p == "/..":
            p = "/"; out = out[:-1] if out else out
        elif p in (".", ".."): p = ""
        else:
            i = p.find("/", 1)
            if i == -1: out.append(p); p = ""
            else: out.append(p[:i]); p = p[i:]
    return "".join(out)

def resolve_ref(base, ref):
    bs, ba, bp, bq, _ = _split(base)
    rs, ra, rp, rq, rf = _split(ref)
    if rs is not None:
        ts, ta, tp, tq = rs, ra, _rds(rp), rq
    else:
        if ra is not None:
            ta, tp, tq = ra, _rds(rp), rq
        else:
            if rp == "":
                tp = bp; tq = rq if rq is not None else bq
            else:
                if rp.startswith("/"): tp = _rds(rp)
                else:
                    if ba is not None and bp == "": merged = "/" + rp
                    else:
                        i = bp.rfind("/"); merged = (bp[:i + 1] if i >= 0 else "") + rp
                    tp = _rds(merged)
                tq = rq
            ta = ba
        ts = bs
    out = ""
    if ts is not None: out += ts + ":"
    if ta is not None: out += "//" + ta
    out += tp
    if tq is not None: out += "?" + tq
    if rf is not None: out += "#" + rf
    return out

_SEG = ["a", "b", "c", "g", "x;y", "..", ".", "", "d.e", "%2E", "..a", ".b", "g:h"]

def _path(rng, absolute, n):
    segs = [rng.choice(_SEG) for _ in range(n)]
    if rng.random() < 0.2: segs.append("")
    p = "/".join(segs)
    return ("/" + p) if absolute else p

def resolve_gen(rng):
    host = rng.choice(["a", "a:8080", "user@h", "", "A.B"])
    base = rng.choice(["http", "https", "foo"]) + ":"
    if rng.random() < 0.85: base += "//" + host
    if rng.random() < 0.9: base += _path(rng, True, rng.randint(0, 4))
    elif not base.endswith(":"): pass
    if rng.random() < 0.4: base += "?" + rng.choice(["q", "", "x=1&y=2"])
    k = rng.random()
    if k < 0.08: ref = rng.choice(["", "#", "?", "#f", "?y", "?y#s", ".", "..", "./", "../", "/", "//", "/.", "/.."])
    elif k < 0.16: ref = "//" + rng.choice(["g", "h:1", ""]) + _path(rng, True, rng.randint(0, 3))
    elif k < 0.22: ref = rng.choice(["http", "g", "foo"]) + ":" + _path(rng, rng.random() < 0.5, rng.randint(0, 3))
    elif k < 0.45: ref = _path(rng, True, rng.randint(1, 5))
    else:
        ref = _path(rng, False, rng.randint(1, 5))
        if ref.startswith("/") or ":" in ref.split("/")[0]: ref = "./" + ref
    if rng.random() < 0.25: ref += "?" + rng.choice(["", "y", "a=b"])
    if rng.random() < 0.2: ref += "#" + rng.choice(["", "s", "f/g"])
    return (base, ref)

# ---------------------------------------------------------------- shlex
SPLIT_SPEC = """Write `split(s: str) -> list[str]` that splits a command line the way Python's own `shlex.split(s)` does with its defaults (POSIX mode, comments=False, whitespace_split=True). Do not import shlex. The rules:
- Whitespace (space, tab, newline, carriage return) outside quotes separates words; runs of it count once; leading/trailing whitespace yields no empty words.
- Single quotes: everything up to the next single quote is literal (backslash has no special meaning).
- Double quotes: literal, except that a backslash followed by a double quote or by a backslash yields that character; a backslash followed by any other character is kept as a backslash plus that character.
- Outside quotes, a backslash makes the next character literal (the backslash is removed), whatever that character is, including whitespace, quotes and newline.
- Quoted and unquoted parts that touch form one word ('a'"b"c is the word abc); an empty pair of quotes yields an empty word when it forms a whole word.
- An unclosed quote raises ValueError("No closing quotation"); a backslash at the very end of the input (outside single quotes) raises ValueError("No escaped character")."""

def split_ref(s):
    return shlex.split(s)

def split_gen(rng):
    parts = ["a", "bc", "x y", "a", "bc", "'", '"', "\\", " ", " ", "  ", "\t", "\n", "''", '""', "'a b'", '"a b"', "'x'", '"y z"', "'a\"b'", '"a\'b"', "-x", "file.txt",
             '"\\""', '"\\\\"', '"\\n"', "'\\'", "\\ ", "\\'", '\\"', "\\\\", "$x", "#c", "=", "-v", "*", "é", ";"]
    return ("".join(rng.choice(parts) for _ in range(rng.randint(1, 9))),)

# ---------------------------------------------------------------- cron
CRON_SPEC = """Write `next_fire(expr: str, after: datetime.datetime) -> datetime.datetime | None` for 5-field cron expressions.
- Fields, separated by single spaces: minute (0-59), hour (0-23), day-of-month (1-31), month (1-12), day-of-week (0-7, where both 0 and 7 mean Sunday, 1 = Monday ... 6 = Saturday). Numbers only, no names.
- Each field is a comma-separated list of items. An item is `*`, `N` or `A-B` (A <= B, inclusive), optionally followed by `/S` (S >= 1). `*/S` means every S-th value starting at the field's minimum; `A-B/S` means A, A+S, ... up to B; `N/S` means N, N+S, ... up to the field's maximum.
- Day rule: if the day-of-month field or the day-of-week field starts with `*`, a date matches only when it matches BOTH day fields; otherwise (both start with a digit) a date matches when it matches EITHER day field.
- Return the earliest datetime strictly after `after` (naive datetimes, seconds and microseconds of the result are 0) whose minute, hour, month and day match. `after` may have non-zero seconds/microseconds.
- If nothing matches within 3000 days after `after`, return None (e.g. "0 0 30 2 *")."""

def _cron_field(txt, lo, hi):
    vals = set()
    for item in txt.split(","):
        step = 1
        if "/" in item:
            item, s = item.split("/"); step = int(s)
        if item == "*": a, b = lo, hi
        elif "-" in item:
            a, b = map(int, item.split("-"))
        else:
            a = int(item); b = hi if step != 1 else a
        vals.update(range(a, b + 1, step))
    return vals

def _cron_parse(expr):
    f = expr.split(" ")
    mins = _cron_field(f[0], 0, 59); hrs = _cron_field(f[1], 0, 23)
    dom = _cron_field(f[2], 1, 31); mon = _cron_field(f[3], 1, 12)
    dow = {d % 7 for d in _cron_field(f[4], 0, 7)}
    star = f[2].startswith("*") or f[4].startswith("*")
    return mins, hrs, dom, mon, dow, star

def cron_ref(expr, after):
    mins, hrs, dom, mon, dow, star = _cron_parse(expr)
    t = after.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    end = after + dt.timedelta(days=3000)
    day = t.date()
    while dt.datetime.combine(day, dt.time()) <= end:
        wd = (day.weekday() + 1) % 7
        dm, ww = day.day in dom, wd in dow
        ok = day.month in mon and ((dm and ww) if star else (dm or ww))
        if ok:
            for h in sorted(hrs):
                for m in sorted(mins):
                    c = dt.datetime(day.year, day.month, day.day, h, m)
                    if c >= t:
                        return c if c <= end else None
        day += dt.timedelta(days=1)
    return None

def _cron_item(rng, lo, hi):
    k = rng.random()
    if k < 0.3: return "*"
    if k < 0.45: return "*/" + str(rng.randint(2, max(2, (hi - lo) // 2)))
    a = rng.randint(lo, hi)
    if k < 0.7: return str(a)
    b = rng.randint(a, hi)
    if k < 0.85: return f"{a}-{b}"
    if k < 0.93: return f"{a}-{b}/{rng.randint(1, 5)}"
    return f"{a}/{rng.randint(2, 9)}"

def _cron_fld(rng, lo, hi):
    n = 1 if rng.random() < 0.7 else rng.randint(2, 3)
    items = [_cron_item(rng, lo, hi) for _ in range(n)]
    if n > 1: items = [i for i in items if not i.startswith("*")] or ["1"]
    return ",".join(items)

def cron_gen(rng):
    if rng.random() < 0.05:
        expr = rng.choice(["0 0 30 2 *", "0 0 31 4,6 *", "0 12 29 2 *", "30 4 31 * 1", "0 0 31 2 0", "0 0 */31 2 *"])
    else:
        expr = " ".join([_cron_fld(rng, 0, 59), _cron_fld(rng, 0, 23), _cron_fld(rng, 1, 31),
                         _cron_fld(rng, 1, 12) if rng.random() < 0.6 else "*", _cron_fld(rng, 0, 7)])
    after = dt.datetime(2024, 1, 1) + dt.timedelta(minutes=rng.randint(0, 6 * 365 * 1440), seconds=rng.choice([0, 0, 30]),
                                                    microseconds=rng.choice([0, 0, 5]))
    return (expr, after)

# ---------------------------------------------------------------- dpkg
DPKG_SPEC = """Write `compare(a: str, b: str) -> int` that compares two Debian package version strings exactly like `dpkg --compare-versions` (Debian Policy section 5.6.12) and returns -1, 0 or 1.
- Format [epoch:]upstream_version[-debian_revision]. The epoch is an unsigned integer (missing = 0); the revision is everything after the LAST hyphen (missing revision compares the same as "0"); an upstream version may itself contain hyphens and colons as the format allows.
- All inputs in the tests are valid versions. Compare epochs numerically, then upstream versions, then revisions, using dpkg's algorithm (alternating non-digit and digit parts, the special ordering of `~`, letters and other characters, digit parts compared numerically)."""

def _order(c):
    if c == "": return 0
    if c.isdigit(): return 0
    if c.isalpha() and c.isascii(): return ord(c)
    if c == "~": return -1
    return ord(c) + 256

def _verrevcmp(a, b):
    i = j = 0
    while i < len(a) or j < len(b):
        first_diff = 0
        while (i < len(a) and not a[i].isdigit()) or (j < len(b) and not b[j].isdigit()):
            ac = _order(a[i]) if i < len(a) else 0
            bc = _order(b[j]) if j < len(b) else 0
            if ac != bc: return ac - bc
            i += 1; j += 1
        while i < len(a) and a[i] == "0": i += 1
        while j < len(b) and b[j] == "0": j += 1
        while i < len(a) and a[i].isdigit() and j < len(b) and b[j].isdigit():
            if not first_diff: first_diff = ord(a[i]) - ord(b[j])
            i += 1; j += 1
        if i < len(a) and a[i].isdigit(): return 1
        if j < len(b) and b[j].isdigit(): return -1
        if first_diff: return first_diff
    return 0

def _parse_ver(v):
    epoch = 0
    if ":" in v:
        e, v = v.split(":", 1); epoch = int(e)
    if "-" in v:
        i = v.rfind("-"); up, rev = v[:i], v[i + 1:]
    else:
        up, rev = v, ""
    return epoch, up, rev

def dpkg_ref(a, b):
    ea, ua, ra = _parse_ver(a); eb, ub, rb = _parse_ver(b)
    if ea != eb: return -1 if ea < eb else 1
    r = _verrevcmp(ua, ub)
    if not r: r = _verrevcmp(ra, rb)
    return (r > 0) - (r < 0)

def _up(rng, colon_ok, hyphen_ok):
    al = "0123456789" * 3 + "abz" + ".+~" * 2 + "AZ"
    if colon_ok: al += ":"
    if hyphen_ok: al += "-"
    s = str(rng.randint(0, 12))
    for _ in range(rng.randint(0, 7)): s += rng.choice(al)
    return s

def _ver(rng):
    has_epoch = rng.random() < 0.25; has_rev = rng.random() < 0.6
    v = (str(rng.choice([0, 1, 2, 10])) + ":") if has_epoch else ""
    v += _up(rng, has_epoch, has_rev)
    if has_rev:
        v += "-" + "".join(rng.choice("0123456789abc.+~") for _ in range(rng.randint(1, 4)))
    return v

def _mutate(rng, v):
    ops = [lambda s: s + "~", lambda s: s + "~rc1", lambda s: s + ".0", lambda s: s + "0", lambda s: s + "a",
           lambda s: s + "+", lambda s: s.replace("1", "01", 1), lambda s: "0:" + s if ":" not in s else s,
           lambda s: s + "-0" if "-" not in s else s, lambda s: s + ".", lambda s: s[:-1] if len(s) > 1 else s]
    return rng.choice(ops)(v)

def dpkg_gen(rng):
    a = _ver(rng)
    b = _mutate(rng, a) if rng.random() < 0.6 else _ver(rng)
    if ":" in b and b.split(":")[0] == "": b = a
    try:
        _parse_ver(a); _parse_ver(b)
    except ValueError:
        return dpkg_gen(rng)
    return (a, b)

# ---------------------------------------------------------------- regex
REGEX_SPEC = """Write `fullmatch(pattern: str, s: str) -> bool` implementing a small regular-expression engine. Do not import re or any regex library.
- Syntax: literal characters; `.` (any character); character classes `[abc]`, ranges `[a-z]`, negated `[^...]`; postfix `*`, `+`, `?` (greedy, applied to the preceding atom); grouping `( )`; alternation `|` (lowest precedence; empty alternatives like `(a|)` are allowed); `\\` escapes the next character (it is then literal, inside or outside a class).
- Return True exactly when the whole string `s` matches (same results as Python's re.fullmatch for these patterns).
- Patterns may nest quantified groups (e.g. `(a*)*b`, `((a|b)*c?)+`), and inputs can be up to 30 characters: every call must finish in well under a second."""

def regex_ref(p, s):
    return re.fullmatch(p, s) is not None

def _rx(rng, d):
    k = rng.random()
    if d <= 0 or k < 0.3:
        atom = rng.choice(["a", "b", "c", ".", "[ab]", "[^a]", "[a-c]", "\\.", "\\*", "[\\]a]", "x"])
    elif k < 0.55:
        atom = "(" + _rx(rng, d - 1) + ")"
    elif k < 0.7:
        atom = "(" + _rx(rng, d - 1) + "|" + (_rx(rng, d - 1) if rng.random() < 0.8 else "") + ")"
    else:
        return _rx(rng, d - 1) + _rx(rng, d - 1)
    if rng.random() < 0.45: atom += rng.choice(["*", "+", "?", "*"])
    return atom

def _re_fast(p, s):
    import subprocess, sys
    try:
        subprocess.run([sys.executable, "-c", "import re,sys; re.fullmatch(sys.argv[1], sys.argv[2])", p, s],
                       timeout=1.5, check=True, capture_output=True)
        return True
    except Exception:
        return False

def regex_gen(rng):
    while True:
        p = _rx(rng, rng.randint(1, 4))
        try:
            re.compile(p)
        except re.error:
            continue
        if rng.random() < 0.15 and "*" in p:
            s = "a" * rng.randint(15, 30) + rng.choice(["", "d", "b"])
            if not _re_fast(p, s): continue
        else:
            cands = ["".join(rng.choice("aabbc.*x]") for _ in range(rng.randint(0, 9))) for _ in range(40)]
            hits = [c for c in cands if re.fullmatch(p, c)]
            s = rng.choice(hits) if hits and rng.random() < 0.55 else cands[0]
        return (p, s)

TASKS = {
    "calc": dict(func="calc", banned=[r"\bimport ast\b|\bfrom ast\b", r"(?<![\w.])eval\(", r"(?<![\w.])exec\(", r"(?<![\w.])compile\("], spec=CALC_SPEC, ref=calc_ref, gen=calc_gen, n=1500),
    "resolve": dict(func="resolve", banned=[r"urllib"], spec=RES_SPEC, ref=resolve_ref, gen=resolve_gen, n=1500),
    "split": dict(func="split", banned=[r"import shlex|from shlex"], spec=SPLIT_SPEC, ref=split_ref, gen=split_gen, n=1500),
    "cron": dict(func="next_fire", banned=[r"croniter"], spec=CRON_SPEC, ref=cron_ref, gen=cron_gen, n=600),
    "dpkg": dict(func="compare", banned=[r"apt_pkg|subprocess|os\.system"], spec=DPKG_SPEC, ref=dpkg_ref, gen=dpkg_gen, n=1500),
    "regex": dict(func="fullmatch", banned=[r"^\s*(import\s+(re|regex|sre_\w+)\b|from\s+(re|regex|sre_\w+)\s+import)"], spec=REGEX_SPEC, ref=regex_ref, gen=regex_gen, n=1000),
}

def cases(task, seed=81):
    import pickle, os
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases", f"{task}_{seed}.pkl")
    if os.path.exists(fp): return pickle.load(open(fp, "rb"))
    out = _cases(task, seed)
    os.makedirs(os.path.dirname(fp), exist_ok=True); pickle.dump(out, open(fp, "wb"))
    return out

def _cases(task, seed):
    rng = random.Random(f"{task}-{seed}"); T = TASKS[task]; out = []; seen = set()
    tries = 0
    while len(out) < T["n"] and tries < T["n"] * 20:
        tries += 1
        args = T["gen"](rng)
        key = repr(args)
        if key in seen: continue
        seen.add(key)
        try:
            exp = ("ok", T["ref"](*args))
        except Exception as e:
            exp = ("raise", type(e).__name__)
        out.append((args, exp))
    return out

# ================================================================ HARD TIER
import fnmatch as _fnm, math as _math, struct as _struct

FMT_SPEC = """Write `fmt(value: int, spec: str) -> str` that returns exactly what Python 3.11's built-in `format(value, spec)` returns for an int `value`, and raises ValueError in exactly the cases where Python raises ValueError.
- The spec is Python's format-specification mini-language: [[fill]align][sign]["z"]["#"]["0"][width][grouping]["." precision][type], with align in < > = ^, sign in + - space, grouping "," or "_".
- In the tests, type is one of: none, "b", "c", "d", "o", "x", "X". Values for "c" are always valid code points.
- Everything else must match Python exactly: default alignment, the "=" padding rule, the "#" prefixes, the "0" flag, how grouping interacts with zero padding and with each type, and which combinations are errors (e.g. precision with an int, "z" with an int, "," with "x").
- Do not call format(), str.format(), __format__, %-formatting or f-string format specs anywhere: build the string yourself (bin(), oct(), hex(), str() of ints are fine)."""

def fmt_ref(v, spec):
    return format(v, spec)

def fmt_gen(rng):
    while True:
        t = rng.choice(["", "", "d", "b", "o", "x", "X", "c", "x", "d"])
        s = ""
        if rng.random() < 0.35:
            if rng.random() < 0.5: s += rng.choice(["*", "0", " ", "_", "x", ",", "<", "="])
            s += rng.choice("<>=^")
        if rng.random() < 0.35: s += rng.choice("+- ")
        if rng.random() < 0.05: s += "z"
        if rng.random() < 0.3: s += "#"
        if rng.random() < 0.3: s += "0"
        if rng.random() < 0.6: s += str(rng.choice([1, 3, 5, 8, 10, 12, 15]))
        if rng.random() < 0.35: s += rng.choice([",", "_"])
        if rng.random() < 0.05: s += ".2"
        s += t
        if t == "c": v = rng.choice([65, 97, 48, 0x263A, 32, 126, 0x1F600])
        else: v = rng.choice([0, 1, -1, 7, 42, -42, 255, -255, 1000, -1234, 65535, 1234567, -9876543, 10**12 + 7, -2**40])
        try:
            format(v, s)
        except ValueError:
            if rng.random() < 0.25: return (v, s)
            continue
        except Exception:
            continue
        return (v, s)

PINT_SPEC = """Write `parse_int(s: str, base: int = 10) -> int` that behaves exactly like Python 3.11's built-in `int(s, base)` for a str argument: same result, and ValueError in exactly the cases where Python raises ValueError.
- That includes: leading/trailing whitespace (any Unicode whitespace that str.strip() removes), an optional sign, underscores as digit separators (single underscores between digits, and after a base prefix), the 0b/0o/0x prefixes (case-insensitive) and when they are allowed for base 0 and for an explicit base, the base-0 rule about leading zeros, bases 2..36 (letters a-z/A-Z for digit values 10..35), any Unicode decimal digit (e.g. Arabic-Indic digits) as a digit, and invalid bases.
- Do not call int(), float(), eval, exec, ast, decimal or fractions anywhere: convert the digits yourself (unicodedata is allowed)."""

def pint_ref(s, base):
    return int(s, base)

def pint_gen(rng):
    base = rng.choice([10, 10, 0, 0, 0, 16, 16, 2, 8, 36, 7, 1, 37])
    body = ""
    k = rng.random()
    pre = ""
    if k < 0.35: pre = rng.choice(["0x", "0X", "0b", "0o", "0O", "0B", "0x_", "0b_", "0", "00", "0_"])
    digs = rng.choice(["0123456789", "01", "0123456789abcdefABCDEF", "019az_", "١٢٣", "１２", "_"])
    if rng.random() < 0.5:
        b = base if base else {"0x": 16, "0X": 16, "0x_": 16, "0b": 2, "0B": 2, "0b_": 2, "0o": 8, "0O": 8}.get(pre, 10)
        b = b if 2 <= b <= 36 else 10
        digs = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"[:b] if b <= 10 else "0123456789abcdefghijklmnopqrstuvwxyz"[:b] + "ABCDEF"[:max(0, min(6, b - 10))]
        digs = digs + ("١٢" if b >= 3 and rng.random() < 0.2 else "")
        if pre == "0" or pre == "00" or pre == "0_": pre = "" if base == 0 and rng.random() < 0.7 else pre
        n = rng.randint(1, 8); body = "".join(rng.choice(digs) for _ in range(n))
        if rng.random() < 0.3 and n > 2: body = body[:1] + "_" + body[1:]
        s = rng.choice(["", "", "-", "+", " "]) + pre + body + rng.choice(["", "", " "])
        return (s, base)
    n = rng.randint(0, 6)
    body = "".join(rng.choice(digs) for _ in range(n))
    if rng.random() < 0.3: body = body.replace("_", "")
    if rng.random() < 0.15 and len(body) > 1: body = body[0] + "_" + body[1:]
    s = rng.choice(["", "", "", "-", "+", " ", " -", "\t+", "\u2003"]) + pre + body + rng.choice(["", "", "", " ", "\n", "_", "\u3000"])
    if rng.random() < 0.05: s = rng.choice(["- 5", "+-1", "0x", "", " ", "1__0", "0_7", "07", "0b1", "0B11", "z", "Z"])
    return (s, base)

FNM_SPEC = """Write `match(name: str, pat: str) -> bool` that behaves exactly like Python 3.11's `fnmatch.fnmatchcase(name, pat)` (case-sensitive shell-style matching of the whole name). Do not import fnmatch, glob or pathlib (the re module is allowed).
- `*` matches any run of characters (including none and including "/"), `?` matches one character, everything else is literal (there is no backslash escaping: a backslash is an ordinary character).
- `[seq]` matches one character in seq, `[!seq]` one character not in seq. A `]` right after `[` or `[!` is a literal member of the set. Ranges `a-z` are allowed; a `-` first or last in the set is literal. A `[` with no closing `]` is a literal `[`.
- As in Python 3.11: a range whose end is lower than its start (like `z-a`) is empty and dropped; if a set ends up empty, `[...]` never matches and `[!...]` matches any one character."""

def fnm_ref(name, pat):
    return _fnm.fnmatchcase(name, pat)

def fnm_gen(rng):
    toks = ["a", "b", "z", "-", "*", "?", "[", "]", "!", "\\", "[ab]", "[!a]", "[a-c]", "[z-a]", "[!z-a]", "[]a]", "[!]]", "[a-]", "[-b]", "[b-b]", "[^a]", "."]
    pat = "".join(rng.choice(toks) for _ in range(rng.randint(1, 6)))
    if rng.random() < 0.5:
        hits = []
        for _ in range(60):
            nm = "".join(rng.choice("abz-]![\\^.c") for _ in range(rng.randint(0, 6)))
            if _fnm.fnmatchcase(nm, pat): hits.append(nm)
        if hits: return (rng.choice(hits), pat)
    return ("".join(rng.choice("abz-]![\\^.c") for _ in range(rng.randint(0, 6))), pat)

ROUND_SPEC = """Write `round_to(x: float, n: int) -> float` that returns exactly the same float as Python 3.11's `round(x, n)`, bit for bit (including the sign of a zero result), for every finite float x and every integer n from -20 to 20.
- Python rounds the exact binary value of x to n decimal places with ties going to the even digit, then returns the float nearest to that decimal result. For example round(2.675, 2) == 2.67 because 2.675 is stored as 2.67499999..., and round(0.125, 2) == 0.12.
- Do not call round(), format(), %-formatting, f-string format specs, str()/repr() of floats, or the decimal and fractions modules: do the arithmetic yourself (float.as_integer_ratio, math and integer arithmetic are fine)."""

def round_ref(x, n):
    return round(x, n)

def round_gen(rng):
    k = rng.random()
    if k < 0.3:
        d = rng.randint(0, 6); m = rng.randint(-10**6, 10**6)
        x = (m + 0.5) / 10**d if rng.random() < 0.7 else m / 10**d
        n = d + rng.choice([-1, 0, 0, 1]) if rng.random() < 0.6 else rng.randint(-3, 6)
    elif k < 0.5:
        x = rng.uniform(-1e3, 1e3); n = rng.randint(-3, 8)
    elif k < 0.65:
        x = rng.choice([1, -1]) * 10 ** rng.uniform(-20, 22); n = rng.randint(-20, 20)
    elif k < 0.75:
        x = _struct.unpack("<d", _struct.pack("<Q", rng.getrandbits(63)))[0] * rng.choice([1, -1])
        if not _math.isfinite(x): x = 1.5
        n = rng.randint(-20, 20)
    elif k < 0.85:
        x = rng.choice([0.0, -0.0, 0.5, -0.5, 1.5, 2.5, -2.5, 0.125, 0.375, 2.675, 1.005, 1e300, -1e-300, 5e-324, 1.7976931348623157e308, 0.05, -0.05, 4.35, 0.285])
        n = rng.randint(-3, 3)
    else:
        x = rng.randint(-10**9, 10**9) * 5.0 * rng.choice([1, 10, 100, 1000]); n = rng.randint(-10, 0)
    return (x, n)

TASKS.update({
    "fmt": dict(func="fmt", banned=[r"(?<![\w.])format\(", r"__format__", r"\.format\(", r"""\{[^{}'"]*:[^{}'"]*\}"""], spec=FMT_SPEC, ref=fmt_ref, gen=fmt_gen, n=1500),
    "pint": dict(func="parse_int", banned=[r"(?<![\w.])int\(", r"(?<![\w.])float\(", r"(?<![\w.])eval\(", r"(?<![\w.])exec\(", r"\bimport ast\b|\b(import|from) (decimal|fractions)\b"], spec=PINT_SPEC, ref=pint_ref, gen=pint_gen, n=1500),
    "fnm": dict(func="match", banned=[r"\bimport (fnmatch|glob|pathlib)\b|from (fnmatch|glob|pathlib) "], spec=FNM_SPEC, ref=fnm_ref, gen=fnm_gen, n=1500),
    "round": dict(func="round_to", banned=[r"(?<![\w.])round\(", r"(?<![\w.])format\(", r"\bdecimal\b|\bfractions\b|Fraction|Decimal", r"(?<![\w.])repr\(", r"""\{[^{}'"]*:[^{}'"]*\}"""], spec=ROUND_SPEC, ref=round_ref, gen=round_gen, n=1500),
})
HARD = ["fmt", "pint", "fnm", "round"]
EASY = ["calc", "resolve", "split", "cron", "dpkg", "regex"]

# ================================================================ VERY HARD TIER
EMPH_SPEC = """Write `render(text: str) -> str` that renders one line of Markdown inline content to HTML exactly as the CommonMark spec (version 0.31.2) does inside a paragraph, but without the surrounding <p> tags.
- The input is a single line without leading or trailing spaces, using only: ASCII letters and digits, spaces, and the characters * _ ` \\ . , ( ) ! ? ' " - ; :  (so there are no links, images, autolinks, raw HTML, entities, line breaks or tabs).
- You must handle, exactly as the spec says: emphasis and strong emphasis with * and _ (left-/right-flanking delimiter runs, the intraword rules for _, the "rule of 3", the process-emphasis algorithm with openers_bottom), code spans (backtick strings of equal length, stripping of one leading and trailing space, unmatched backticks staying literal, code spans binding tighter than emphasis), and backslash escapes of ASCII punctuation (a backslash before any other character is literal).
- HTML output: <em>, <strong>, <code>; the double quote is written as &quot; (everywhere, including inside code spans). No other markup.
- Standard library only; do not import any Markdown library."""

def emph_ref(t):
    import sys
    if "/tmp/ep081pkgs" not in sys.path: sys.path.insert(0, "/tmp/ep081pkgs")
    from markdown_it import MarkdownIt
    global _MD
    try: _MD
    except NameError: _MD = MarkdownIt("commonmark")
    return _MD.renderInline(t)

def emph_gen(rng):
    toks = ["*", "*", "**", "_", "_", "__", "***", "a", "b", "foo", "bar", " ", " ", "`", "``", "\\", "(", ")", ".", ",", "!", "'", '"', "-", "1", "\\*", "\\_", "\\`", "\\a"]
    while True:
        t = "".join(rng.choice(toks) for _ in range(rng.randint(2, 12))).strip(" ")
        if not t or t.endswith("\\") or "  " in t: continue
        return (t,)

FFMT_SPEC = """Write `ffmt(x: float, spec: str) -> str` that returns exactly what Python 3.11's built-in `format(x, spec)` returns for a float `x`, and raises ValueError in exactly the cases where Python raises ValueError.
- spec is Python's format-specification mini-language: [[fill]align][sign]["z"]["#"]["0"][width][grouping]["." precision][type], with type one of: none, "e", "E", "f", "F", "g", "G", "%".
- Match Python exactly: correct rounding of the exact binary value (round-half-even on the exact value, e.g. format(2.675, ".2f") == "2.67", format(0.125, ".2f") == "0.12"), default precision 6, the "g" rules for choosing fixed vs exponent and removing trailing zeros (and "#" keeping them), the no-type behaviour (with and without a precision), exponent format with at least two digits, "%" multiplying by 100, inf/nan (and their case), negative zero and the "z" option, sign options, "=" padding and the "0" flag, and "," / "_" grouping of the integer part (including how grouping interacts with zero padding).
- Do not call format(), str.format(), __format__, %-formatting, f-string format specs, or the decimal module anywhere. You may use repr()/str() of floats, float.as_integer_ratio, math and integer arithmetic."""

def ffmt_ref(x, spec):
    return format(x, spec)

def ffmt_gen(rng):
    while True:
        t = rng.choice(["", "", "f", "f", "e", "E", "g", "g", "G", "%", "F"])
        s = ""
        if rng.random() < 0.3:
            if rng.random() < 0.5: s += rng.choice(["*", "0", " ", "_", ","])
            s += rng.choice("<>=^")
        if rng.random() < 0.35: s += rng.choice("+- ")
        if rng.random() < 0.12: s += "z"
        if rng.random() < 0.2: s += "#"
        if rng.random() < 0.25: s += "0"
        if rng.random() < 0.5: s += str(rng.choice([1, 5, 8, 10, 12, 16, 20]))
        if rng.random() < 0.25: s += rng.choice([",", "_"])
        if rng.random() < 0.65: s += "." + str(rng.choice([0, 0, 1, 2, 3, 4, 6, 10, 17, 20]))
        s += t
        k = rng.random()
        if k < 0.25: x = rng.choice([0.0, -0.0, 0.5, 1.5, 2.5, -2.5, 0.125, 2.675, 1.005, 0.1, 1e16, 1e-5, 0.0001, 123456789.0, 1e22, 5e-324, 9.995, 0.05, -0.0004, 999999.5, 1234.5, 100.0, float("inf"), float("-inf"), float("nan")])
        elif k < 0.55: x = round(rng.uniform(-1e4, 1e4), rng.randint(0, 4)) + rng.choice([0, 0.5, 0.005])
        elif k < 0.8: x = rng.choice([1, -1]) * 10 ** rng.uniform(-8, 20)
        else: x = rng.choice([1, -1]) * rng.randint(0, 10**7) / 10 ** rng.randint(0, 7)
        try:
            format(x, s)
        except ValueError:
            if rng.random() < 0.2: return (x, s)
            continue
        return (x, s)

TASKS.update({
    "emph": dict(func="render", banned=[r"markdown|mistune|commonmark"], spec=EMPH_SPEC, ref=emph_ref, gen=emph_gen, n=1500),
    "ffmt": dict(func="ffmt", banned=[r"(?<![\w.])format\(", r"__format__", r"\.format\(", r"\b(import|from) decimal\b|Decimal\(", r"""\{[^{}'"]*:[^{}'"]*\}"""], spec=FFMT_SPEC, ref=ffmt_ref, gen=ffmt_gen, n=1500),
})
VHARD = ["emph", "ffmt"]
