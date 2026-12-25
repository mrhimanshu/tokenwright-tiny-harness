"""Password policy check for new passwords.

Exposes password_ok(password, username) -> bool.
Standard library only. The password is never stored, logged, or altered.
"""

from itertools import groupby

MIN_LENGTH = 12
MAX_LENGTH = 64
MIN_REPEAT_RUN = 4
COMMON_PASSWORDS = frozenset({"password1234", "qwerty123456", "letmein12345"})


def _has_repeat_run(password: str) -> bool:
    """Return True if any character repeats MIN_REPEAT_RUN or more times in a row.

    The comparison is case-sensitive, so "aaAA" is not a run.
    """
    for _, group in groupby(password):
        if sum(1 for _ in group) >= MIN_REPEAT_RUN:
            return True
    return False


def password_ok(password: str, username: str) -> bool:
    """Return True only if the candidate password meets the policy.

    Raises TypeError if either argument is not a str.
    Returns a bare bool and never reports which rule failed.
    """
    if not isinstance(password, str):
        raise TypeError("password must be str")
    if not isinstance(username, str):
        raise TypeError("username must be str")

    # Length is counted in code points. The password is not trimmed or normalized.
    if not MIN_LENGTH <= len(password) <= MAX_LENGTH:
        return False

    # Case-insensitive, whole-string match against the common-password list.
    if password.casefold() in COMMON_PASSWORDS:
        return False

    # Case-sensitive run of identical characters.
    if _has_repeat_run(password):
        return False

    # Case-insensitive username containment. An empty username is skipped,
    # because "" is a substring of every string.
    if username and username.casefold() in password.casefold():
        return False

    return True
