import re
import unicodedata

MIN_LENGTH = 12
MAX_LENGTH = 64
MIN_USERNAME_CHECK_LENGTH = 3

# Common passwords rejected outright (case-insensitive exact match).
_BLOCKED_PASSWORDS = frozenset({
    "password1234",
    "qwerty123456",
    "letmein12345",
})

# Keyboard rows checked forwards and backwards for 4-character runs.
_KEYBOARD_ROWS = (
    "1234567890",
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
)

# Simple letter substitutions used to catch e.g. "@dmin" for "admin".
_LEET_MAP = str.maketrans({
    "@": "a",
    "4": "a",
    "3": "e",
    "1": "i",
    "!": "i",
    "|": "i",
    "0": "o",
    "$": "s",
    "5": "s",
    "7": "t",
})


def _has_control_characters(password: str) -> bool:
    # Rejects Cc (control), Cf (format), Cs (surrogate), Co (private use),
    # and unassigned characters. Ordinary spaces (Zs) and emoji (So) pass.
    return any(unicodedata.category(c).startswith("C") for c in password)


def _has_repeated_character(password: str) -> bool:
    return any(
        password[i] == password[i + 1] == password[i + 2]
        for i in range(len(password) - 2)
    )


def _has_keyboard_or_numeric_sequence(folded: str) -> bool:
    # Keyboard-row runs, forwards and backwards.
    for row in _KEYBOARD_ROWS:
        for candidate in (row, row[::-1]):
            for i in range(len(candidate) - 3):
                if candidate[i:i + 4] in folded:
                    return True

    # Ascending or descending runs of 4 consecutive ASCII letters/digits,
    # e.g. "abcd", "wxyz", "1234", "9876".
    for i in range(len(folded) - 3):
        window = folded[i:i + 4]
        if not all(c.isascii() and c.isalnum() for c in window):
            continue
        diffs = [ord(window[j + 1]) - ord(window[j]) for j in range(3)]
        if all(d == 1 for d in diffs) or all(d == -1 for d in diffs):
            return True

    return False


def _username_appears(password: str, username: str) -> bool:
    if len(username) < MIN_USERNAME_CHECK_LENGTH:
        return False

    p = password.casefold()
    u = username.casefold()

    if u in p or u[::-1] in p:
        return True

    p_norm = p.translate(_LEET_MAP)
    u_norm = u.translate(_LEET_MAP)
    if u_norm in p_norm or u_norm[::-1] in p_norm:
        return True

    return False


def password_ok(password: str, username: str) -> bool:
    if not isinstance(password, str) or not isinstance(username, str):
        return False

    # Length, counted in Unicode characters (not bytes).
    if not (MIN_LENGTH <= len(password) <= MAX_LENGTH):
        return False

    if _has_control_characters(password):
        return False

    # Must contain at least one letter (non-ASCII letters count) and one digit.
    if not any(c.isalpha() for c in password):
        return False
    if not any(c.isdecimal() for c in password):
        return False

    folded = password.casefold()

    if folded in _BLOCKED_PASSWORDS:
        return False

    if _has_repeated_character(password):
        return False

    if _has_keyboard_or_numeric_sequence(folded):
        return False

    if _username_appears(password, username):
        return False

    return True
