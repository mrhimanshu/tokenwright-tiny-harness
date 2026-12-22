"""Render one line of CommonMark inline content (emphasis, code, escapes)."""

import string

_PUNCT = frozenset(string.punctuation)


class _Delim:
    """A run of * or _ characters that may open and/or close emphasis."""

    def __init__(self, ident, char, length, can_open, can_close):
        self.ident = ident
        self.char = char
        self.num = length
        self.orig = length
        self.can_open = can_open
        self.can_close = can_close
        self.close_tags = []  # in output order (innermost first)
        self.open_tags = []   # in reverse output order (innermost first)

    def html(self):
        return (
            "".join(self.close_tags)
            + self.char * self.num
            + "".join(reversed(self.open_tags))
        )


def _escape(s):
    return s.replace('"', "&quot;")


def _run_end(text, i):
    """Return the index just past the run of identical characters at i."""
    j = i
    while j < len(text) and text[j] == text[i]:
        j += 1
    return j


def _find_backtick_closer(text, start, length):
    """Return the start of the next backtick run of exactly `length`, or -1."""
    i = text.find("`", start)
    while i != -1:
        j = _run_end(text, i)
        if j - i == length:
            return i
        i = text.find("`", j)
    return -1


def _tokenize(text):
    nodes = []   # str (finished HTML) or _Delim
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
            k = _find_backtick_closer(text, j, length)
            if k == -1:
                nodes.append(text[i:j])
                i = j
                continue
            code = text[j:k]
            if code.startswith(" ") and code.endswith(" ") and code.strip(" "):
                code = code[1:-1]
            nodes.append("<code>" + _escape(code) + "</code>")
            i = k + length
        elif c in "*_":
            j = _run_end(text, i)
            before = text[i - 1] if i > 0 else " "
            after = text[j] if j < n else " "
            before_space = before.isspace()
            after_space = after.isspace()
            before_punct = before in _PUNCT
            after_punct = after in _PUNCT
            left = not after_space and (
                not after_punct or before_space or before_punct
            )
            right = not before_space and (
                not before_punct or after_space or after_punct
            )
            if c == "*":
                can_open, can_close = left, right
            else:
                can_open = left and (not right or before_punct)
                can_close = right and (not left or after_punct)
            delim = _Delim(len(delims), c, j - i, can_open, can_close)
            nodes.append(delim)
            if can_open or can_close:
                delims.append(delim)
            i = j
        else:
            nodes.append(_escape(c))
            i += 1
    return nodes, delims


def _process_emphasis(stack):
    openers_bottom = {}
    i = 0
    while i < len(stack):
        closer = stack[i]
        if not closer.can_close:
            i += 1
            continue
        key = (closer.char, closer.can_open, closer.orig % 3)
        bottom = openers_bottom.get(key, 0)
        j = i - 1
        while j >= 0 and stack[j].ident >= bottom:
            opener = stack[j]
            if opener.char == closer.char and opener.can_open:
                odd_match = (
                    (closer.can_open or opener.can_close)
                    and closer.orig % 3 != 0
                    and (opener.orig + closer.orig) % 3 == 0
                )
                if not odd_match:
                    break
            j -= 1
        else:
            openers_bottom[key] = closer.ident
            if closer.can_open:
                i += 1
            else:
                del stack[i]
            continue

        opener = stack[j]
        use = 2 if opener.num >= 2 and closer.num >= 2 else 1
        tag = "strong" if use == 2 else "em"
        opener.num -= use
        closer.num -= use
        opener.open_tags.append(f"<{tag}>")
        closer.close_tags.append(f"</{tag}>")

        del stack[j + 1:i]
        i = j + 1
        if opener.num == 0:
            del stack[j]
            i -= 1
        if closer.num == 0:
            del stack[i]


def render(text: str) -> str:
    nodes, delims = _tokenize(text)
    _process_emphasis(delims)
    return "".join(
        node if isinstance(node, str) else node.html() for node in nodes
    )
