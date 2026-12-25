"""Password policy check.

Implements password_ok(password, username) per spec.md (FR-001 to FR-013)
and plan.md. Pure function, standard library only, no I/O, no state.
"""

MIN_LENGTH = 12
USERNAME_MIN_LENGTH = 3
RUN_LENGTH = 3  # identical and monotone runs of this length are rejected
COMMON_PASSWORDS = frozenset({"password1234", "qwerty123456", "letmein12345"})


def password_ok(password: str, username: str) -> bool:
    """Return True only if the password meets every policy rule."""
    # FR-011: type check comes first, before any other logic.
    if not isinstance(password, str) or not isinstance(username, str):
        raise TypeError("password and username must be str")

    # FR-002 / FR-008: length is measured on the original string.
    if len(password) < MIN_LENGTH:
        return False

    # FR-008: explicit empty-password guard (also covered by the length rule).
    if password == "":
        return False

    # FR-004 / FR-010: case-insensitive username overlap, skipped for short usernames.
    if len(username) >= USERNAME_MIN_LENGTH and username.casefold() in password.casefold():
        return False

    # FR-005: identical run of three or more, case-sensitive.
    if _has_identical_run(password):
        return False

    # FR-007: strictly monotone run of three or more, case-insensitive.
    if _has_monotone_run(password):
        return False

    # FR-006: whole-password, case-insensitive match only (never a substring).
    if password.casefold() in COMMON_PASSWORDS:
        return False

    # FR-009: at least one letter (any Unicode letter) and one ASCII digit.
    if not _has_letter(password) or not _has_ascii_digit(password):
        return False

    return True


def _has_identical_run(s: str) -> bool:
    return any(s[i] == s[i + 1] == s[i + 2] for i in range(len(s) - (RUN_LENGTH - 1)))


def _fold_char(c: str) -> str:
    lower = c.lower()
    return lower if len(lower) == 1 else c


def _has_monotone_run(s: str) -> bool:
    folded = [_fold_char(c) for c in s]
    for i in range(len(folded) - (RUN_LENGTH - 1)):
        d1 = ord(folded[i + 1]) - ord(folded[i])
        d2 = ord(folded[i + 2]) - ord(folded[i + 1])
        if d1 == d2 and abs(d1) == 1:
            return True
    return False


def _has_letter(s: str) -> bool:
    return any(c.isalpha() for c in s)


def _has_ascii_digit(s: str) -> bool:
    return any("0" <= c <= "9" for c in s)
