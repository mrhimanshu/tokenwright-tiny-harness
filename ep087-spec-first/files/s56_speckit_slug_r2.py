"""Turn blog post titles into unique, readable URL slugs."""

import re
import unicodedata

_MAX_LENGTH = 50
_FALLBACK = "untitled"

# Letters that NFD normalization does not split into a base letter and a mark.
_SPECIAL_LETTERS = str.maketrans(
    {
        "ß": "ss",
        "ø": "o",
        "ł": "l",
        "đ": "d",
        "æ": "ae",
        "œ": "oe",
    }
)

# Straight, left and right single quotes, and the modifier apostrophe.
_APOSTROPHES = str.maketrans("", "", "'\u2018\u2019\u02bc")

_SEPARATORS = re.compile(r"[^a-z0-9]+")


def _normalize(title: str) -> str:
    """Convert a title to hyphen-separated words, without a length limit."""
    text = unicodedata.normalize("NFD", title.lower())
    text = "".join(
        char for char in text if not unicodedata.category(char).startswith("M")
    )
    text = text.translate(_SPECIAL_LETTERS)
    text = text.translate(_APOSTROPHES)
    text = text.replace("&", " and ")
    return _SEPARATORS.sub("-", text).strip("-")


def _shorten(slug: str) -> str:
    """Limit a slug to 50 characters, cutting between words if possible."""
    if len(slug) <= _MAX_LENGTH:
        return slug
    # Include index 50, so a word ending exactly at the limit is kept.
    cut = slug.rfind("-", 0, _MAX_LENGTH + 1)
    return slug[:cut] if cut != -1 else slug[:_MAX_LENGTH]


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for ``title`` that is not in ``existing``.

    The slug contains only ``a-z``, ``0-9`` and single interior hyphens.
    Its base is at most 50 characters; a uniqueness suffix such as ``-2``
    does not count toward that limit. If nothing usable remains in the
    title, the base is ``untitled``.

    ``existing`` is not modified. The caller must record the returned slug.
    """
    base = _shorten(_normalize(title)) or _FALLBACK
    taken = set(existing)

    slug = base
    number = 2
    while slug in taken:
        slug = f"{base}-{number}"
        number += 1
    return slug
