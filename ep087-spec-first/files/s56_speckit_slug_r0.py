"""Turn blog post titles into unique, readable URL slugs."""

import re
import unicodedata

_MAX_LENGTH = 50
_FALLBACK = "untitled"

# Applied after lowercasing and NFD decomposition.
_TRANSLATIONS = str.maketrans(
    {
        "ß": "ss",
        "ø": "o",
        "ł": "l",
        "đ": "d",
        "ð": "d",
        "æ": "ae",
        "œ": "oe",
        "þ": "th",
        "&": " and ",
        "'": None,
        "\u2019": None,  # right single quotation mark
        "\u2018": None,  # left single quotation mark
        "\u02bc": None,  # modifier letter apostrophe
    }
)


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for ``title`` that is not in ``existing``.

    The slug consists of lowercase ASCII words and digits joined by single
    hyphens. It is limited to 50 characters, cut between words where possible,
    and is "untitled" if nothing usable remains. If it is already taken, the
    first free suffix "-2", "-3", ... is added. The suffix does not count
    toward the length limit. ``existing`` is not modified.
    """
    decomposed = unicodedata.normalize("NFD", title.lower())
    unaccented = "".join(
        char for char in decomposed
        if not unicodedata.category(char).startswith("M")
    )
    words = re.findall(r"[a-z0-9]+", unaccented.translate(_TRANSLATIONS))
    slug = "-".join(words)

    if len(slug) > _MAX_LENGTH:
        # Include index 50 so a word ending exactly at the limit is kept.
        cut = slug.rfind("-", 0, _MAX_LENGTH + 1)
        slug = slug[:cut] if cut != -1 else slug[:_MAX_LENGTH]

    base = slug or _FALLBACK
    taken = set(existing)
    candidate = base
    number = 2
    while candidate in taken:
        candidate = f"{base}-{number}"
        number += 1
    return candidate
