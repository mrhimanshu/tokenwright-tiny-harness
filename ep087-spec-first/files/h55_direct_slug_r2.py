import unicodedata

MAX_LEN = 50
APOSTROPHES = ("'", "\u2019", "\u2018", "\u02bc")


def _base_slug(title: str) -> str:
    s = title.lower()
    s = s.replace("\u00df", "ss")  # German sharp s
    s = s.replace("&", " and ")
    for apo in APOSTROPHES:
        s = s.replace(apo, "")  # vanish without leaving a gap
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))

    out = []
    pending_hyphen = False
    for c in s:
        if c.isalnum():
            if pending_hyphen and out:
                out.append("-")
            pending_hyphen = False
            out.append(c)
        else:
            pending_hyphen = True
    slug = "".join(out)

    if len(slug) > MAX_LEN:
        # Cut at the last hyphen such that the kept part is <= MAX_LEN chars.
        idx = slug.rfind("-", 0, MAX_LEN + 1)
        if idx == -1:
            # First word alone is longer than the limit: hard-cut.
            slug = slug[:MAX_LEN]
        else:
            slug = slug[:idx]
    slug = slug.strip("-")
    return slug


def slugify(title: str, existing=()) -> str:
    base = _base_slug(title)
    if not base:
        base = "untitled"

    taken = set(existing)
    candidate = base
    n = 2
    while candidate in taken:
        candidate = f"{base}-{n}"
        n += 1
    return candidate
