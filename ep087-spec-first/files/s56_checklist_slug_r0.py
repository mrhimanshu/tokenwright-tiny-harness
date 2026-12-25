"""Generate URL slugs for blog post titles."""

import unicodedata

_MAX_LENGTH = 50

_APOSTROPHES = "'\u2019\u2018\u201b\u02bc\uff07"

_REPLACEMENTS = str.maketrans({
    **dict.fromkeys(_APOSTROPHES, ""),
    "&": " and ",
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


def _normalize(text: str) -> str:
    """Lowercase, strip accents and apply the special replacements."""
    kept = []
    strip_marks = False
    for char in unicodedata.normalize("NFD", text.lower()):
        if unicodedata.category(char).startswith("M"):
            if strip_marks:
                continue
        else:
            name = unicodedata.name(char, "")
            strip_marks = name.startswith(("LATIN", "GREEK"))
        kept.append(char)
    # Recompose first, then translate, so accented forms like "ǿ" are
    # already reduced to their base letter before the table is applied.
    return unicodedata.normalize("NFC", "".join(kept)).translate(_REPLACEMENTS)


def _split_words(text: str) -> list[str]:
    """Split text into runs of letters and digits."""
    chars = []
    in_word = False
    for char in text:
        is_mark = unicodedata.category(char).startswith("M")
        # A mark belongs to a word only if it follows a letter or digit.
        in_word = char.isalpha() or char.isdecimal() or (is_mark and in_word)
        chars.append(char if in_word else " ")
    return "".join(chars).split()


def _truncate(slug: str) -> str:
    """Limit the slug length, preferring to cut at a hyphen."""
    if len(slug) <= _MAX_LENGTH:
        return slug
    # Include one extra character: a hyphen there means the word fits exactly.
    cut = slug.rfind("-", 0, _MAX_LENGTH + 1)
    return slug[:cut] if cut != -1 else slug[:_MAX_LENGTH]


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for title that is not already in existing."""
    base = _truncate("-".join(_split_words(_normalize(title)))) or "untitled"

    taken = set(existing)
    slug = base
    number = 2
    while slug in taken:
        slug = f"{base}-{number}"
        number += 1
    return slug
