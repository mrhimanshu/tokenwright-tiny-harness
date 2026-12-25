"""Password policy check for new passwords."""

import re

_MIN_LENGTH = 12
_MAX_LENGTH = 64
_MIN_USERNAME_LENGTH = 3
_COMMON_PASSWORDS = frozenset(
    {"password1234", "qwerty123456", "letmein12345"}
)
# The same character three times in a row (case-sensitive, newlines included).
_TRIPLE_REPEAT = re.compile(r"(.)\1\1", re.DOTALL)


def password_ok(password: str, username: str) -> bool:
    """Return True if a new password meets the policy.

    The password must:
      * be 12 to 64 characters long;
      * contain at least one letter and at least one decimal digit;
      * not be one of the listed common passwords, ignoring case;
      * not repeat the same character 3 or more times in a row;
      * not contain the username, ignoring case, if the username has
        at least 3 characters.

    Raises:
        TypeError: if either argument is not a string.
    """
    if not isinstance(password, str) or not isinstance(username, str):
        raise TypeError("password and username must be strings")

    if not _MIN_LENGTH <= len(password) <= _MAX_LENGTH:
        return False

    if not any(char.isalpha() for char in password):
        return False
    if not any(char.isdecimal() for char in password):
        return False

    folded_password = password.casefold()
    if folded_password in _COMMON_PASSWORDS:
        return False

    if _TRIPLE_REPEAT.search(password):
        return False

    if (
        len(username) >= _MIN_USERNAME_LENGTH
        and username.casefold() in folded_password
    ):
        return False

    return True
