import re
import unicodedata

_MAX_LEN = 50
_FALLBACK = "untitled"
_APOSTROPHES = "'\u2018\u2019\u02bc"
_NON_SLUG_RUN = re.compile(r"[^a-z0-9]+")


def slugify(title: str, existing=()) -> str:
    # Lowercase first (also maps capital ẞ to ß), then fold German ß.
    s = title.lower().replace("ß", "ss")

    # Decompose accented letters and drop the combining marks (é -> e, ü -> u).
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))

    # Apostrophes vanish without leaving a gap.
    for apostrophe in _APOSTROPHES:
        s = s.replace(apostrophe, "")

    # "&" becomes the word "and", separated from neighbours.
    s = s.replace("&", " and ")

    # Any run of non-[a-z0-9] characters becomes one hyphen; trim the ends.
    s = _NON_SLUG_RUN.sub("-", s).strip("-")

    if not s:
        s = _FALLBACK

    # Cut at the last hyphen that fits within the limit (hyphen index <= 50).
    # If there is none, the first word is too long: hard-cut at 50.
    if len(s) > _MAX_LEN:
        cut = s.rfind("-", 0, _MAX_LEN + 1)
        s = s[:cut] if cut > 0 else s[:_MAX_LEN]

    # Resolve collisions; the suffix is not subject to the length limit.
    taken = set(existing)
    candidate = s
    n = 2
    while candidate in taken:
        candidate = f"{s}-{n}"
        n += 1
    return candidate
