"""Password policy check.

Provides password_ok(password, username) -> bool.

Standard library only. No file, network, clock, or random access, and no
runtime data loading. The function never modifies its inputs.
"""

# Policy constants (FR-003, FR-004, FR-005, FR-006, FR-012)
MIN_LENGTH = 12
MAX_LENGTH = 64
RUN_LENGTH = 4
USERNAME_MIN_LENGTH = 3

# Bundled denylist, stored in casefolded form (FR-005, FR-011)
DENYLIST = frozenset(
    entry.casefold()
    for entry in ("password1234", "qwerty123456", "letmein12345")
)

_ASCII_DIGITS = "0123456789"


def _check_types(password, username):
    """Raise TypeError if either argument is not a str (FR-008)."""
    if not isinstance(password, str) or not isinstance(username, str):
        raise TypeError("password and username must be str")


def _length_ok(password):
    """Length is 12 to 64 code points inclusive (FR-003)."""
    return MIN_LENGTH <= len(password) <= MAX_LENGTH


def _username_ok(password, username):
    """Reject a password containing the username, case-insensitively.

    The rule applies only when the username has at least
    USERNAME_MIN_LENGTH characters (FR-004).
    """
    if len(username) < USERNAME_MIN_LENGTH:
        return True
    return username.casefold() not in password.casefold()


def _denylist_ok(password):
    """Reject an exact (casefolded) match of a denylist entry (FR-005)."""
    return password.casefold() not in DENYLIST


def _classes_ok(password):
    """Require at least one Unicode letter and one ASCII digit (FR-013)."""
    has_letter = any(c.isalpha() for c in password)
    has_digit = any(c in _ASCII_DIGITS for c in password)
    return has_letter and has_digit


def _map_char(c):
    """Lowercase a character for pattern comparison.

    Keeps the original character when lowercasing yields more than one
    code point, so every character maps to exactly one code point.
    """
    lowered = c.lower()
    return lowered if len(lowered) == 1 else c


def _pattern_ok(password):
    """Reject runs of RUN_LENGTH or more identical or sequential characters (FR-006).

    A sequential run is consecutive code points, all ascending (+1 steps)
    or all descending (-1 steps). Mixed direction does not count.
    """
    mapped = [_map_char(c) for c in password]
    if len(mapped) < RUN_LENGTH:
        return True

    repeat = 1  # length of identical-character run ending at current index
    asc = 1     # length of ascending run ending at current index
    desc = 1    # length of descending run ending at current index

    for i in range(1, len(mapped)):
        prev, cur = mapped[i - 1], mapped[i]
        diff = ord(cur) - ord(prev)

        repeat = repeat + 1 if cur == prev else 1
        asc = asc + 1 if diff == 1 else 1
        desc = desc + 1 if diff == -1 else 1

        if repeat >= RUN_LENGTH or asc >= RUN_LENGTH or desc >= RUN_LENGTH:
            return False

    return True


def password_ok(password: str, username: str) -> bool:
    """Return True if password satisfies the policy for the given username.

    Raises TypeError if password or username is not a str. Returns only a
    bool; it does not report which rule failed (FR-010).
    """
    _check_types(password, username)
    return (
        _length_ok(password)
        and _username_ok(password, username)
        and _denylist_ok(password)
        and _classes_ok(password)
        and _pattern_ok(password)
    )
