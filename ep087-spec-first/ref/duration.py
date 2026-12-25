import re, math
U = {"w": 604800, "week": 604800, "weeks": 604800, "d": 86400, "day": 86400, "days": 86400, "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
     "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60, "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1}
def parse_duration(text):
    t = (text or "").strip().lower()
    if not t: raise ValueError
    if re.fullmatch(r"\d+(\.\d+)?", t): tot = float(t) * 60
    elif re.fullmatch(r"\d+:\d{1,2}(:\d{1,2})?", t):
        p = [int(x) for x in t.split(":")]; tot = p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]
    else:
        parts = re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]+)\s*", t)
        if not parts or re.sub(r"(\d+(?:\.\d+)?)\s*([a-z]+)\s*", "", t): raise ValueError
        tot = 0
        for n, u in parts:
            if u not in U: raise ValueError
            tot += float(n) * U[u]
    r = math.floor(tot + 0.5)
    if r > 30 * 86400: raise ValueError
    return r
def format_duration(s):
    if s == 0: return "0s"
    out = []
    for n, k in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        if s >= k: out.append(f"{s // k}{n}"); s %= k
    return " ".join(out)
