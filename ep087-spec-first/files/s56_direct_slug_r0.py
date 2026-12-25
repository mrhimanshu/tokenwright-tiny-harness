"""Slug generation for blog post URLs."""

import unicodedata

MAX_LENGTH = 50

_APOSTROPHES = "'\u2019\u2018\u201b\u02bc\uff07\u00b4`"

_TRANSLATION = str.maketrans({
    **dict.fromkeys(_APOSTROPHES, ""),
    "&": " and ",
    "\uff06": " and ",
    "ß": "ss",
    "ø": "o",
    "ł": "l",
    "đ": "d",
    "ð": "d",
    "ħ": "h",
    "ŧ": "t",
    "ı": "i",
    "æ": "ae",
    "œ": "oe",
    "þ": "th",
})


def _strip_accents(text: str) -> str:
    """Remove accents from Latin and Greek letters, leaving other scripts intact."""
    result = []
    strip_marks = False
    for char in unicodedata.normalize("NFD", text):
        if unicodedata.category(char).startswith("M"):
            if strip_marks:
                continue
        else:
            strip_marks = unicodedata.name(char, "").startswith(("LATIN", "GREEK"))
        result.append(char)
    return unicodedata.normalize("NFC", "".join(result))


def _split_words(text: str) -> list[str]:
    """Split text into runs of letters and digits (with any attached marks)."""
    words = []
    current = ""
    for char in text:
        is_mark = unicodedata.category(char).startswith("M")
        if char.isalpha() or char.isdigit() or (is_mark and current):
            current += char
        elif current:
            words.append(current)
            current = ""
    if current:
        words.append(current)
    return words


def _truncate(slug: str) -> str:
    """Limit the slug to MAX_LENGTH, cutting between words where possible."""
    if len(slug) <= MAX_LENGTH:
        return slug
    # A hyphen at index MAX_LENGTH means the first MAX_LENGTH characters fit exactly.
    cut = slug.rfind("-", 0, MAX_LENGTH + 1)
    return slug[:cut] if cut > 0 else slug[:MAX_LENGTH]


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for title that does not appear in existing."""
    # Strip accents before translating, so that letters such as "ǿ" are also mapped.
    text = _strip_accents(title.lower()).translate(_TRANSLATION)
    base = _truncate("-".join(_split_words(text))) or "untitled"

    taken = set(existing)
    slug = base
    number = 2
    while slug in taken:
        slug = f"{base}-{number}"
        number += 1
    return slug
