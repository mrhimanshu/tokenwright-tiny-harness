"""Password policy check for new passwords."""

import re
import unicodedata

MIN_LENGTH = 8
MIN_DISTINCT_CHARS = 5
# Characters that must remain after discounting predictable patterns.
MIN_UNPREDICTABLE_CHARS = 4
# Username fragments shorter than this are too common to ban.
MIN_USERNAME_PART = 3

# A small built-in list. A production system should also check a
# breached-password corpus.
_COMMON_WORDS = (
    "password", "passwd", "passw", "pass", "qwerty", "azerty", "letmein",
    "welcome", "admin", "administrator", "login", "iloveyou", "monkey",
    "dragon", "football", "baseball", "basketball", "soccer", "hockey",
    "master", "superman", "batman", "trustno1", "sunshine", "princess",
    "shadow", "michael", "jennifer", "jordan", "hunter", "starwars",
    "whatever", "freedom", "secret", "summer", "winter", "spring",
    "autumn", "charlie", "donald", "computer", "internet", "changeme",
    "default", "guest", "root", "test", "hello", "love", "abc123",
    "access", "flower", "cookie", "cheese", "pokemon", "killer",
)

_SEQUENCES = (
    "abcdefghijklmnopqrstuvwxyz",
    "01234567890",
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
    "qwertzuiop",
    "azertyuiop",
    "1qaz2wsx3edc4rfv5tgb6yhn7ujm",
    "1q2w3e4r5t6y7u8i9o0p",
)

# "1" and "!" can stand for either "i" or "l", so there are two tables.
_LEET_TABLES = (
    str.maketrans("@4831!05$7+", "aabeiiossttt"[:5] + "iosstt"[0:6]),
)
_LEET_TABLES = tuple(
    str.maketrans({
        "@": "a", "4": "a", "8": "b", "3": "e", "1": one, "!": one,
        "0": "o", "5": "s", "$": "s", "7": "t", "+": "t",
    })
    for one in ("i", "l")
)


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def _variants(text: str) -> set[str]:
    """The text itself plus its de-substituted forms (all the same length)."""
    return {text, *(text.translate(table) for table in _LEET_TABLES)}


def _unpredictable_count(password: str) -> int:
    """Count characters that are not part of any predictable pattern."""
    covered = [False] * len(password)

    def cover(start: int, end: int) -> None:
        covered[start:end] = [True] * (end - start)

    for variant in _variants(password):
        for word in _COMMON_WORDS:
            for match in re.finditer(re.escape(word), variant):
                cover(*match.span())

    # Sequences and keyboard runs of 3 or more, in either direction.
    runs = [s for seq in _SEQUENCES for s in (seq, seq[::-1])]
    for start in range(len(password) - 2):
        end = start + 3
        while end <= len(password) and any(password[start:end] in r for r in runs):
            cover(start, end)
            end += 1

    # Repeated characters ("aaa") and years ("1999", "2024").
    for match in re.finditer(r"(.)\1{2,}|(?:19|20)\d\d", password):
        cover(*match.span())

    return covered.count(False)


def _is_predictable(password: str) -> bool:
    return (
        len(set(password)) < MIN_DISTINCT_CHARS
        # The whole password is one block repeated, e.g. "abcXabcX".
        or re.fullmatch(r"(.+?)\1+", password, re.DOTALL) is not None
        or _unpredictable_count(password) < MIN_UNPREDICTABLE_CHARS
    )


def _resembles_username(password: str, username: str) -> bool:
    name = _normalize(username).strip()
    if not name:
        return False

    local = name.split("@")[0] or name
    parts = {name, local}
    parts.update(re.split(r"[\W_]+", local))       # "john.smith"
    parts.update(re.findall(r"[^\W\d_]+", local))  # "john1985"
    parts.add(re.sub(r"[\W_]+", "", local))        # "johnsmith"
    parts = {p for p in parts if len(p) >= MIN_USERNAME_PART}

    # Also compare with separators removed, to catch "j.o.h.n".
    candidates = _variants(password)
    candidates |= {re.sub(r"[\W_]+", "", c) for c in candidates}

    for part in parts:
        for form in _variants(part):
            if any(form in c or form[::-1] in c for c in candidates):
                return True

    # The password is just a piece of the username.
    return password in name or password[::-1] in name


def password_ok(password: str, username: str) -> bool:
    """Return True if the new password meets the policy."""
    if len(unicodedata.normalize("NFKC", password)) < MIN_LENGTH:
        return False
    if not password.strip():
        return False

    folded = _normalize(password)
    return not (_is_predictable(folded) or _resembles_username(folded, username))
