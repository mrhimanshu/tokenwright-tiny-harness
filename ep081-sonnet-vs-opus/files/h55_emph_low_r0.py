import string

_PUNCT = set(string.punctuation)


def _is_ws(ch):
    return ch == " " or ch == "\t" or ch == "\n" or ch == "\r" or ch == "\f" or ch == "\v"


def _esc(s):
    return (s.replace("&", "&amp;")
             .replace("<", "&lt;")
             .replace(">", "&gt;")
             .replace('"', "&quot;"))


def _flanks(before, after, ch):
    """Return (can_open, can_close) for a delimiter run of char ch."""
    ws_a = _is_ws(after)
    ws_b = _is_ws(before)
    p_a = after in _PUNCT
    p_b = before in _PUNCT
    left = (not ws_a) and (not p_a or ws_b or p_b)
    right = (not ws_b) and (not p_b or ws_a or p_a)
    if ch == "*":
        return left, right
    # underscore
    can_open = left and (not right or p_b)
    can_close = right and (not left or p_a)
    return can_open, can_close


def _process_emphasis(items):
    """items: list of [kind, value]; kind in 'text', 'html', 'delim'.
    Implements the CommonMark process-emphasis algorithm."""
    bottom = {}
    ci = 0
    while True:
        while ci < len(items) and not (items[ci][0] == "delim" and items[ci][1]["close"]):
            ci += 1
        if ci >= len(items):
            break
        closer = items[ci]
        cd = closer[1]
        key = (cd["ch"], cd["open"], cd["orig"] % 3)
        stop = bottom.get(key)  # None means search to the start
        found = None
        oi = ci - 1
        while oi >= 0:
            it = items[oi]
            if stop is not None and it is stop:
                break
            if it[0] == "delim" and it[1]["open"] and it[1]["ch"] == cd["ch"] and it[1]["n"] > 0:
                od = it[1]
                if (od["close"] or cd["open"]) and (od["orig"] + cd["orig"]) % 3 == 0 \
                        and not (od["orig"] % 3 == 0 and cd["orig"] % 3 == 0):
                    pass  # rule of 3 forbids this pair
                else:
                    found = oi
                    break
            oi -= 1

        if found is None:
            bottom[key] = items[ci - 1] if ci > 0 else None
            if not cd["open"]:
                items[ci] = ["text", cd["ch"] * cd["n"]]
            else:
                cd["close"] = False
            ci += 1
            continue

        opener = items[found]
        od = opener[1]
        use = 2 if (od["n"] >= 2 and cd["n"] >= 2) else 1
        od["n"] -= use
        cd["n"] -= use
        open_tag = "<strong>" if use == 2 else "<em>"
        close_tag = "</strong>" if use == 2 else "</em>"

        between = []
        for it in items[found + 1:ci]:
            if it[0] == "delim":
                d = it[1]
                d["open"] = False
                d["close"] = False
                between.append(["text", d["ch"] * d["n"]])
            else:
                between.append(it)

        left = items[:found]
        opener_part = [opener] if od["n"] > 0 else []
        closer_part = [closer] if cd["n"] > 0 else []
        rest = items[ci + 1:]
        items = (left + opener_part + [["html", open_tag]] + between
                 + [["html", close_tag]] + closer_part + rest)
        ci = len(left) + len(opener_part) + 1 + len(between) + 1

    out = []
    for it in items:
        if it[0] == "delim":
            out.append(["text", it[1]["ch"] * it[1]["n"]])
        else:
            out.append(it)
    return out


def render(text: str) -> str:
    s = text
    n_src = len(s)
    items = []
    buf = []

    def flush():
        if buf:
            items.append(["text", "".join(buf)])
            buf.clear()

    i = 0
    while i < n_src:
        c = s[i]
        if c == "\\":
            if i + 1 < n_src and s[i + 1] in _PUNCT:
                buf.append(s[i + 1])
                i += 2
            else:
                buf.append("\\")
                i += 1
        elif c == "`":
            m = i
            while m < n_src and s[m] == "`":
                m += 1
            run = m - i
            # search for a closing backtick run of exactly the same length
            k = m
            found = None
            while k < n_src:
                if s[k] == "`":
                    e = k
                    while e < n_src and s[e] == "`":
                        e += 1
                    if e - k == run:
                        found = k
                        break
                    k = e
                else:
                    k += 1
            if found is not None:
                content = s[m:found]
                if len(content) >= 2 and content[0] == " " and content[-1] == " " \
                        and content.strip(" ") != "":
                    content = content[1:-1]
                flush()
                items.append(["html", "<code>" + _esc(content) + "</code>"])
                i = found + run
            else:
                buf.append("`" * run)
                i = m
        elif c == "*" or c == "_":
            m = i
            while m < n_src and s[m] == c:
                m += 1
            count = m - i
            before = s[i - 1] if i > 0 else " "
            after = s[m] if m < n_src else " "
            can_open, can_close = _flanks(before, after, c)
            if c == "*":
                op, cl = can_open, can_close
            else:
                op, cl = can_open, can_close
            if op or cl:
                flush()
                items.append(["delim", {"ch": c, "n": count, "orig": count,
                                        "open": op, "close": cl}])
            else:
                buf.append(c * count)
            i = m
        else:
            buf.append(c)
            i += 1
    flush()

    items = _process_emphasis(items)

    out = []
    for kind, val in items:
        if kind == "text":
            out.append(_esc(val))
        else:
            out.append(val)
    return "".join(out)
