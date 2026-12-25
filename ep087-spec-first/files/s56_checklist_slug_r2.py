"""Create URL slugs for blog post titles."""

import unicodedata

MAX_LENGTH = 50

_APOSTROPHES = "'\u2018\u2019\u201b\u02bc\uff07"

_REPLACEMENTS = str.maketrans({
    **dict.fromkeys(_APOSTROPHES, None),
    "&": " and ",
    "ß": "ss",
    # Accented Latin letters that Unicode does not decompose.
    "ø": "o",
    "ł": "l",
    "đ": "d",
    "ħ": "h",
    "ŧ": "t",
})


def _split_words(text: str) -> list[str]:
    """Split text into runs of letters and digits, removing Latin/Greek accents."""
    words: list[str] = []
    current: list[str] = []
    strip_marks = False

    # NFD separates accents from letters without altering digits such as "²".
    for char in unicodedata.normalize("NFD", text):
        if char.isalpha() or char.isdigit():
            current.append(char)
            strip_marks = unicodedata.name(char, "").startswith(("LATIN", "GREEK"))
        elif current and unicodedata.category(char).startswith("M"):
            # Marks in other scripts are part of the word and must be kept.
            if not strip_marks:
                current.append(char)
        elif current:
            words.append("".join(current))
            current = []

    if current:
        words.append("".join(current))
    return words


def _truncate(slug: str) -> str:
    """Limit the length, cutting between words whenever possible."""
    if len(slug) <= MAX_LENGTH:
        return slug
    # A hyphen at index MAX_LENGTH means the preceding word fits exactly.
    cut = slug.rfind("-", 0, MAX_LENGTH + 1)
    return slug[:cut] if cut != -1 else slug[:MAX_LENGTH]


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for title that does not appear in existing."""
    text = title.lower().translate(_REPLACEMENTS)
    # Recompose before measuring the length.
    slug = unicodedata.normalize("NFC", "-".join(_split_words(text)))
    slug = _truncate(slug) or "untitled"

    taken = set(existing)
    candidate = slug
    number = 2
    while candidate in taken:
        candidate = f"{slug}-{number}"
        number += 1
    return candidate
