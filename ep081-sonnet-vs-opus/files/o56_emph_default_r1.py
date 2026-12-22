import string

_PUNCT = frozenset(string.punctuation)


def _escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


class _Delim:
    __slots__ = ("idx", "ch", "orig", "count", "can_open", "can_close",
                 "closing", "opening")

    def __init__(self, idx, ch, count, can_open, can_close):
        self.idx = idx
        self.ch = ch
        self.orig = count
        self.count = count
        self.can_open = can_open
        self.can_close = can_close
        self.closing = []  # closing tags, in match order (inner to outer)
        self.opening = []  # opening tags, in match order (inner to outer)

    def html(self):
        return (
            "".join(self.closing)
            + self.ch * self.count
            + "".join(reversed(self.opening))
        )


def _run_end(text, i):
    ch = text[i]
    j = i
    while j < len(text) and text[j] == ch:
        j += 1
    return j


def _find_closing_backticks(text, start, length):
    """Return the index of the next backtick run of exactly `length`, or -1."""
    i = text.find("`", start)
    while i != -1:
        j = _run_end(text, i)
        if j - i == length:
            return i
        i = text.find("`", j)
    return -1


def _make_delim(text, i, j, idx):
    ch = text[i]
    before = text[i - 1] if i > 0 else " "
    after = text[j] if j < len(text) else " "
    before_ws = before.isspace()
    after_ws = after.isspace()
    before_p = before in _PUNCT
    after_p = after in _PUNCT

    left = not after_ws and (not after_p or before_ws or before_p)
    right = not before_ws and (not before_p or after_ws or after_p)

    if ch == "_":
        can_open = left and (not right or before_p)
        can_close = right and (not left or after_p)
    else:
        can_open = left
        can_close = right
    return _Delim(idx, ch, j - i, can_open, can_close)


def _process_emphasis(delims):
    stack = list(delims)
    bottoms = {}
    c = 0
    while c < len(stack):
        closer = stack[c]
        if not closer.can_close:
            c += 1
            continue

        key = (closer.ch, closer.can_open, closer.orig % 3)
        bottom = bottoms.get(key, -1)
        j = c - 1
        found = False
        while j >= 0 and stack[j].idx > bottom:
            op = stack[j]
            if op.ch == closer.ch and op.can_open:
                blocked = (
                    (op.can_close or closer.can_open)
                    and (op.orig + closer.orig) % 3 == 0
                    and not (op.orig % 3 == 0 and closer.orig % 3 == 0)
                )
                if not blocked:
                    found = True
                    break
            j -= 1

        if not found:
            bottoms[key] = stack[c - 1].idx if c > 0 else -1
            if closer.can_open:
                c += 1
            else:
                del stack[c]
            continue

        opener = stack[j]
        if opener.count >= 2 and closer.count >= 2:
            n, tag = 2, "strong"
        else:
            n, tag = 1, "em"
        opener.count -= n
        closer.count -= n
        opener.opening.append("<" + tag + ">")
        closer.closing.append("</" + tag + ">")

        # Drop delimiters between the opener and the closer.
        del stack[j + 1:c]
        c = j + 1
        if opener.count == 0:
            del stack[j]
            c -= 1
        if closer.count == 0:
            del stack[c]


def render(text: str) -> str:
    parts = []   # strings (finished HTML) or _Delim objects
    delims = []
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if ch == "\\":
            if i + 1 < n and text[i + 1] in _PUNCT:
                parts.append(_escape(text[i + 1]))
                i += 2
            else:
                parts.append("\\")
                i += 1
        elif ch == "`":
            j = _run_end(text, i)
            k = _find_closing_backticks(text, j, j - i)
            if k == -1:
                parts.append(text[i:j])
                i = j
            else:
                code = text[j:k]
                if code[0] == " " and code[-1] == " " and code.strip(" "):
                    code = code[1:-1]
                parts.append("<code>" + _escape(code) + "</code>")
                i = k + (j - i)
        elif ch in "*_":
            j = _run_end(text, i)
            d = _make_delim(text, i, j, len(delims))
            delims.append(d)
            parts.append(d)
            i = j
        else:
            j = i + 1
            while j < n and text[j] not in "\\`*_":
                j += 1
            parts.append(_escape(text[i:j]))
            i = j

    _process_emphasis(delims)
    return "".join(p if isinstance(p, str) else p.html() for p in parts)
