def split(s: str) -> list[str]:
    words: list[str] = []
    current: list[str] | None = None  # None means no word is in progress
    i = 0
    n = len(s)

    while i < n:
        c = s[i]
        i += 1

        if c in " \t\r\n":
            if current is not None:
                words.append("".join(current))
                current = None
            continue

        if current is None:
            current = []

        if c == "'":
            end = s.find("'", i)
            if end == -1:
                raise ValueError("No closing quotation")
            current.append(s[i:end])
            i = end + 1
        elif c == '"':
            while True:
                if i >= n:
                    raise ValueError("No closing quotation")
                c = s[i]
                i += 1
                if c == '"':
                    break
                if c == "\\":
                    if i >= n:
                        raise ValueError("No escaped character")
                    c = s[i]
                    i += 1
                    if c not in '"\\':
                        current.append("\\")
                current.append(c)
        elif c == "\\":
            if i >= n:
                raise ValueError("No escaped character")
            current.append(s[i])
            i += 1
        else:
            current.append(c)

    if current is not None:
        words.append("".join(current))
    return words
