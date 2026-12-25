"""Check new passwords against the password policy."""

_MIN_LENGTH = 12
_MIN_DISTINCT = 5
_MIN_USERNAME_LENGTH = 3
_SEQUENCE_LENGTH = 6

_COMMON = frozenset({"password1234", "qwerty123456", "letmein12345"})

_SEQUENCES = (
    "abcdefghijklmnopqrstuvwxyz",
    "1234567890",
    "0123456789",
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
)


def password_ok(password: str, username: str) -> bool:
    """Return True if a new password meets the policy, otherwise False."""
    # Length is counted before case folding, which can change it.
    if len(password) < _MIN_LENGTH:
        return False

    if not any(char.isalpha() for char in password):
        return False
    if not any(char.isdecimal() for char in password):
        return False

    folded = password.casefold()

    if folded in _COMMON:
        return False

    if len(set(folded)) < _MIN_DISTINCT:
        return False

    # A string made of a repeated block reappears early in its doubled form.
    if (folded + folded).find(folded, 1) < len(folded):
        return False

    for sequence in _SEQUENCES:
        for run in (sequence, sequence[::-1]):
            for start in range(len(run) - _SEQUENCE_LENGTH + 1):
                if run[start:start + _SEQUENCE_LENGTH] in folded:
                    return False

    name = username.strip()
    if len(name) >= _MIN_USERNAME_LENGTH and name.casefold() in folded:
        return False

    return True
