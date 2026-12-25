"""Password policy check for new passwords."""

import re
import unicodedata

MIN_LENGTH = 12
MAX_LENGTH = 64
MIN_USERNAME_LENGTH = 3

_BLOCKLIST = frozenset({"password1234", "qwerty123456", "letmein12345"})

# Any character (including newlines) appearing three or more times in a row.
_TRIPLE_REPEAT = re.compile(r"(.)\1\1", re.DOTALL)


def _normalize(text: str) -> str:
    """Return text in NFC form, so equivalent Unicode spellings compare equal."""
    return unicodedata.normalize("NFC", text)


def _fold(text: str) -> str:
    """Return a form of text suitable for case-insensitive comparison."""
    return _normalize(text.casefold())


def password_ok(password: str, username: str) -> bool:
    """Return True if the new password meets the policy.

    The password must:
      * be 12 to 64 characters long;
      * contain at least one letter and at least one digit;
      * not repeat a character three or more times in a row;
      * not be a blocklisted password (ignoring case);
      * not contain the username (ignoring case), if the username
        has at least 3 characters after trimming.
    """
    password = _normalize(password)
    username = _normalize(username.strip())

    if not MIN_LENGTH <= len(password) <= MAX_LENGTH:
        return False

    if not any(char.isalpha() for char in password):
        return False

    if not any(char.isdecimal() for char in password):
        return False

    if _TRIPLE_REPEAT.search(password):
        return False

    folded_password = _fold(password)

    if folded_password in _BLOCKLIST:
        return False

    if len(username) >= MIN_USERNAME_LENGTH and _fold(username) in folded_password:
        return False

    return True
