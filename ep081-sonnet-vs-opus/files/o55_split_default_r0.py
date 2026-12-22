"""A POSIX-style command-line splitter that follows ``shlex.split`` with its default settings."""

_WHITESPACE = " \t\r\n"


def split(s: str) -> list[str]:
    """Split *s* into words the way ``shlex.split(s)`` does in POSIX mode.

    Raises ValueError("No closing quotation") for an unclosed quote and
    ValueError("No escaped character") for a trailing backslash that is
    not inside single quotes.
    """
    words: list[str] = []
    token: list[str] = []
    in_word = False      # True once a word has started (even an empty quoted one)
    state = None         # None (outside quotes), "'" or '"'
    i = 0
    n = len(s)

    while i < n:
        c = s[i]
        if state is None:
            if c in _WHITESPACE:
                if in_word:
                    words.append("".join(token))
                    token = []
                    in_word = False
            elif c == "\\":
                if i + 1 >= n:
                    raise ValueError("No escaped character")
                i += 1
                token.append(s[i])
                in_word = True
            elif c == "'" or c == '"':
                state = c
                in_word = True
            else:
                token.append(c)
                in_word = True
        elif state == "'":
            if c == "'":
                state = None
            else:
                token.append(c)
        else:  # inside double quotes
            if c == '"':
                state = None
            elif c == "\\":
                if i + 1 >= n:
                    raise ValueError("No escaped character")
                i += 1
                nxt = s[i]
                if nxt != '"' and nxt != "\\":
                    token.append("\\")
                token.append(nxt)
            else:
                token.append(c)
        i += 1

    if state is not None:
        raise ValueError("No closing quotation")
    if in_word:
        words.append("".join(token))
    return words
