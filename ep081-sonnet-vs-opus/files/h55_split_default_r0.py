def split(s: str) -> list[str]:
    """Split a command line like shlex.split(s) with POSIX defaults.

    Implemented without importing shlex.
    """
    whitespace = " \t\r\n"
    words: list[str] = []
    cur: list[str] = []
    in_word = False  # True once a word has started (even if empty, via quotes)
    i = 0
    n = len(s)

    while i < n:
        c = s[i]

        if c in whitespace:
            if in_word:
                words.append("".join(cur))
                cur = []
                in_word = False
            i += 1

        elif c == "'":
            in_word = True
            j = s.find("'", i + 1)
            if j < 0:
                raise ValueError("No closing quotation")
            cur.append(s[i + 1:j])
            i = j + 1

        elif c == '"':
            in_word = True
            i += 1
            closed = False
            while i < n:
                ch = s[i]
                if ch == '"':
                    i += 1
                    closed = True
                    break
                if ch == "\\":
                    if i + 1 >= n:
                        raise ValueError("No escaped character")
                    nxt = s[i + 1]
                    if nxt in ('"', "\\"):
                        cur.append(nxt)
                    else:
                        cur.append("\\")
                        cur.append(nxt)
                    i += 2
                else:
                    cur.append(ch)
                    i += 1
            if not closed:
                raise ValueError("No closing quotation")

        elif c == "\\":
            in_word = True
            if i + 1 >= n:
                raise ValueError("No escaped character")
            cur.append(s[i + 1])
            i += 2

        else:
            in_word = True
            cur.append(c)
            i += 1

    if in_word:
        words.append("".join(cur))

    return words
