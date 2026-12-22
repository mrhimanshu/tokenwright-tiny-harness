"""Render one line of CommonMark inline content (emphasis, code, escapes)."""

_PUNCT = frozenset("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


class _Delim:
    __slots__ = ("char", "orig", "count", "can_open", "can_close",
                 "open_tags", "close_tags", "order")

    def __init__(self, char, count, can_open, can_close, order):
        self.char = char
        self.orig = count
        self.count = count
        self.can_open = can_open
        self.can_close = can_close
        self.open_tags = ""
        self.close_tags = ""
        self.order = order

    def html(self):
        return self.close_tags + self.char * self.count + self.open_tags


def _escape(s):
    return s.replace('"', "&quot;")


def _run_end(text, i):
    j = i
    while j < len(text) and text[j] == text[i]:
        j += 1
    return j


def _find_closing_backticks(text, start, length):
    i = text.find("`", start)
    while i != -1:
        j = _run_end(text, i)
        if j - i == length:
            return i
        i = text.find("`", j)
    return -1


def _tokenize(text):
    nodes = []
    delims = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n and text[i + 1] in _PUNCT:
            nodes.append(_escape(text[i + 1]))
            i += 2
        elif c == "`":
            j = _run_end(text, i)
            length = j - i
            close = _find_closing_backticks(text, j, length)
            if close == -1:
                nodes.append(text[i:j])
                i = j
                continue
            code = text[j:close]
            if code.startswith(" ") and code.endswith(" ") and code.strip(" "):
                code = code[1:-1]
            nodes.append("<code>" + _escape(code) + "</code>")
            i = close + length
        elif c in "*_":
            j = _run_end(text, i)
            before = text[i - 1] if i > 0 else " "
            after = text[j] if j < n else " "
            before_space, after_space = before.isspace(), after.isspace()
            before_punct, after_punct = before in _PUNCT, after in _PUNCT
            left = not after_space and (
                not after_punct or before_space or before_punct)
            right = not before_space and (
                not before_punct or after_space or after_punct)
            if c == "*":
                can_open, can_close = left, right
            else:
                can_open = left and (not right or before_punct)
                can_close = right and (not left or after_punct)
            delim = _Delim(c, j - i, can_open, can_close, len(delims))
            nodes.append(delim)
            delims.append(delim)
            i = j
        else:
            nodes.append(_escape(c))
            i += 1
    return nodes, delims


def _process_emphasis(stack):
    openers_bottom = {}
    pos = 0
    while pos < len(stack):
        closer = stack[pos]
        if not closer.can_close:
            pos += 1
            continue
        key = (closer.char, closer.can_open, closer.orig % 3)
        bottom = openers_bottom.get(key, -1)
        k = pos - 1
        found = False
        while k >= 0 and stack[k].order > bottom:
            opener = stack[k]
            if opener.char == closer.char and opener.can_open:
                odd_match = (
                    (closer.can_open or opener.can_close)
                    and (opener.orig + closer.orig) % 3 == 0
                    and not (opener.orig % 3 == 0 and closer.orig % 3 == 0)
                )
                if not odd_match:
                    found = True
                    break
            k -= 1

        if not found:
            openers_bottom[key] = closer.order - 1
            if closer.can_open:
                pos += 1
            else:
                del stack[pos]
            continue

        use = 2 if opener.count >= 2 and closer.count >= 2 else 1
        tag = "strong" if use == 2 else "em"
        opener.count -= use
        closer.count -= use
        opener.open_tags = f"<{tag}>" + opener.open_tags
        closer.close_tags += f"</{tag}>"

        del stack[k + 1:pos]
        pos = k + 1
        if opener.count == 0:
            del stack[k]
            pos -= 1
        if closer.count == 0:
            del stack[pos]


def render(text: str) -> str:
    nodes, delims = _tokenize(text)
    _process_emphasis(list(delims))
    return "".join(
        node if isinstance(node, str) else node.html() for node in nodes
    )
