import unicodedata


def _base_slug(title: str) -> str:
    s = title.lower()
    s = s.replace("ß", "ss")
    s = s.replace("&", " and ")
    # Apostrophes vanish without leaving a gap.
    s = s.replace("'", "").replace("\u2019", "")
    # Decompose accented letters and drop the combining marks,
    # so "é" becomes "e" without introducing a separator.
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")

    out = []
    for c in s:
        if c.isalnum():
            out.append(c)
        elif out and out[-1] != "-":
            # Any run of non-alphanumeric characters becomes one hyphen.
            out.append("-")
    slug = "".join(out).strip("-")

    if len(slug) > 50:
        # Cut at the last hyphen that leaves the result within 50 characters.
        window = slug[:51]
        h = window.rfind("-")
        if h > 0:
            slug = slug[:h]
        else:
            # The first word alone exceeds 50 characters: hard-cut.
            slug = slug[:50]
        slug = slug.rstrip("-")

    return slug or "untitled"


def slugify(title: str, existing=()) -> str:
    base = _base_slug(title)
    taken = set(existing)
    if base not in taken:
        return base
    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"
