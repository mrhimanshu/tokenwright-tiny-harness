"""Split a command line like shlex.split() does with its default settings."""

_WHITESPACE = " \t\r\n"
_NO_QUOTE = "No closing quotation"
_NO_ESCAPE = "No escaped character"


def split(s: str) -> list[str]:
    """Split s into words using POSIX shell-like quoting and escaping rules."""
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
                raise ValueError(_NO_ESCAPE)
            word.append(escaped)
        elif ch == "'":
            for inner in chars:
                if inner == "'":
                    break
                word.append(inner)
            else:
                raise ValueError(_NO_QUOTE)
        elif ch == '"':
            for inner in chars:
                if inner == '"':
                    break
                if inner == "\\":
                    escaped = next(chars, None)
                    if escaped is None:
                        raise ValueError(_NO_ESCAPE)
                    if escaped not in ('"', "\\"):
                        word.append("\\")
                    word.append(escaped)
                else:
                    word.append(inner)
            else:
                raise ValueError(_NO_QUOTE)
        else:
            word.append(ch)

    if word is not None:
        words.append("".join(word))
    return words
