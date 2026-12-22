def split(s: str) -> list[str]:
    """Split a command line like shlex.split(s) in POSIX mode (no comments)."""
    WHITESPACE = " \t\r\n"
    words: list[str] = []
    buf: list[str] = []
    active = False      # a word is currently being built (may be empty but quoted)
    quote = None        # None, "'" or '"'
    n = len(s)
    i = 0

    while i < n:
        c = s[i]

        if quote is None:
            if c in WHITESPACE:
                if active:
                    words.append("".join(buf))
                    buf = []
                    active = False
            elif c == "'":
                quote = "'"
                active = True
            elif c == '"':
                quote = '"'
                active = True
            elif c == "\\":
                if i + 1 >= n:
                    raise ValueError("No escaped character")
                buf.append(s[i + 1])
                active = True
                i += 1
            else:
                buf.append(c)
                active = True

        elif quote == "'":
            if c == "'":
                quote = None
            else:
                buf.append(c)

        else:  # double quote
            if c == '"':
                quote = None
            elif c == "\\":
                if i + 1 >= n:
                    raise ValueError("No escaped character")
                nxt = s[i + 1]
                if nxt in ('"', "\\"):
                    buf.append(nxt)
                else:
                    buf.append("\\")
                    buf.append(nxt)
                i += 1
            else:
                buf.append(c)

        i += 1

    if quote is not None:
        raise ValueError("No closing quotation")
    if active:
        words.append("".join(buf))
    return words
