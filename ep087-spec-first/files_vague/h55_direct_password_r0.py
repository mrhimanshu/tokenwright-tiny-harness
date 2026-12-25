"""Password policy check for new passwords.

password_ok(password, username) returns True only if the password:
  * is a string of 12 to 128 characters,
  * contains no whitespace or control characters,
  * mixes at least three of: lowercase, uppercase, digits, symbols,
  * does not contain the username (case-insensitive, also checked reversed),
  * is not a common password (ignoring trailing digits/symbols and case),
  * has no run of three identical characters (e.g. "aaa"),
  * has no run of four consecutive characters in alphabetical/numeric order
    (e.g. "abcd", "4321"),
  * has no five-character keyboard-row sequence (e.g. "qwert", "asdfg").
"""

MIN_LENGTH = 12
MAX_LENGTH = 128

_COMMON_PASSWORDS = frozenset({
    "password", "passw0rd", "password1", "123456", "1234567", "12345678",
    "123456789", "1234567890", "qwerty", "qwertyuiop", "letmein", "welcome",
    "admin", "administrator", "iloveyou", "monkey", "dragon", "football",
    "baseball", "login", "master", "shadow", "sunshine", "princess",
    "abc123", "111111", "000000", "trustno1", "changeme", "secret",
    "hello", "freedom", "whatever", "starwars", "superman", "batman",
    "qazwsx", "zaq12wsx", "pass", "passwort", "welcome1", "letmein1",
    "adminadmin", "passpass", "computer", "internet", "service", "server",
})

_KEYBOARD_ROWS = (
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
    "1234567890",
    "!@#$%^&*()",
)
_KEYBOARD_WINDOW = 5
_SEQUENCE_WINDOW = 4


def _has_triple_repeat(s: str) -> bool:
    return any(s[i] == s[i + 1] == s[i + 2] for i in range(len(s) - 2))


def _has_ordered_run(s: str, n: int = _SEQUENCE_WINDOW) -> bool:
    for i in range(len(s) - n + 1):
        window = s[i:i + n]
        if not all(c.isalnum() for c in window):
            continue
        diffs = [ord(window[j + 1]) - ord(window[j]) for j in range(n - 1)]
        if all(d == 1 for d in diffs) or all(d == -1 for d in diffs):
            return True
    return False


def _has_keyboard_run(s: str, n: int = _KEYBOARD_WINDOW) -> bool:
    lower = s.lower()
    for row in _KEYBOARD_ROWS:
        for source in (row, row[::-1]):
            for i in range(len(source) - n + 1):
                if source[i:i + n] in lower:
                    return True
    return False


def _is_common(password: str) -> bool:
    lower = password.lower()
    if lower in _COMMON_PASSWORDS:
        return True
    core = lower.strip("0123456789!@#$%^&*()_-+=.,;:?/\\|'\"`~[]{}<>")
    return core in _COMMON_PASSWORDS


def _contains_username(password: str, username: str) -> bool:
    if not username:
        return False
    pw = password.lower()
    user = username.lower()
    return user in pw or user[::-1] in pw


def _char_classes(password: str) -> int:
    classes = 0
    if any(c.islower() for c in password):
        classes += 1
    if any(c.isupper() for c in password):
        classes += 1
    if any(c.isdigit() for c in password):
        classes += 1
    if any(not c.isalnum() for c in password):
        classes += 1
    return classes


def password_ok(password: str, username: str) -> bool:
    if not isinstance(password, str) or not isinstance(username, str):
        return False

    if not (MIN_LENGTH <= len(password) <= MAX_LENGTH):
        return False

    if any(c.isspace() or not c.isprintable() for c in password):
        return False

    if _char_classes(password) < 3:
        return False

    if _contains_username(password, username):
        return False

    if _is_common(password):
        return False

    if _has_triple_repeat(password):
        return False

    if _has_ordered_run(password):
        return False

    if _has_keyboard_run(password):
        return False

    return True
