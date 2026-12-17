"""EP070 lab tasks: 12 small Python functions, each with a typed spec, a reference solution and hidden tests.
Every hidden test maps 1:1 to a rule written in the typed spec (lesson EP063: never test what the spec doesn't say).
Tests: (args_tuple, expected) or (args_tuple, "RAISES:ValueError")."""

TASKS = [
 dict(id="bytes", fn="format_bytes", spec="""Write a Python function `format_bytes(n: int) -> str`.
- Use binary units (powers of 1024) with these exact labels: B, KiB, MiB, GiB, TiB.
- Pick the largest unit where the value is at least 1. Values of 1024 TiB or more stay in TiB.
- Bytes are shown as a whole number: `512 B`, `0 B`.
- Every other unit is shown with exactly one decimal: `1.5 KiB`, `1.0 MiB`.
- A single space between number and label.
- Negative input raises ValueError.""",
  ref='''
def format_bytes(n):
    if n < 0: raise ValueError("negative")
    if n < 1024: return f"{n} B"
    v = float(n)
    for u in ["KiB", "MiB", "GiB", "TiB"]:
        v /= 1024
        if v < 1024 or u == "TiB": return f"{v:.1f} {u}"
''',
  tests=[((0,), "0 B"), ((512,), "512 B"), ((1536,), "1.5 KiB"), ((1048576,), "1.0 MiB"), ((5 * 1024**3,), "5.0 GiB"),
         ((2048 * 1024**4,), "2048.0 TiB"), ((-1,), "RAISES:ValueError")]),

 dict(id="duration", fn="parse_duration", spec="""Write a Python function `parse_duration(s: str) -> int` that returns a number of seconds.
- The input is one or more parts like `2d`, `3h`, `15m`, `45s` (d = days, h = hours, m = minutes, s = seconds), e.g. `1h30m` or `2d 4h`.
- Spaces between parts are allowed and ignored. Units are lowercase only.
- Each unit may appear at most once, and units must come in the order d, h, m, s.
- An empty string, an unknown unit, a part without a number, or a repeated/out-of-order unit raises ValueError.""",
  ref='''
import re
def parse_duration(s):
    t = s.replace(" ", "")
    m = re.fullmatch(r"(?:(\\d+)d)?(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?", t)
    if not t or not m: raise ValueError(s)
    d, h, mi, se = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se
''',
  tests=[(("45s",), 45), (("1h30m",), 5400), (("2d 4h",), 187200), (("1d2h3m4s",), 93784), (("",), "RAISES:ValueError"),
         (("5x",), "RAISES:ValueError"), (("30m1h",), "RAISES:ValueError"), (("h",), "RAISES:ValueError"), (("3H",), "RAISES:ValueError")]),

 dict(id="slug", fn="slugify", spec="""Write a Python function `slugify(title: str) -> str`.
- Lowercase the text.
- Every run of characters that are not a-z or 0-9 becomes a single hyphen `-`.
- No hyphen at the start or the end.
- Cut the result to at most 40 characters, then remove any hyphen left at the end.
- If nothing is left, return the string `untitled`.""",
  ref='''
import re
def slugify(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    s = s[:40].rstrip("-")
    return s or "untitled"
''',
  tests=[(("Hello, World!",), "hello-world"), (("  C++ & Rust: 2026 ",), "c-rust-2026"), (("!!!",), "untitled"),
         (("a" * 39 + " bcd",), "a" * 39), (("Ünïcode Test",), "n-code-test"), (("",), "untitled")]),

 dict(id="mask", fn="mask_email", spec="""Write a Python function `mask_email(addr: str) -> str`.
- Keep the first character of the part before the `@`, replace the rest of that part with exactly three asterisks `***` (always three, whatever its length), and keep the `@` and the domain unchanged.
- Example: `jane.doe@example.com` -> `j***@example.com`, `x@ab.io` -> `x***@ab.io`.
- If the address doesn't contain exactly one `@`, or either side of it is empty, raise ValueError.""",
  ref='''
def mask_email(addr):
    if addr.count("@") != 1: raise ValueError(addr)
    local, dom = addr.split("@")
    if not local or not dom: raise ValueError(addr)
    return local[0] + "***@" + dom
''',
  tests=[(("jane.doe@example.com",), "j***@example.com"), (("x@ab.io",), "x***@ab.io"), (("Bob_99@mail.co.uk",), "B***@mail.co.uk"),
         (("no-at-sign.com",), "RAISES:ValueError"), (("a@b@c",), "RAISES:ValueError"), (("@example.com",), "RAISES:ValueError")]),

 dict(id="kv", fn="parse_kv", spec="""Write a Python function `parse_kv(line: str) -> dict` that parses a settings line like `host=db1; port=5432; name="a;b"`.
- Pairs are separated by semicolons `;`. Each pair is `key=value`, split at the first `=`.
- Strip spaces around keys and values.
- A value wrapped in double quotes keeps its content without the quotes, and a semicolon inside double quotes does not split pairs.
- Empty segments (e.g. a trailing `;`) are ignored.
- If a key appears twice, the last value wins. Values stay strings.""",
  ref='''
def parse_kv(line):
    parts, cur, q = [], "", False
    for ch in line:
        if ch == '"': q = not q
        if ch == ";" and not q:
            parts.append(cur); cur = ""
        else: cur += ch
    parts.append(cur)
    out = {}
    for p in parts:
        if not p.strip(): continue
        k, v = p.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == '"' and v[-1] == '"': v = v[1:-1]
        out[k] = v
    return out
''',
  tests=[(("host=db1; port=5432",), {"host": "db1", "port": "5432"}), (('name="a;b"; x=1;',), {"name": "a;b", "x": "1"}),
         (("a=1;a=2",), {"a": "2"}), (("url=http://x?a=b",), {"url": "http://x?a=b"}), ((" k = v ;;",), {"k": "v"})]),

 dict(id="hex", fn="rgb_to_hex", spec="""Write a Python function `rgb_to_hex(r: int, g: int, b: int) -> str`.
- Return the colour as `#RRGGBB`: a hash sign followed by six UPPERCASE hex digits, two per channel.
- Values below 0 become 0 and values above 255 become 255 (clamp them; don't raise).
- Example: `rgb_to_hex(255, 128, 0)` -> `#FF8000`.""",
  ref='''
def rgb_to_hex(r, g, b):
    c = lambda v: max(0, min(255, int(v)))
    return "#%02X%02X%02X" % (c(r), c(g), c(b))
''',
  tests=[((255, 128, 0), "#FF8000"), ((0, 0, 0), "#000000"), ((10, 11, 12), "#0A0B0C"), ((300, -5, 171), "#FF00AB")]),

 dict(id="movavg", fn="moving_average", spec="""Write a Python function `moving_average(xs: list[float], window: int) -> list`.
- Trailing moving average: position i is the mean of xs[i-window+1 .. i].
- The output has the same length as xs; the first window-1 positions are None.
- window must be at least 1, otherwise raise ValueError. If window is larger than len(xs), every position is None.
- Round each average to 2 decimal places.""",
  ref='''
def moving_average(xs, window):
    if window < 1: raise ValueError(window)
    out = []
    for i in range(len(xs)):
        out.append(None if i < window - 1 else round(sum(xs[i - window + 1:i + 1]) / window, 2))
    return out
''',
  tests=[(([1, 2, 3, 4], 2), [None, 1.5, 2.5, 3.5]), (([1, 2, 4], 3), [None, None, 2.33]), (([5, 6], 1), [5.0, 6.0]),
         (([1, 2], 5), [None, None]), (([1, 2], 0), "RAISES:ValueError")]),

 dict(id="camel", fn="snake_to_camel", spec="""Write a Python function `snake_to_camel(name: str) -> str` that turns snake_case into camelCase.
- `user_id` -> `userId`, `http_response_code` -> `httpResponseCode`.
- Leading underscores are kept as they are: `_private_var` -> `_privateVar`, `__init` -> `__init`.
- Several underscores in a row inside the name count as one: `a__b` -> `aB`.
- Trailing underscores are dropped. The first word keeps its case; later words get their first letter uppercased and the rest unchanged.""",
  ref='''
import re
def snake_to_camel(name):
    lead = re.match(r"_*", name).group(0)
    words = [w for w in name[len(lead):].split("_") if w]
    if not words: return lead
    return lead + words[0] + "".join(w[0].upper() + w[1:] for w in words[1:])
''',
  tests=[(("user_id",), "userId"), (("http_response_code",), "httpResponseCode"), (("_private_var",), "_privateVar"),
         (("__init",), "__init"), (("a__b",), "aB"), (("trailing_",), "trailing"), (("get_HTTP_url",), "getHTTPUrl")]),

 dict(id="roman", fn="to_roman", spec="""Write a Python function `to_roman(n: int) -> str`.
- Convert n to Roman numerals in LOWERCASE letters (i, v, x, l, c, d, m), using subtractive pairs like iv, ix, xl, xc, cd, cm.
- Only 1 to 3999 inclusive are allowed; anything else raises ValueError.""",
  ref='''
def to_roman(n):
    if not 1 <= n <= 3999: raise ValueError(n)
    vals = [(1000,"m"),(900,"cm"),(500,"d"),(400,"cd"),(100,"c"),(90,"xc"),(50,"l"),(40,"xl"),(10,"x"),(9,"ix"),(5,"v"),(4,"iv"),(1,"i")]
    s = ""
    for v, r in vals:
        while n >= v: s += r; n -= v
    return s
''',
  tests=[((4,), "iv"), ((1994,), "mcmxciv"), ((3999,), "mmmcmxcix"), ((0,), "RAISES:ValueError"), ((4000,), "RAISES:ValueError")]),

 dict(id="wrap", fn="wrap_words", spec="""Write a Python function `wrap_words(text: str, width: int) -> list[str]`.
- Split text on any whitespace and pack the words greedily into lines of at most `width` characters, words joined by single spaces.
- A word longer than `width` is cut into pieces of exactly `width` characters (the last piece may be shorter); each piece is its own line.
- Never return empty strings. Empty or all-whitespace text returns an empty list.""",
  ref='''
def wrap_words(text, width):
    lines, cur = [], ""
    for w in text.split():
        pieces = [w[i:i + width] for i in range(0, len(w), width)] if len(w) > width else [w]
        for p in pieces:
            if len(p) == width and len(w) > width:
                if cur: lines.append(cur); cur = ""
                lines.append(p); continue
            if not cur: cur = p
            elif len(cur) + 1 + len(p) <= width: cur += " " + p
            else: lines.append(cur); cur = p
    if cur: lines.append(cur)
    return lines
''',
  tests=[(("the quick brown fox", 10), ["the quick", "brown fox"]), (("abcdefghij", 4), ["abcd", "efgh", "ij"]),
         (("   ", 5), []), (("a bb ccc", 3), ["a", "bb", "ccc"])]),

 dict(id="semver", fn="compare_versions", spec="""Write a Python function `compare_versions(a: str, b: str) -> int` that returns -1 if a < b, 0 if equal, 1 if a > b.
- Versions are dot-separated numbers like `1.10.0`; compare part by part as integers (so `1.10` > `1.9`).
- Missing parts count as 0: `1.0` equals `1.0.0`.
- An optional pre-release suffix after a hyphen, like `1.0.0-beta`, sorts BEFORE the same version without a suffix. Two suffixes on the same version are compared as plain strings.""",
  ref='''
def compare_versions(a, b):
    def split(v):
        core, _, pre = v.partition("-")
        return [int(x) for x in core.split(".")], pre
    (ca, pa), (cb, pb) = split(a), split(b)
    n = max(len(ca), len(cb))
    ca += [0] * (n - len(ca)); cb += [0] * (n - len(cb))
    if ca != cb: return -1 if ca < cb else 1
    if pa == pb: return 0
    if not pa: return 1
    if not pb: return -1
    return -1 if pa < pb else 1
''',
  tests=[(("1.10.0", "1.9"), 1), (("1.0", "1.0.0"), 0), (("1.0.0-beta", "1.0.0"), -1), (("2.0.0", "2.0.0-rc1"), 1),
         (("1.0.0-alpha", "1.0.0-beta"), -1), (("0.9", "1.0"), -1)]),

 dict(id="luhn", fn="luhn_valid", spec="""Write a Python function `luhn_valid(number: str) -> bool` that checks a card-style number with the Luhn checksum.
- Spaces and hyphens `-` are ignored.
- Any other non-digit character makes it invalid (return False, don't raise).
- Fewer than 2 digits is invalid.
- Otherwise, from the rightmost digit, double every second digit, subtract 9 from any result above 9, sum everything; valid if the sum is a multiple of 10.""",
  ref='''
def luhn_valid(number):
    s = number.replace(" ", "").replace("-", "")
    if len(s) < 2 or not s.isdigit() or not s.isascii(): return False
    tot = 0
    for i, ch in enumerate(reversed(s)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9: d -= 9
        tot += d
    return tot % 10 == 0
''',
  tests=[(("4539 1488 0343 6467",), True), (("4539-1488-0343-6468",), False), (("79927398713",), True), (("0",), False),
         (("1234a",), False), (("00",), True)]),
]
