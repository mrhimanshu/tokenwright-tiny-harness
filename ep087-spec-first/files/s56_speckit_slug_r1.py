"""Turn blog post titles into URL slugs."""

import re
import unicodedata

_MAX_LENGTH = 50
_FALLBACK = "untitled"

# Applied after case-folding and accent removal.
_REPLACEMENTS = str.maketrans(
    {
        # Letters that have no Unicode decomposition.
        "ø": "o",
        "ł": "l",
        "đ": "d",
        "æ": "ae",
        "œ": "oe",
        # "&" is a word of its own.
        "&": " and ",
        # Apostrophes vanish without splitting the word.
        "'": None,
        "\u2019": None,  # right single quotation mark
        "\u2018": None,  # left single quotation mark
        "\u02bc": None,  # modifier letter apostrophe
    }
)


def slugify(title: str, existing=()) -> str:
    """Return a URL slug for ``title`` that is not in ``existing``.

    The slug is made of lowercase ASCII letters, digits and single hyphens.
    Accents are removed, "ß" becomes "ss", "&" becomes "and" and apostrophes
    are dropped. Every other run of characters becomes one hyphen.

    The slug is limited to 50 characters, cut between words unless the first
    word alone is longer. An empty result becomes "untitled". If the slug is
    taken, "-2", "-3" and so on is appended; the suffix does not count toward
    the limit. ``existing`` is not modified, although a one-shot iterator
    passed as ``existing`` is consumed.
    """
    # casefold() lowercases and also turns "ß" and "ẞ" into "ss".
    decomposed = unicodedata.normalize("NFD", title.casefold())
    unaccented = "".join(
        char for char in decomposed
        if not unicodedata.category(char).startswith("M")
    )
    text = unaccented.translate(_REPLACEMENTS)
    slug = "-".join(re.findall(r"[a-z0-9]+", text))

    if len(slug) > _MAX_LENGTH:
        # A hyphen at index 50 means a word ends exactly at the limit.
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
