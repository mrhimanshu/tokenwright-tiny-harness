"""Create URL slugs for blog post titles."""

import unicodedata

MAX_LENGTH = 50

# Apostrophes and the characters commonly typed in their place.
_APOSTROPHES = "'\u2018\u2019\u201b\u02bc\uff07\u00b4`"

# Applied after lowercasing. The stroked letters have no Unicode
# decomposition, so they need explicit replacements.
_EXTRA_LETTERS = {
    "ß": "ss",
    "&": " and ",
    "ø": "o",
    "ł": "l",
    "đ": "d",
    "ħ": "h",
    "ŧ": "t",
    "ı": "i",
}

_TRANSLATION = str.maketrans(
    {**_EXTRA_LETTERS, **{char: None for char in _APOSTROPHES}}
)


def _split_words(text: str) -> list[str]:
    """Split text into runs of letters and digits, removing accents."""
    # NFD must come before translation so that letters such as ǿ are handled.
    decomposed = unicodedata.normalize("NFD", text).translate(_TRANSLATION)

    chars = []
    base = ""  # The letter or digit that a following mark belongs to.
    for char in decomposed:
        if unicodedata.category(char).startswith("M"):
            if not base:
                chars.append(" ")
                continue
            name = unicodedata.name(base, "")
            if not (base.isdigit() or name.startswith(("LATIN", "GREEK"))):
                chars.append(char)
        elif char.isalpha() or char.isdigit():
            base = char
            chars.append(char)
        else:
            base = ""
            chars.append(" ")

    return unicodedata.normalize("NFC", "".join(chars)).split()


def _truncate(slug: str) -> str:
    """Shorten a slug to MAX_LENGTH, preferably at a word boundary."""
    if len(slug) <= MAX_LENGTH:
        return slug
    # A hyphen at index MAX_LENGTH means the preceding word fits exactly.
    cut = slug.rfind("-", 0, MAX_LENGTH + 1)
    return slug[:cut] if cut != -1 else slug[:MAX_LENGTH]


def slugify(title: str, existing=()) -> str:
    """Return a slug for title that is not among the existing slugs."""
    slug = _truncate("-".join(_split_words(title.lower()))) or "untitled"

    taken = set(existing)
    candidate = slug
    number = 2
    while candidate in taken:
        candidate = f"{slug}-{number}"
        number += 1
    return candidate
