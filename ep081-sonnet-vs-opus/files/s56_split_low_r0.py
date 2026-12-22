"""Command-line splitting that mimics shlex.split() with its default settings."""

_WHITESPACE = " \t\r\n"


def split(s: str) -> list[str]:
    """Split a command line into words using POSIX shell-like rules.

    Raises ValueError("No closing quotation") for an unclosed quote and
    ValueError("No escaped character") for a trailing backslash outside
    single quotes.
    """
    words: list[str] = []
    word: list[str] | None = None  # None means no word is in progress
    chars = iter(s)

    for ch in chars:
        if ch in _WHITESPACE:
            if word is not None:
                words.append("".join(word))
                word = None
            continue

        if word is None:
            word = []

        if ch == "\\":
            escaped = next(chars, None)
            if escaped is None:
                raise ValueError("No escaped character")
            word.append(escaped)
        elif ch == "'":
            for inner in chars:
                if inner == "'":
                    break
                word.append(inner)
            else:
                raise ValueError("No closing quotation")
        elif ch == '"':
            for inner in chars:
                if inner == '"':
                    break
                if inner == "\\":
                    escaped = next(chars, None)
                    if escaped is None:
                        raise ValueError("No escaped character")
                    if escaped not in ('"', "\\"):
                        word.append("\\")
                    word.append(escaped)
                else:
                    word.append(inner)
            else:
                raise ValueError("No closing quotation")
        else:
            word.append(ch)

    if word is not None:
        words.append("".join(word))
    return words
