import re
import string

_PUNCT = frozenset(string.punctuation)
_TICKS = re.compile(r"`+")


def _escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


class _Delim:
    __slots__ = ("pos", "char", "num", "orig", "can_open", "can_close",
                 "pre", "post")

    def __init__(self, pos, char, num, can_open, can_close):
        self.pos = pos
        self.char = char
        self.num = num
        self.orig = num
        self.can_open = can_open
        self.can_close = can_close
        self.pre = ""   # closing tags, emitted before the leftover characters
        self.post = ""  # opening tags, emitted after the leftover characters

    def html(self):
        return self.pre + self.char * self.num + self.post


def _make_delim(text, start, end):
    char = text[start]
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "
    before_ws = before.isspace()
    after_ws = after.isspace()
    before_p = before in _PUNCT
    after_p = after in _PUNCT

    left = not after_ws and (not after_p or before_ws or before_p)
    right = not before_ws and (not before_p or after_ws or after_p)

    if char == "_":
        can_open = left and (not right or before_p)
        can_close = right and (not left or after_p)
    else:
        can_open = left
        can_close = right
    return _Delim(start, char, end - start, can_open, can_close)


def _process_emphasis(stack):
    bottoms = {}
    i = 0
    while i < len(stack):
        closer = stack[i]
        if not closer.can_close:
            i += 1
            continue

        key = (closer.char, closer.can_open, closer.orig % 3)
        bottom = bottoms.get(key, -1)
        j = i - 1
        found = False
        while j >= 0 and stack[j].pos > bottom:
            opener = stack[j]
            if opener.char == closer.char and opener.can_open:
                odd = (
                    (closer.can_open or opener.can_close)
                    and closer.orig % 3 != 0
                    and (opener.orig + closer.orig) % 3 == 0
                )
                if not odd:
                    found = True
                    break
            j -= 1

        if found:
            opener = stack[j]
            use = 2 if opener.num >= 2 and closer.num >= 2 else 1
            tag = "strong" if use == 2 else "em"
            opener.num -= use
            closer.num -= use
            opener.post = "<" + tag + ">" + opener.post
            closer.pre += "</" + tag + ">"
            # Drop all delimiters between opener and closer.
            del stack[j + 1:i]
            i = j + 1
            if opener.num == 0:
                del stack[j]
                i -= 1
            if closer.num == 0:
                del stack[i]
        else:
            bottoms[key] = stack[i - 1].pos if i > 0 else -1
            if closer.can_open:
                i += 1
            else:
                del stack[i]


def render(text: str) -> str:
    nodes = []  # str (finished HTML) or _Delim
    stack = []
    n = len(text)
    i = 0
    while i < n:
        c = text[i]
        if c == "\\":
            if i + 1 < n and text[i + 1] in _PUNCT:
                nodes.append(_escape(text[i + 1]))
                i += 2
            else:
                nodes.append("\\")
                i += 1
        elif c == "`":
            end = _TICKS.match(text, i).end()
            length = end - i
            for m in _TICKS.finditer(text, end):
                if m.end() - m.start() == length:
                    code = text[end:m.start()]
                    if (
                        code[0] == " "
                        and code[-1] == " "
                        and code.strip(" ")
                    ):
                        code = code[1:-1]
                    nodes.append("<code>" + _escape(code) + "</code>")
                    i = m.end()
                    break
            else:
                nodes.append(text[i:end])
                i = end
        elif c == "*" or c == "_":
            end = i
            while end < n and text[end] == c:
                end += 1
            delim = _make_delim(text, i, end)
            nodes.append(delim)
            stack.append(delim)
            i = end
        else:
            end = i + 1
            while end < n and text[end] not in "\\`*_":
                end += 1
            nodes.append(_escape(text[i:end]))
            i = end

    _process_emphasis(stack)
    return "".join(x if isinstance(x, str) else x.html() for x in nodes)
