import unicodedata

_APOSTROPHES = frozenset("'\u2018\u2019\u02bc\u00b4")
_SLUG_LIMIT = 50


def _base_slug(title: str) -> str:
    """Normalize a title into a hyphen-separated slug with no length limit."""
    s = unicodedata.normalize("NFKD", title).casefold()
    s = s.replace("&", " and ")
    s = "".join(ch for ch in s if ch not in _APOSTROPHES)

    buf = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat in ("Mn", "Mc"):
            # Combining/spacing marks attach to the preceding letter; drop them.
            continue
        if cat[0] == "L" or cat == "Nd":
            buf.append(ch)
        else:
            buf.append(" ")
    return "-".join("".join(buf).split())


def _truncate(slug: str, limit: int = _SLUG_LIMIT) -> str:
    """Cut at the last hyphen that fits within `limit`; hard-cut if none does."""
    if len(slug) <= limit:
        return slug
    idx = slug[:limit + 1].rfind("-")
    if idx > 0:
        return slug[:idx]
    return slug[:limit].rstrip("-")


def slugify(title: str, existing=()) -> str:
    base = _truncate(_base_slug(title))
    if not base:
        base = "untitled"

    taken = set(existing)
    if base not in taken:
        return base

    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"
