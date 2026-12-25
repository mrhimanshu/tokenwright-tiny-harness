import unicodedata

MAX_LEN = 50
APOSTROPHES = "'\u2019\u2018\u02bc"


def _words(title: str) -> list[str]:
    """Normalize the title and split it into word tokens."""
    s = title.lower().replace("\u00df", "ss")  # German sharp s -> "ss"
    # Decompose accented letters, then drop the combining marks (é -> e).
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("&", " and ")
    # Apostrophes vanish without leaving a gap.
    for a in APOSTROPHES:
        s = s.replace(a, "")

    words: list[str] = []
    cur: list[str] = []
    for c in s:
        if c.isalnum():
            cur.append(c)
        elif cur:
            words.append("".join(cur))
            cur = []
    if cur:
        words.append("".join(cur))
    return words


def _base_slug(title: str) -> str:
    words = _words(title)
    if not words:
        return "untitled"

    # Take as many whole words as fit within MAX_LEN, joined by hyphens.
    base = ""
    for w in words:
        cand = w if not base else base + "-" + w
        if len(cand) <= MAX_LEN:
            base = cand
        else:
            break

    if not base:
        # The first word alone is longer than the limit: hard-cut it.
        base = words[0][:MAX_LEN]
    return base


def slugify(title: str, existing=()) -> str:
    taken = set(existing)
    base = _base_slug(title)
    if base not in taken:
        return base
    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"
