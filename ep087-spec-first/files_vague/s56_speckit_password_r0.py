"""Password policy check.

password_ok(password, username) returns True only if the new password:

* is at least 12 code points long (not trimmed);
* contains at least one letter and at least one decimal digit;
* is not one of the listed common passwords (ignoring case);
* does not contain the whole username (ignoring case), when the username
  is at least 3 characters long;
* has at least 5 distinct characters (ignoring case);
* is not one shorter block repeated two or more times (ignoring case);
* is not made up entirely of alphabet, digit or QWERTY-row sequences of
  3 or more characters, forwards or backwards (ignoring case).
"""

_MIN_LENGTH = 12
_MIN_DISTINCT = 5
_MIN_USERNAME_LENGTH = 3
_MIN_PIECE_LENGTH = 3

_COMMON_PASSWORDS = frozenset({"password1234", "qwerty123456", "letmein12345"})

_SEQUENCES = (
    "abcdefghijklmnopqrstuvwxyz",
    "01234567890",  # 0 may also follow 9
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
)

_PIECES = frozenset(
    run[start:end]
    for sequence in _SEQUENCES
    for run in (sequence, sequence[::-1])
    for start in range(len(run))
    for end in range(start + _MIN_PIECE_LENGTH, len(run) + 1)
)

_MAX_PIECE_LENGTH = max(map(len, _PIECES))


def _is_only_sequences(text: str) -> bool:
    """Return True if text can be split entirely into sequence pieces."""
    reachable = [True] + [False] * len(text)
    for start in range(len(text)):
        if not reachable[start]:
            continue
        last_end = min(start + _MAX_PIECE_LENGTH, len(text))
        for end in range(start + _MIN_PIECE_LENGTH, last_end + 1):
            if text[start:end] in _PIECES:
                reachable[end] = True
    return reachable[-1]


def password_ok(password: str, username: str) -> bool:
    """Return True if the new password meets the policy, otherwise False."""
    if len(password) < _MIN_LENGTH:
        return False
    if not any(char.isalpha() for char in password):
        return False
    if not any(char.isdecimal() for char in password):
        return False

    folded = password.casefold()

    if folded in _COMMON_PASSWORDS:
        return False
    if len(username) >= _MIN_USERNAME_LENGTH and username.casefold() in folded:
        return False
    if len(set(folded)) < _MIN_DISTINCT:
        return False
    # A string occurs inside its trimmed doubling only if it is periodic.
    if folded in (folded + folded)[1:-1]:
        return False
    return not _is_only_sequences(folded)
