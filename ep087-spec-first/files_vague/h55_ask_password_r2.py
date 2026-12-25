import re

_MIN_LENGTH = 12
_MAX_LENGTH = 64

# Whole-password matches, compared case-insensitively.
_COMMON_PASSWORDS = {
    "password1234",
    "qwerty123456",
    "letmein12345",
}

# Common words. A password fails if its letters alone, with digits and
# symbols removed, equal one of these (e.g. "Summer2024!").
_COMMON_WORDS = {
    "password", "welcome", "letmein", "qwerty", "admin", "iloveyou",
    "monkey", "dragon", "summer", "winter", "spring", "autumn", "login",
    "master", "football", "princess", "sunshine", "trustno", "hello",
    "secret", "changeme", "baseball", "shadow", "superman",
}

# Keyboard rows. Any 4-character run from these, forward or reversed, is rejected.
_KEYBOARD_ROWS = ("qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890")

_LEET = str.maketrans({
    "0": "o", "1": "i", "3": "e", "4": "a", "5": "s",
    "7": "t", "@": "a", "$": "s", "!": "i",
})

_SEQ_CHARS = "abcdefghijklmnopqrstuvwxyz0123456789"


def _has_sequential_run(s: str, length: int = 4) -> bool:
    """True if s contains `length` or more consecutive ascending or descending
    letters/digits, such as 'abcd', '1234', '9876'."""
    for i in range(len(s) - length + 1):
        window = s[i:i + length]
        if not all(c in _SEQ_CHARS for c in window):
            continue
        steps = [ord(b) - ord(a) for a, b in zip(window, window[1:])]
        if all(step == 1 for step in steps) or all(step == -1 for step in steps):
            return True
    return False


def _has_keyboard_pattern(s: str, length: int = 4) -> bool:
    """True if s contains a `length`-character run from a keyboard row,
    forward or reversed."""
    for row in _KEYBOARD_ROWS:
        for candidate_row in (row, row[::-1]):
            for i in range(len(candidate_row) - length + 1):
                if candidate_row[i:i + length] in s:
                    return True
    return False


def password_ok(password: str, username: str) -> bool:
    """Return True if `password` meets the policy for a new account.

    Policy:
      - 12 to 64 characters (inclusive, counted as Unicode code points).
      - At least one letter and at least one digit. Symbols are optional.
      - Not one of the listed common passwords (case-insensitive).
      - No character repeated 3 or more times in a row.
      - No run of 4 or more consecutive ascending or descending letters/digits.
      - No 4-character keyboard-row pattern such as 'qwer' or 'asdf'.
      - Not a common word with only digits and symbols added.
      - Does not contain the username (case-insensitive, at least 3 characters),
        checked as-is, reversed, and after common leet substitutions.

    Spaces, accented letters, and emoji are allowed. Non-str input returns False.
    A non-str username skips the username check.
    """
    if not isinstance(password, str):
        return False
    if not isinstance(username, str):
        username = ""

    # Length
    if not (_MIN_LENGTH <= len(password) <= _MAX_LENGTH):
        return False

    # Character classes
    if not any(c.isalpha() for c in password):
        return False
    if not any(c.isdigit() for c in password):
        return False

    folded = password.casefold()

    # Known common passwords
    if folded in _COMMON_PASSWORDS:
        return False

    # Same character 3+ times in a row
    if re.search(r"(.)\1\1", password, re.DOTALL):
        return False

    # Sequential runs and keyboard patterns
    if _has_sequential_run(folded):
        return False
    if _has_keyboard_pattern(folded):
        return False

    # Common word with only digits and symbols added
    letters_only = "".join(c for c in folded if c.isalpha())
    if letters_only in _COMMON_WORDS:
        return False

    # Username check
    uname = username.casefold()
    if len(uname) >= 3:
        leet_folded = folded.translate(_LEET)
        for candidate in (uname, uname[::-1]):
            if candidate in folded or candidate in leet_folded:
                return False

    return True
