"""Blog post URL slug generation.

Standard library only (re, unicodedata). Public entry point: slugify(title, existing=()).
"""

import re
import unicodedata

_MAX_LEN = 50
_FALLBACK = "untitled"
_APOSTROPHES = ("'", "\u2019")
_NON_SLUG = re.compile(r"[^a-z0-9]+")


def _fold_accents(title: str) -> str:
    """Lowercase and fold accented letters to base letters (FR-002, FR-003).

    NFKD decomposes accented letters and compatibility forms (for example
    fullwidth characters). Combining marks (category M*) are then dropped.
    """
    s = unicodedata.normalize("NFKD", title).lower()
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.category(c).startswith("M"))


def _apply_explicit_rules(text: str) -> str:
    """Apply the explicit rules for ß, &, and apostrophes (FR-004, FR-005, FR-006).

    The text is already lowercased, so capital ẞ has become ß by this point.
    """
    text = text.replace("ß", "ss").replace("ẞ", "ss")
    text = text.replace("&", " and ")
    for mark in _APOSTROPHES:
        text = text.replace(mark, "")
    return text


def _collapse_separators(text: str) -> str:
    """Turn each run of non [a-z0-9] characters into one hyphen and trim the ends
    (FR-007, FR-008, FR-009, FR-010).
    """
    return _NON_SLUG.sub("-", text).strip("-")


def _truncate(slug: str) -> str:
    """Limit the base slug to _MAX_LEN characters at a word boundary (FR-011 to FR-014).

    Cut at the last hyphen whose index is at most _MAX_LEN. If there is none,
    hard-cut at _MAX_LEN. Never leave a trailing hyphen.
    """
    if len(slug) <= _MAX_LEN:
        return slug
    cut = slug.rfind("-", 0, _MAX_LEN + 1)
    slug = slug[:cut] if cut != -1 else slug[:_MAX_LEN]
    return slug.rstrip("-")


def slugify(title: str, existing=()) -> str:
    """Return a unique, URL-safe slug for a blog post title.

    The base slug is at most 50 characters and falls back to "untitled" when
    nothing usable remains (FR-015). If the base is in `existing`, the first
    free candidate among base-2, base-3, ... is returned (FR-018 to FR-020).
    `existing` is only tested for membership and is never modified (FR-016, FR-021).
    """
    base = _truncate(
        _collapse_separators(_apply_explicit_rules(_fold_accents(title)))
    ) or _FALLBACK

    if base not in existing:
        return base

    n = 2
    while f"{base}-{n}" in existing:
        n += 1
    return f"{base}-{n}"
