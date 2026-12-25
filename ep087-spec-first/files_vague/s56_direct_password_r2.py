"""Password policy check.

The policy (loosely following NIST SP 800-63B, so there are no
"one uppercase, one symbol" composition rules):

* Length: 8 to 128 characters.
* Not predictable: no common passwords or words padded with digits or
  symbols, keyboard walks, sequences, repeats, or very few distinct characters.
* Unrelated to the username: it must not contain the username, or a part of it
  of 3 or more characters, even reversed or with substitutions like "@" for "a".
"""

import re
import unicodedata

MIN_LENGTH = 8
MAX_LENGTH = 128
MIN_DISTINCT = 5
# Characters required beyond any common words and patterns.
MIN_UNPREDICTABLE = 4
# Username fragments shorter than this would cause too many false rejections.
MIN_NAME_PART = 3

# A small built-in list. A breached-password corpus would be far more thorough.
_COMMON_WORDS = (
    "password", "passwd", "passw", "pass", "qwerty", "letmein", "welcome",
    "admin", "administrator", "root", "login", "user", "guest", "test",
    "secret", "changeme", "default", "master", "access", "trustno",
    "iloveyou", "love", "monkey", "dragon", "sunshine", "princess",
    "football", "baseball", "basketball", "soccer", "hockey", "superman",
    "batman", "starwars", "pokemon", "shadow", "michael", "jennifer",
    "jordan", "charlie", "freedom", "whatever", "computer", "internet",
    "hello", "summer", "winter", "spring", "autumn", "january", "february",
    "march", "april", "june", "july", "august", "september", "october",
    "november", "december", "monday", "friday", "sunday",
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

_LEET = str.maketrans("@4301!$57", "aaeoiisst")


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def _alnum(text: str) -> str:
    return "".join(char for char in text if char.isalnum())


def _is_predictable(password: str) -> bool:
    if len(set(password)) < MIN_DISTINCT:
        return True

    # The whole password is one block repeated, such as "h7#kh7#k".
    if re.fullmatch(r"(.+?)\1+", password, re.DOTALL):
        return True

    covered = [False] * len(password)

    def cover(start: int, end: int) -> None:
        covered[start:end] = [True] * (end - start)

    for text in (password, password.translate(_LEET)):
        for word in _COMMON_WORDS:
            for match in re.finditer(re.escape(word), text):
                cover(*match.span())

    # Runs of one character, and years.
    for match in re.finditer(r"(.)\1{2,}|19\d\d|20\d\d", password, re.DOTALL):
        cover(*match.span())

    # Forward and backward sequences of 3 or more characters.
    patterns = _SEQUENCES + tuple(seq[::-1] for seq in _SEQUENCES)
    for start in range(len(password) - 2):
        end = start + 3
        while end <= len(password) and any(
            password[start:end] in pattern for pattern in patterns
        ):
            cover(start, end)
            end += 1

    return covered.count(False) < MIN_UNPREDICTABLE


def _is_related(password: str, username: str) -> bool:
    name = _normalize(username).strip()
    local_part = name.split("@")[0]
    candidates = [name, local_part, *re.split(r"[\W_\d]+", local_part)]

    passwords = {_alnum(password), _alnum(password.translate(_LEET))}

    for candidate in candidates:
        for form in {_alnum(candidate), _alnum(candidate.translate(_LEET))}:
            if len(form) < MIN_NAME_PART:
                continue
            for text in passwords:
                if form in text or form[::-1] in text:
                    return True
                # The password is a large piece of the username.
                if len(text) >= MIN_DISTINCT and text in form:
                    return True

    return bool(name) and password == name


def password_ok(password: str, username: str) -> bool:
    """Return True if the new password meets the policy."""
    if not MIN_LENGTH <= len(password) <= MAX_LENGTH:
        return False

    normalized = _normalize(password)
    return not (_is_predictable(normalized) or _is_related(normalized, username))
