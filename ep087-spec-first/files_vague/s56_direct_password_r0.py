"""Password policy check for new passwords.

Policy:
  * 12 to 128 characters, with no control characters.
  * No required character classes, so passphrases are welcome.
  * Not predictable: no short repeated patterns, too few distinct characters,
    or passwords built mostly from common words, sequences, keyboard runs,
    repeated characters and years.
  * Unrelated to the username, including reversed, re-punctuated and
    "l33t" spellings.
"""

import re
import unicodedata

MIN_LENGTH = 12
MAX_LENGTH = 128
MIN_DISTINCT = 5
MIN_UNPREDICTABLE = 6  # characters not explained by a known pattern
MIN_NAME_PART = 3

# A small built-in list. A breached-password list is much stronger.
COMMON_WORDS = (
    "password", "passwd", "passw0rd", "pass", "qwerty", "azerty", "letmein",
    "welcome", "admin", "administrator", "login", "iloveyou", "monkey",
    "dragon", "football", "baseball", "sunshine", "princess", "master",
    "shadow", "superman", "batman", "trustno1", "starwars", "whatever",
    "freedom", "secret", "changeme", "default", "hello", "summer", "winter",
    "spring", "autumn", "love", "test", "user", "root", "access", "computer",
    "internet", "michael", "jennifer", "charlie", "1q2w3e4r", "1qaz2wsx",
    "zaq12wsx",
)

SEQUENCES = (
    ("01234567890", 3),
    ("abcdefghijklmnopqrstuvwxyz", 4),
    ("qwertyuiop", 4),
    ("asdfghjkl", 4),
    ("zxcvbnm", 4),
)

LEET = str.maketrans({
    "@": "a", "4": "a", "3": "e", "1": "i", "!": "i", "|": "i", "l": "i",
    "0": "o", "$": "s", "5": "s", "7": "t", "+": "t",
})


def _fold(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def _alnum(text: str) -> str:
    return "".join(c for c in text if c.isalnum())


def _unpredictable_count(text: str) -> int:
    """Count the characters not covered by any predictable pattern."""
    covered = [False] * len(text)

    def cover(start: int, length: int) -> None:
        covered[start:start + length] = [True] * length

    # LEET maps one character to one character, so positions stay aligned.
    leet = text.translate(LEET)
    for word in COMMON_WORDS:
        for haystack, needle in ((text, word), (leet, word.translate(LEET))):
            for match in re.finditer(f"(?={re.escape(needle)})", haystack):
                cover(match.start(), len(needle))

    for sequence, minimum in SEQUENCES:
        for run in (sequence, sequence[::-1]):
            for i in range(len(text) - minimum + 1):
                if text[i:i + minimum] in run:
                    cover(i, minimum)

    for match in re.finditer(r"(.)\1{2,}|(?:19|20)\d\d", text):
        cover(match.start(), len(match.group()))

    return sum(
        not done and not char.isspace() for char, done in zip(text, covered)
    )


def _resembles_username(password: str, username: str) -> bool:
    name = _fold(username).strip()
    local = name.split("@")[0]  # ignore the domain of an email address

    candidates = {name, local}
    candidates.update(re.split(r"[\W_]+", local))
    candidates.update(re.findall(r"[^\W\d_]+", local))

    for transform in (lambda s: s, lambda s: s.translate(LEET)):
        target = _alnum(transform(password))
        for candidate in candidates:
            part = _alnum(transform(candidate))
            if len(part) >= MIN_NAME_PART and (
                part in target or part[::-1] in target
            ):
                return True
        # The password is a piece of the username.
        whole = _alnum(transform(name))
        if target and (target in whole or target in whole[::-1]):
            return True
    return False


def password_ok(password: str, username: str) -> bool:
    """Return True if the new password meets the policy."""
    normalized = unicodedata.normalize("NFKC", password)
    if not MIN_LENGTH <= len(normalized) <= MAX_LENGTH:
        return False
    if any(unicodedata.category(c) == "Cc" for c in normalized):
        return False

    folded = _fold(password)
    if len(set(folded)) < MIN_DISTINCT:
        return False
    if re.fullmatch(r"(.+?)\1+", folded):
        return False
    if _unpredictable_count(folded) < MIN_UNPREDICTABLE:
        return False

    return not _resembles_username(folded, username)
