"""Password policy check for new passwords."""

import unicodedata

MIN_LENGTH = 12
MAX_LENGTH = 64
MIN_USERNAME_LENGTH = 3

COMMON_PASSWORDS = frozenset({
    "password1234",
    "qwerty123456",
    "letmein12345",
})


def _normalize(text: str) -> str:
    """Return the NFC form, so equivalent Unicode spellings compare equal."""
    return unicodedata.normalize("NFC", text)


def _fold(text: str) -> str:
    """Return a form of the text suitable for case-insensitive comparison."""
    return _normalize(_normalize(text).casefold())


def _is_common(password: str) -> bool:
    """Match common passwords, ignoring case, spaces and punctuation."""
    stripped = "".join(char for char in _fold(password) if char.isalnum())
    return stripped in COMMON_PASSWORDS


def _is_repeated_block(password: str) -> bool:
    """True if the whole password is a shorter block repeated."""
    folded = _fold(password)
    return folded in (folded + folded)[1:-1]


def password_ok(password: str, username: str) -> bool:
    """Return True if the new password meets the policy."""
    password = _normalize(password)
    username = _normalize(username)

    if not MIN_LENGTH <= len(password) <= MAX_LENGTH:
        return False

    # Cc is control characters; Cs is lone surrogates, which can't be encoded.
    if any(unicodedata.category(char) in ("Cc", "Cs") for char in password):
        return False

    if not any(char.isalpha() for char in password):
        return False
    if not any(char.isdecimal() for char in password):
        return False

    # The same character three or more times in a row.
    if any(a == b == c for a, b, c in zip(password, password[1:], password[2:])):
        return False

    if _is_common(password) or _is_repeated_block(password):
        return False

    if len(username) >= MIN_USERNAME_LENGTH and _fold(username) in _fold(password):
        return False

    return True
