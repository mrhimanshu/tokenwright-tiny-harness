"""Password policy check for new passwords.

A password is accepted only if it:
  * is at least MIN_LENGTH characters long,
  * is not a trivially predictable value (a common password, possibly with
    digits/symbols/case changed, or a single repeated character),
  * contains no run of three or more identical characters,
  * contains no run of four or more consecutive characters (abcd, 4321, ...),
  * does not contain the username (case-insensitive, also reversed).
"""

MIN_LENGTH = 12
MAX_LENGTH = 1024  # guards against absurdly large inputs
MIN_USERNAME_CHECK_LENGTH = 3  # shorter usernames are too generic to match against

_COMMON_WORDS = {
    "password", "passw0rd", "letmein", "welcome", "qwerty", "qwertyuiop",
    "iloveyou", "admin", "administrator", "login", "monkey", "dragon",
    "football", "baseball", "sunshine", "princess", "master", "shadow",
    "superman", "batman", "starwars", "trustno", "abc", "abcdef", "mustang",
    "access", "hello", "charlie", "freedom", "whatever", "qazwsx", "asdfgh",
    "zxcvbn", "123456", "111111", "654321", "azerty", "changeme", "secret",
}


def _has_identical_run(s: str, n: int = 3) -> bool:
    run = 1
    for prev, cur in zip(s, s[1:]):
        run = run + 1 if cur == prev else 1
        if run >= n:
            return True
    return False


def _has_sequential_run(s: str, n: int = 4) -> bool:
    """True if there are n consecutive characters stepping by +1 or -1 each time."""
    if len(s) < n:
        return False
    for i in range(len(s) - n + 1):
        window = s[i:i + n]
        diffs = {ord(b) - ord(a) for a, b in zip(window, window[1:])}
        if diffs == {1} or diffs == {-1}:
            return True
    return False


def _is_common(lowered: str) -> bool:
    letters_only = "".join(ch for ch in lowered if ch.isalpha())
    if letters_only and letters_only in _COMMON_WORDS:
        return True
    if lowered in _COMMON_WORDS:
        return True
    # Single repeated/alternating character patterns, e.g. "aaaaaaaaaaaa", "abababababab"
    if len(set(lowered)) <= 2:
        return True
    return False


def _contains_username(password_lower: str, username: str) -> bool:
    user = username.strip().lower()
    if len(user) < MIN_USERNAME_CHECK_LENGTH:
        return False
    return user in password_lower or user[::-1] in password_lower


def password_ok(password: str, username: str) -> bool:
    if not isinstance(password, str) or not isinstance(username, str):
        return False
    if len(password) < MIN_LENGTH or len(password) > MAX_LENGTH:
        return False

    lowered = password.lower()

    if _is_common(lowered):
        return False
    if _has_identical_run(password, 3):
        return False
    if _has_sequential_run(lowered, 4):
        return False
    if _contains_username(lowered, username):
        return False

    return True
