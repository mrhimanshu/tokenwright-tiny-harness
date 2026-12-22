import re
import string

_PUNCT = frozenset(string.punctuation)
_TICKS = re.compile(r"`+")
_ESC = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}


def _escape(s: str) -> str:
    return "".join(_ESC.get(c, c) for c in s)


class _Delim:
    __slots__ = ("ch", "num", "orig", "can_open", "can_close",
                 "opens", "closes")

    def __init__(self, ch, num, can_open, can_close):
        self.ch = ch
        self.num = num
        self.orig = num
        self.can_open = can_open
        self.can_close = can_close
        self.opens = []   # opening tags, innermost first
        self.closes = []  # closing tags, innermost first

    def html(self) -> str:
        return ("".join(self.closes) + self.ch * self.num
                + "".join(reversed(self.opens)))


def _make_delim(text: str, start: int, end: int) -> _Delim:
    ch = text[start]
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "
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
    return _Delim(ch, end - start, can_open, can_close)


def _process_emphasis(delims) -> None:
    stack = []    # indices of active potential openers
    bottoms = {}  # closer kind -> lowest index still worth searching
    for i, closer in enumerate(delims):
        if closer.can_close:
            key = (closer.ch, closer.can_open, closer.orig % 3)
            while closer.num:
                bottom = bottoms.get(key, 0)
                pos = len(stack) - 1
                found = False
                while pos >= 0 and stack[pos] >= bottom:
                    op = delims[stack[pos]]
                    if op.ch == closer.ch:
                        odd = ((closer.can_open or op.can_close)
                               and closer.orig % 3 != 0
                               and (op.orig + closer.orig) % 3 == 0)
                        if not odd:
                            found = True
                            break
                    pos -= 1
                if not found:
                    bottoms[key] = i
                    break
                del stack[pos + 1:]
                use = 2 if op.num >= 2 and closer.num >= 2 else 1
                tag = "strong" if use == 2 else "em"
                op.num -= use
                closer.num -= use
                op.opens.append(f"<{tag}>")
                closer.closes.append(f"</{tag}>")
                if op.num == 0:
                    stack.pop()
        if closer.can_open and closer.num:
            stack.append(i)


def render(text: str) -> str:
    n = len(text)

    # Positions of all maximal backtick runs, grouped by length (reversed so
    # that the earliest remaining one can be popped from the end).
    runs = {}
    for m in _TICKS.finditer(text):
        runs.setdefault(m.end() - m.start(), []).append(m.start())
    for lst in runs.values():
        lst.reverse()

    parts = []
    delims = []
    i = 0
    while i < n:
        c = text[i]
        if c == "\\":
            if i + 1 < n and text[i + 1] in _PUNCT:
                parts.append(_escape(text[i + 1]))
                i += 2
            else:
                parts.append("\\")
                i += 1
        elif c == "`":
            end = i
            while end < n and text[end] == "`":
                end += 1
            size = end - i
            candidates = runs.get(size, [])
            while candidates and candidates[-1] < end:
                candidates.pop()
            if candidates:
                close = candidates[-1]
                code = text[end:close].replace("\n", " ")
                if (len(code) >= 2 and code[0] == " " and code[-1] == " "
                        and code.strip(" ")):
                    code = code[1:-1]
                parts.append("<code>" + _escape(code) + "</code>")
                i = close + size
            else:
                parts.append("`" * size)
                i = end
        elif c in "*_":
            end = i
            while end < n and text[end] == c:
                end += 1
            d = _make_delim(text, i, end)
            delims.append(d)
            parts.append(d)
            i = end
        else:
            parts.append(_escape(c))
            i += 1

    _process_emphasis(delims)
    return "".join(p if isinstance(p, str) else p.html() for p in parts)
