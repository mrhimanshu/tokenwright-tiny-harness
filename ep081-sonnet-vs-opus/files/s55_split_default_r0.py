def split(s: str) -> list[str]:
    whitespace = ' \t\r\n'
    result = []
    token = ''
    quoted = False
    in_word = False  # state 'a' vs ' '
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        i += 1
        if c in whitespace:
            if in_word or token or quoted:
                result.append(token)
            token = ''
            quoted = False
            in_word = False
        elif c == '\\':
            if i >= n:
                raise ValueError("No escaped character")
            token += s[i]
            i += 1
            in_word = True
        elif c == "'":
            quoted = True
            in_word = True
            end = s.find("'", i)
            if end == -1:
                raise ValueError("No closing quotation")
            token += s[i:end]
            i = end + 1
        elif c == '"':
            quoted = True
            in_word = True
            while True:
                if i >= n:
                    raise ValueError("No closing quotation")
                d = s[i]
                i += 1
                if d == '"':
                    break
                if d == '\\':
                    if i >= n:
                        raise ValueError("No escaped character")
                    e = s[i]
                    i += 1
                    if e != '"' and e != '\\':
                        token += '\\'
                    token += e
                else:
                    token += d
        else:
            token += c
            in_word = True
    if in_word or token or quoted:
        result.append(token)
    return result
