import re
import unicodedata

_MAX_LEN = 50
_FALLBACK = "untitled"
_APOSTROPHES = "'\u2018\u2019\u02bc"
# Letters that NFKD does not decompose into an ASCII base letter.
_SPECIAL = {
    "æ": "ae",
    "œ": "oe",
    "ø": "o",
    "ł": "l",
    "đ": "d",
    "ð": "d",
    "þ": "th",
    "ı": "i",
}
_NON_ALNUM_RUN = re.compile(r"[^a-z0-9]+")


def _base_slug(title: str) -> str:
    text = str(title).lower()
    text = text.replace("ß", "ss")
    text = text.replace("&", " and ")
    for apostrophe in _APOSTROPHES:
        text = text.replace(apostrophe, "")
    for src, dst in _SPECIAL.items():
        text = text.replace(src, dst)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = _NON_ALNUM_RUN.sub("-", text)
    return text.strip("-")


def _truncate(slug: str, limit: int = _MAX_LEN) -> str:
    if len(slug) <= limit:
        return slug
    # Look for a hyphen at an index in [0, limit]; cutting there keeps whole words.
    cut = slug.rfind("-", 0, limit + 1)
    if cut > 0:
        return slug[:cut]
    # No usable hyphen: the first word alone is too long, so hard-cut.
    return slug[:limit]


def slugify(title: str, existing=()) -> str:
    base = _truncate(_base_slug(title)) or _FALLBACK
    taken = set(existing)
    if base not in taken:
        return base
    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"
