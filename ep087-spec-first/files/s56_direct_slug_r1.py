"""Slug generation for blog post URLs."""

import unicodedata

MAX_LENGTH = 50

_APOSTROPHES = "'\u2019\u2018\u02bc\u00b4\uff07"

_TRANSLATION = str.maketrans({
    **{ch: None for ch in _APOSTROPHES},
    "&": " and ",
    "\uff06": " and ",
    "ß": "ss",
    "æ": "ae",
    "œ": "oe",
    "ø": "o",
    "ł": "l",
    "đ": "d",
    "ð": "d",
    "ħ": "h",
    "ŧ": "t",
    "þ": "th",
    "ı": "i",
})


def _strip_accents(text: str) -> str:
    """Remove accents from Latin and Greek letters, leaving other scripts intact."""
    result = []
    strip_marks = False
    for ch in unicodedata.normalize("NFD", text):
        if unicodedata.category(ch).startswith("M"):
            if strip_marks:
                continue
        else:
            strip_marks = unicodedata.name(ch, "").startswith(("LATIN", "GREEK"))
        result.append(ch)
    return unicodedata.normalize("NFC", "".join(result))


def _truncate(slug: str) -> str:
    """Shorten to MAX_LENGTH, preferring to cut between words."""
    if len(slug) <= MAX_LENGTH:
        return slug
    # Include one extra character: a hyphen there means the last word fits.
    cut = slug.rfind("-", 0, MAX_LENGTH + 1)
    return slug[:cut] if cut > 0 else slug[:MAX_LENGTH]


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for title that does not appear in existing."""
    # Strip accents before translating, so that e.g. "ǽ" also becomes "ae".
    text = _strip_accents(title.lower()).translate(_TRANSLATION)

    cleaned = "".join(
        ch if ch.isalpha() or ch.isdigit()
        or unicodedata.category(ch).startswith("M")
        else " "
        for ch in text
    )
    slug = _truncate("-".join(cleaned.split())) or "untitled"

    taken = set(existing)
    candidate = slug
    number = 2
    while candidate in taken:
        candidate = f"{slug}-{number}"
        number += 1
    return candidate
