"""Blog post URL slug generation.

Public API:
    slugify(title: str, existing=()) -> str

Rules, applied in order:
    1. Lowercase the title.
    2. Replace "ß" with "ss".
    3. Delete apostrophes (' and U+2019) with no gap.
    4. Replace "&" with the word "and", separated by hyphens.
    5. Decompose accented letters (NFD) and drop combining marks.
    6. Collapse every run of characters outside [a-z0-9] into one hyphen,
       and strip leading and trailing hyphens.
    7. Use "untitled" if nothing remains.
    8. Limit the base slug to 50 characters, cutting at the last hyphen that
       fits, or hard-cutting at 50 if the first word alone is longer.
    9. If the base is in `existing`, append "-2", "-3", ... until free.
       The suffix is not counted toward the 50-character limit.

Standard library only. No side effects at import time.
"""

import re
import unicodedata

MAX_BASE_LENGTH = 50
FALLBACK_SLUG = "untitled"

_APOSTROPHE_RE = re.compile("['\u2019]")
_SEPARATOR_RE = re.compile(r"[^a-z0-9]+")


def _normalize(title: str) -> str:
    """Return the unbounded base slug. May be empty; never has edge hyphens."""
    s = title.lower()
    s = s.replace("\u00df", "ss")  # German sharp s (capital U+1E9E lowers to U+00DF)
    s = _APOSTROPHE_RE.sub("", s)  # apostrophes vanish without a gap
    s = s.replace("&", " and ")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c)[0] != "M")
    s = _SEPARATOR_RE.sub("-", s)
    return s.strip("-")


def _truncate(slug: str) -> str:
    """Trim a base slug to at most MAX_BASE_LENGTH characters at a word boundary."""
    if len(slug) <= MAX_BASE_LENGTH:
        return slug
    # A hyphen at index i <= 50 leaves a prefix of length i <= 50.
    cut = slug.rfind("-", 0, MAX_BASE_LENGTH + 1)
    if cut != -1:
        # cut > 0 because the slug has no leading hyphen. The character before
        # the hyphen is alphanumeric because runs of hyphens are collapsed.
        return slug[:cut]
    # No usable hyphen: the first word alone is longer than the limit.
    return slug[:MAX_BASE_LENGTH]


def slugify(title: str, existing=()) -> str:
    """Return a unique, URL-safe slug for a blog post title.

    Args:
        title: The post title. Any Unicode text.
        existing: Slugs already in use. Any iterable of strings. Comparison is
            exact and case-sensitive. A single string is treated as one slug.
            The collection is never modified.

    Returns:
        A lowercase slug of [a-z0-9] runs joined by single hyphens. The base
        part is at most 50 characters, or "untitled" when nothing usable
        remains. If the base is taken, "-2", "-3", ... is appended, starting
        from the lowest free number.
    """
    if existing is None:
        existing = ()
    elif isinstance(existing, str):
        existing = (existing,)

    taken = set(existing)
    base = _truncate(_normalize(title)) or FALLBACK_SLUG

    if base not in taken:
        return base

    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"
