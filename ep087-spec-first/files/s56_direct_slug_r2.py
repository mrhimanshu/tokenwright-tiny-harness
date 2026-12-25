import unicodedata

_APOSTROPHES = "'’‘‛ʼʹ′＇`´"

# Letters that Unicode does not decompose into a base letter plus an accent,
# along with the apostrophes (deleted) and ampersands (spelled out).
_TRANSLATIONS = str.maketrans({
    **{char: None for char in _APOSTROPHES},
    "&": " and ",
    "＆": " and ",
    "ß": "ss",
    "ẞ": "ss",
    "æ": "ae",
    "Æ": "ae",
    "œ": "oe",
    "Œ": "oe",
    "ø": "o",
    "Ø": "o",
    "ł": "l",
    "Ł": "l",
    "đ": "d",
    "Đ": "d",
    "ð": "d",
    "Ð": "d",
    "þ": "th",
    "Þ": "th",
    "ħ": "h",
    "Ħ": "h",
    "ŧ": "t",
    "Ŧ": "t",
    "ı": "i",
})

_MAX_LENGTH = 50


def _words(title: str) -> list[str]:
    """Split a title into lowercase words with Latin accents removed."""
    text = unicodedata.normalize("NFC", title).translate(_TRANSLATIONS)
    # Expand compatibility letters such as ligatures and full-width letters.
    text = "".join(
        unicodedata.normalize("NFKC", c) if c.isalpha() else c for c in text
    )

    chars = []
    base = ""  # the most recent letter or digit in the current word
    for char in unicodedata.normalize("NFD", text.lower()):
        if char.isalpha() or char.isdecimal():
            base = char
            chars.append(char)
        elif unicodedata.category(char).startswith("M") and base:
            # Drop accents on Latin and Greek letters. In other scripts,
            # combining marks are an essential part of the word.
            name = unicodedata.name(base, "")
            if not name.startswith(("LATIN", "GREEK")):
                chars.append(char)
        else:
            base = ""
            chars.append(" ")

    return unicodedata.normalize("NFC", "".join(chars)).translate(
        _TRANSLATIONS
    ).split()


def _truncate(slug: str) -> str:
    """Limit the slug length, cutting between words where possible."""
    if len(slug) <= _MAX_LENGTH:
        return slug
    # Searching one past the limit finds a word that ends exactly on it.
    cut = slug.rfind("-", 0, _MAX_LENGTH + 1)
    return slug[:cut] if cut > 0 else slug[:_MAX_LENGTH]


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for title that does not appear in existing."""
    base = _truncate("-".join(_words(title))) or "untitled"
    taken = set(existing)

    slug = base
    number = 2
    while slug in taken:
        slug = f"{base}-{number}"
        number += 1
    return slug
