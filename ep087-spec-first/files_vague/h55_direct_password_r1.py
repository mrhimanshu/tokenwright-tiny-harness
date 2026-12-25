"""Password policy check for new passwords."""

MIN_LENGTH = 12
MAX_LENGTH = 128
MAX_REPEAT_RUN = 2  # e.g. "aaa" is rejected, "aa" is allowed
MAX_SEQUENCE_RUN = 3  # e.g. "abcd" or "1234" (4 in a row) is rejected

# Small built-in list of very common passwords (compared case-insensitively).
COMMON_PASSWORDS = frozenset({
    "password", "password1", "password123", "passw0rd", "p@ssw0rd",
    "123456", "1234567", "12345678", "123456789", "1234567890",
    "qwerty", "qwerty123", "qwertyuiop", "letmein", "welcome",
    "iloveyou", "admin", "administrator", "monkey", "dragon",
    "football", "baseball", "master", "sunshine", "princess",
    "abc123", "111111", "000000", "trustno1", "changeme",
    "secret", "login", "hello123", "shadow", "superman",
})

_SYMBOLS = set("!@#$%^&*()-_=+[]{};:'\",.<>/?\\|`~")


def _has_sequence(pw: str, run: int) -> bool:
    """True if pw contains `run` or more consecutive ascending/descending chars."""
    lower = pw.lower()
    for direction in (1, -1):
        count = 1
        for i in range(1, len(lower)):
            if ord(lower[i]) - ord(lower[i - 1]) == direction:
                count += 1
                if count >= run:
                    return True
            else:
                count = 1
    return False


def _has_repeat(pw: str, run: int) -> bool:
    """True if any single character repeats `run` or more times in a row."""
    count = 1
    for i in range(1, len(pw)):
        if pw[i] == pw[i - 1]:
            count += 1
            if count >= run:
                return True
        else:
            count = 1
    return False


def password_ok(password: str, username: str) -> bool:
    """Return True if `password` satisfies the policy for a new account.

    Policy:
      * 12 to 128 characters long.
      * Printable characters only (no control characters or whitespace-only).
      * Contains at least one uppercase letter, one lowercase letter,
        one digit, and one symbol.
      * Not a common password (case-insensitive).
      * No run of 3 or more identical characters.
      * No run of 4 or more consecutive characters (e.g. "abcd", "4321").
      * Does not contain the username, nor the username reversed
        (case-insensitive). Usernames shorter than 3 characters are ignored
        for this check to avoid rejecting nearly everything.
      * The password is not contained in the username.
    """
    if not isinstance(password, str) or not isinstance(username, str):
        return False

    if not (MIN_LENGTH <= len(password) <= MAX_LENGTH):
        return False

    if not password.isprintable() or password.strip() == "":
        return False
    if any(ch.isspace() for ch in password) and password.strip() == "":
        return False

    if not any(ch.isupper() for ch in password):
        return False
    if not any(ch.islower() for ch in password):
        return False
    if not any(ch.isdigit() for ch in password):
        return False
    if not any(ch in _SYMBOLS for ch in password):
        return False

    pw_lower = password.lower()

    if pw_lower in COMMON_PASSWORDS:
        return False

    if _has_repeat(password, MAX_REPEAT_RUN + 1):
        return False
    if _has_sequence(password, MAX_SEQUENCE_RUN + 1):
        return False

    user_lower = username.strip().lower()
    if len(user_lower) >= 3:
        if user_lower in pw_lower:
            return False
        if user_lower[::-1] in pw_lower:
            return False
    if pw_lower and len(pw_lower) >= 3 and pw_lower in user_lower:
        return False

    return True
