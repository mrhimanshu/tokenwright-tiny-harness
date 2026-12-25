"""Password policy check for new passwords."""

import re

MIN_LENGTH = 12
MAX_LENGTH = 64
MIN_USERNAME_LENGTH_FOR_CHECK = 3
SEQUENCE_RUN_LENGTH = 4

COMMON_PASSWORDS = frozenset({
    "password1234",
    "qwerty123456",
    "letmein12345",
})

_REPEATED_CHAR_RE = re.compile(r"(.)\1\1", re.DOTALL)


def _has_sequential_run(password: str, n: int = SEQUENCE_RUN_LENGTH) -> bool:
    """True if there are n consecutive ASCII digits or letters that all
    step up by 1 or all step down by 1, e.g. 'abcd', '1234', 'DCBA'."""
    s = password.lower()
    for i in range(len(s) - n + 1):
        window = s[i:i + n]
        if not all(c.isascii() and c.isalnum() for c in window):
            continue
        same_kind = all(c.isdigit() for c in window) or all(c.isalpha() for c in window)
        if not same_kind:
            continue
        steps = [ord(window[j + 1]) - ord(window[j]) for j in range(n - 1)]
        if all(d == 1 for d in steps) or all(d == -1 for d in steps):
            return True
    return False


def password_problems(password: str, username: str) -> list[str]:
    """Return a list of reasons the password fails the policy.
    An empty list means the password is acceptable."""
    if not isinstance(password, str) or not isinstance(username, str):
        return ["password and username must be strings"]

    problems = []

    if not (MIN_LENGTH <= len(password) <= MAX_LENGTH):
        problems.append(
            f"length must be between {MIN_LENGTH} and {MAX_LENGTH} characters"
        )

    if not any(c.isalpha() for c in password):
        problems.append("must contain at least one letter")

    if not any(c.isdecimal() for c in password):
        problems.append("must contain at least one digit")

    if password.casefold() in {p.casefold() for p in COMMON_PASSWORDS}:
        problems.append("password is too common")

    if _REPEATED_CHAR_RE.search(password):
        problems.append("must not repeat the same character 3 or more times in a row")

    if _has_sequential_run(password):
        problems.append("must not contain sequential runs such as 'abcd' or '1234'")

    if len(username) >= MIN_USERNAME_LENGTH_FOR_CHECK:
        pw_folded = password.casefold()
        user_folded = username.casefold()
        if user_folded in pw_folded or user_folded[::-1] in pw_folded:
            problems.append("must not contain the username (or its reverse)")

    return problems


def password_ok(password: str, username: str) -> bool:
    """Return True if the password meets the policy for the given username."""
    return not password_problems(password, username)
