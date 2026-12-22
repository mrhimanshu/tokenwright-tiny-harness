import string

_PUNCT = set(string.punctuation)


def _is_ws(c):
    return c == "" or c.isspace()


def _is_punct(c):
    return c != "" and c in _PUNCT


def _esc(s):
    return s.replace('"', "&quot;")


def _tokenize(text):
    nodes = []
    buf = []

    def flush():
        if buf:
            nodes.append({"t": "text", "s": "".join(buf)})
            buf.clear()

    n = len(text)
    i = 0
    while i < n:
        ch = text[i]

        # Backslash escapes of ASCII punctuation.
        if ch == "\\" and i + 1 < n and text[i + 1] in _PUNCT:
            buf.append(text[i + 1])
            i += 2
            continue

        # Backtick strings and code spans.
        if ch == "`":
            j = i
            while j < n and text[j] == "`":
                j += 1
            run = j - i
            k = j
            found = -1
            while k < n:
                if text[k] == "`":
                    m = k
                    while m < n and text[m] == "`":
                        m += 1
                    if m - k == run:
                        found = k
                        break
                    k = m
                else:
                    k += 1
            if found < 0:
                # Unmatched: literal backticks, continue after the run.
                buf.append("`" * run)
                i = j
                continue
            content = text[j:found]
            if (len(content) >= 2 and content[0] == " " and content[-1] == " "
                    and content.strip(" ") != ""):
                content = content[1:-1]
            flush()
            nodes.append({"t": "code", "s": content})
            i = found + run
            continue

        # Delimiter runs.
        if ch in "*_":
            j = i
            while j < n and text[j] == ch:
                j += 1
            run = j - i
            before = text[i - 1] if i > 0 else " "
            after = text[j] if j < n else " "
            left = (not _is_ws(after)) and (
                not _is_punct(after) or _is_ws(before) or _is_punct(before))
            right = (not _is_ws(before)) and (
                not _is_punct(before) or _is_ws(after) or _is_punct(after))
            if ch == "*":
                can_open, can_close = left, right
            else:
                can_open = left and (not right or _is_punct(before))
                can_close = right and (not left or _is_punct(after))
            flush()
            nodes.append({
                "t": "delim", "c": ch, "n": run, "orig": run,
                "open": can_open, "close": can_close, "active": True,
                "opens": [], "closes": [],
            })
            i = j
            continue

        buf.append(ch)
        i += 1

    flush()
    return nodes


def _process_emphasis(nodes):
    bottom = {}
    i = 0
    while True:
        j = None
        for idx in range(i, len(nodes)):
            nd = nodes[idx]
            if nd["t"] == "delim" and nd["active"] and nd["close"]:
                j = idx
                break
        if j is None:
            break

        closer = nodes[j]
        c = closer["c"]
        key = (c, closer["open"], closer["orig"] % 3)
        bot = bottom.get(key, -1)

        found = None
        k = j - 1
        while k > bot:
            o = nodes[k]
            if (o["t"] == "delim" and o["active"] and o["c"] == c and o["open"]):
                if ((o["close"] or closer["open"])
                        and (o["orig"] + closer["orig"]) % 3 == 0
                        and not (o["orig"] % 3 == 0 and closer["orig"] % 3 == 0)):
                    pass  # rule of 3 forbids this pair
                else:
                    found = k
                    break
            k -= 1

        if found is None:
            bottom[key] = j - 1
            if not closer["open"]:
                closer["active"] = False
            i = j + 1
            continue

        opener = nodes[found]
        use = 2 if (opener["n"] >= 2 and closer["n"] >= 2) else 1
        opener["n"] -= use
        closer["n"] -= use
        if use == 2:
            opener["opens"].insert(0, "<strong>")
            closer["closes"].append("</strong>")
        else:
            opener["opens"].insert(0, "<em>")
            closer["closes"].append("</em>")

        for m in range(found + 1, j):
            if nodes[m]["t"] == "delim":
                nodes[m]["active"] = False

        if opener["n"] == 0:
            opener["active"] = False
        if closer["n"] == 0:
            closer["active"] = False
            i = j + 1
        else:
            i = j


def render(text: str) -> str:
    nodes = _tokenize(text)
    _process_emphasis(nodes)
    out = []
    for nd in nodes:
        t = nd["t"]
        if t == "text":
            out.append(_esc(nd["s"]))
        elif t == "code":
            out.append("<code>" + _esc(nd["s"]) + "</code>")
        else:
            out.append("".join(nd["closes"]))
            out.append(nd["c"] * nd["n"])
            out.append("".join(nd["opens"]))
    return "".join(out)
