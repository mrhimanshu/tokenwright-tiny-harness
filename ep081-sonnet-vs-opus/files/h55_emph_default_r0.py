import string

_ASCII_PUNCT = frozenset(string.punctuation)


class _Text:
    """A fully rendered HTML fragment (escaped text, code span, or emphasis tag)."""
    __slots__ = ("html",)

    def __init__(self, html):
        self.html = html


class _Delim:
    """A delimiter run of '*' or '_' that may still become emphasis."""
    __slots__ = ("ch", "count", "orig", "can_open", "can_close")

    def __init__(self, ch, count, can_open, can_close):
        self.ch = ch
        self.count = count
        self.orig = count
        self.can_open = can_open
        self.can_close = can_close


def _escape(s):
    return (s.replace("&", "&amp;")
             .replace("<", "&lt;")
             .replace(">", "&gt;")
             .replace('"', "&quot;"))


def _find(lst, obj):
    for i, x in enumerate(lst):
        if x is obj:
            return i
    raise ValueError("node not found")


def _process_emphasis(nodes, stack):
    """Process-emphasis algorithm from CommonMark (openers_bottom variant).

    `stack` is the delimiter stack (list, bottom first); it is consumed.
    Tags are inserted into `nodes` in place.
    """
    openers_bottom = {}
    ci = 0
    while ci < len(stack):
        closer = stack[ci]
        if not closer.can_close:
            ci += 1
            continue

        key = (closer.ch, closer.can_open, closer.orig % 3)
        bottom = openers_bottom.get(key)  # None means bottom of stack

        found = -1
        j = ci - 1
        while j >= 0:
            opener = stack[j]
            if bottom is not None and opener is bottom:
                break
            if opener.ch == closer.ch and opener.can_open:
                odd_match = (
                    (opener.can_close or closer.can_open)
                    and (opener.orig + closer.orig) % 3 == 0
                    and not (opener.orig % 3 == 0 and closer.orig % 3 == 0)
                )
                if not odd_match:
                    found = j
                    break
            j -= 1

        if found < 0:
            openers_bottom[key] = stack[ci - 1] if ci > 0 else None
            if not closer.can_open:
                stack.pop(ci)
            else:
                ci += 1
            continue

        opener = stack[found]
        use = 2 if (opener.count >= 2 and closer.count >= 2) else 1
        if use == 2:
            open_tag, close_tag = "<strong>", "</strong>"
        else:
            open_tag, close_tag = "<em>", "</em>"
        opener.count -= use
        closer.count -= use

        # Opener tag goes right after the opener's remaining text.
        o_idx = _find(nodes, opener)
        nodes.insert(o_idx + 1, _Text(open_tag))
        # Closer tag goes right before the closer's remaining text.
        c_idx = _find(nodes, closer)
        nodes.insert(c_idx, _Text(close_tag))

        # Remove delimiters strictly between opener and closer.
        del stack[found + 1:ci]
        ci = found + 1
        if opener.count == 0:
            stack.pop(found)
            ci -= 1
        if closer.count == 0:
            stack.pop(ci)
            # ci now points at the next delimiter

    stack.clear()


def render(text: str) -> str:
    nodes = []
    stack = []
    buf = []
    n = len(text)

    def flush():
        if buf:
            nodes.append(_Text(_escape("".join(buf))))
            buf.clear()

    i = 0
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n and text[i + 1] in _ASCII_PUNCT:
            buf.append(text[i + 1])
            i += 2
        elif c == "`":
            j = i
            while j < n and text[j] == "`":
                j += 1
            run = j - i
            # Search for a closing backtick string of exactly the same length.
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
            if found >= 0:
                content = text[j:found]
                if (len(content) >= 2 and content[0] == " " and content[-1] == " "
                        and content.strip(" ") != ""):
                    content = content[1:-1]
                flush()
                nodes.append(_Text("<code>" + _escape(content) + "</code>"))
                i = found + run
            else:
                buf.append("`" * run)
                i = j
        elif c in "*_":
            j = i
            while j < n and text[j] == c:
                j += 1
            before = text[i - 1] if i > 0 else " "
            after = text[j] if j < n else " "
            before_ws = before == " "
            after_ws = after == " "
            before_p = before in _ASCII_PUNCT
            after_p = after in _ASCII_PUNCT
            left_flanking = (not after_ws) and (
                (not after_p) or before_ws or before_p)
            right_flanking = (not before_ws) and (
                (not before_p) or after_ws or after_p)
            if c == "*":
                can_open = left_flanking
                can_close = right_flanking
            else:
                can_open = left_flanking and (
                    (not right_flanking) or before_p)
                can_close = right_flanking and (
                    (not left_flanking) or after_p)
            flush()
            d = _Delim(c, j - i, can_open, can_close)
            nodes.append(d)
            if can_open or can_close:
                stack.append(d)
            i = j
        else:
            buf.append(c)
            i += 1
    flush()

    _process_emphasis(nodes, stack)

    out = []
    for node in nodes:
        if isinstance(node, _Text):
            out.append(node.html)
        else:
            out.append(node.ch * node.count)
    return "".join(out)
