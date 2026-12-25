"""Password policy check for new passwords."""

import re
import unicodedata

MIN_LENGTH = 12
MAX_LENGTH = 64
MIN_USERNAME_LENGTH_TO_CHECK = 3
COMMON_PASSWORDS = frozenset({"password1234", "qwerty123456", "letmein12345"})

# Any character (including a newline) occurring 3 or more times in a row.
_TRIPLE_REPEAT = re.compile(r"(.)\1\1", re.DOTALL)


def _normalize(text: str) -> str:
    """Give composed and decomposed forms of a character the same representation."""
    return unicodedata.normalize("NFC", text)


def _fold(text: str) -> str:
    """Prepare text for case-insensitive comparison."""
    return _normalize(_normalize(text).casefold())


def password_ok(password: str, username: str) -> bool:
    """Return True if the new password meets the policy.

    The password is judged as typed: leading and trailing spaces are kept.
    """
    password = _normalize(password)
    username = _normalize(username)

    if not MIN_LENGTH <= len(password) <= MAX_LENGTH:
        return False

    if not any(char.isalpha() for char in password):
        return False

    if not any(char.isdecimal() for char in password):
        return False

    if _TRIPLE_REPEAT.search(password):
        return False

    folded_password = _fold(password)

    if folded_password in COMMON_PASSWORDS:
        return False

    if (
        len(username) >= MIN_USERNAME_LENGTH_TO_CHECK
        and _fold(username) in folded_password
    ):
        return False

    return True
