"""Blog post URL slug generation.

Public API:
    slugify(title: str, existing=()) -> str

Standard library only (Python 3.11).
"""

import re
import unicodedata

_MAX_LEN = 50
_FALLBACK = "untitled"
_APOSTROPHES = str.maketrans("", "", "'\u2019")  # straight and typographic
_NON_SLUG = re.compile(r"[^a-z0-9]+")


def _base_slug(title: str) -> str:
    """Return the base slug (before collision handling), at most 50 characters."""
    # "&" is a word, even without surrounding spaces.
    s = title.replace("&", " and ")
    # Apostrophes vanish without leaving a gap.
    s = s.translate(_APOSTROPHES)
    # Lowercase; also maps "ß" and "ẞ" to "ss".
    s = s.casefold()
    # Split accented letters into base letter + combining marks, then drop the marks.
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    # Every run of non-[a-z0-9] becomes one hyphen; no leading or trailing hyphens.
    s = _NON_SLUG.sub("-", s).strip("-")
    # Truncate at the last hyphen at index <= 50, or hard-cut at 50 if there is none.
    if len(s) > _MAX_LEN:
        cut = s.rfind("-", 0, _MAX_LEN + 1)
        s = s[:cut] if cut > 0 else s[:_MAX_LEN]
    return s or _FALLBACK


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for ``title`` that does not collide with ``existing``.

    ``existing`` is any iterable of slug strings. It is read once into a private
    set and is never modified. If the base slug is taken, the first free
    ``-N`` candidate (N >= 2) is returned. The suffix is not counted toward the
    50-character limit.
    """
    base = _base_slug(title)
    taken = set(existing)
    if base not in taken:
        return base
    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"
