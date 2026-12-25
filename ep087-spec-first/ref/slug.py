import re, unicodedata
def slugify(title, existing=()):
    t = title.replace("ß", "ss").replace("&", " and ").replace("'", "").replace("\u2019", "")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    if len(s) > 50:
        cut = s[:51]
        i = cut.rfind("-")
        s = s[:i] if i > 0 else s[:50]
        s = s.strip("-")
    s = s or "untitled"
    ex = set(existing); base = s; n = 2
    while s in ex: s = f"{base}-{n}"; n += 1
    return s
