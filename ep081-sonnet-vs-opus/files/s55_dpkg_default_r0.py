def _order(c: str) -> int:
    if c == "":
        return 0
    if c == "~":
        return -1
    if c.isdigit():
        return 0
    if c.isalpha() and c.isascii():
        return ord(c)
    return ord(c) + 256


def _isdigit(c: str) -> bool:
    return c != "" and c in "0123456789"


def _verrevcmp(a: str, b: str) -> int:
    i = j = 0
    la, lb = len(a), len(b)
    while i < la or j < lb:
        while (i < la and not _isdigit(a[i])) or (j < lb and not _isdigit(b[j])):
            ac = _order(a[i] if i < la else "")
            bc = _order(b[j] if j < lb else "")
            if ac != bc:
                return -1 if ac < bc else 1
            i += 1
            j += 1
        while i < la and a[i] == "0":
            i += 1
        while j < lb and b[j] == "0":
            j += 1
        first_diff = 0
        while i < la and _isdigit(a[i]) and j < lb and _isdigit(b[j]):
            if first_diff == 0:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1
        if i < la and _isdigit(a[i]):
            return 1
        if j < lb and _isdigit(b[j]):
            return -1
        if first_diff:
            return -1 if first_diff < 0 else 1
    return 0


def _parse(v: str):
    v = v.strip()
    epoch = 0
    idx = v.find(":")
    if idx >= 0:
        pre = v[:idx]
        if pre == "" or all(ch in "0123456789" for ch in pre):
            epoch = int(pre) if pre else 0
            v = v[idx + 1:]
    h = v.rfind("-")
    if h >= 0:
        upstream, rev = v[:h], v[h + 1:]
    else:
        upstream, rev = v, ""
    return epoch, upstream, rev


def compare(a: str, b: str) -> int:
    ea, ua, ra = _parse(a)
    eb, ub, rb = _parse(b)
    if ea != eb:
        return -1 if ea < eb else 1
    r = _verrevcmp(ua, ub)
    if r:
        return r
    return _verrevcmp(ra, rb)
