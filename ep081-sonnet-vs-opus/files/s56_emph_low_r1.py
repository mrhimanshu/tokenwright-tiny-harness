"""Render one line of CommonMark 0.31.2 inline content (restricted alphabet)."""

import string

_PUNCT = frozenset(string.punctuation)


class _Delim:
    """A run of '*' or '_' that may open and/or close emphasis."""

    def __init__(self, char, length, can_open, can_close, seq):
        self.char = char
        self.length = length        # characters not yet consumed
        self.orig = length          # original run length (for the rule of 3)
        self.can_open = can_open
        self.can_close = can_close
        self.seq = seq              # position order in the line
        self.open_tags = []         # outermost first
        self.close_tags = []        # innermost first

    def html(self):
        return (
            "".join(self.close_tags)
            + self.char * self.length
            + "".join(self.open_tags)
        )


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


def _make_delim(text, start, end, seq):
    char = text[start]
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "

    before_space, after_space = before.isspace(), after.isspace()
    before_punct, after_punct = before in _PUNCT, after in _PUNCT

    left = not after_space and (not after_punct or before_space or before_punct)
    right = not before_space and (not before_punct or after_space or after_punct)

    if char == "*":
        can_open, can_close = left, right
    else:
        can_open = left and (not right or before_punct)
        can_close = right and (not left or after_punct)

    return _Delim(char, end - start, can_open, can_close, seq)


def _tokenize(text):
    nodes = []  # str (finished HTML) or _Delim
    delims = []
    i = 0
    n = len(text)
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
            delim = _make_delim(text, i, j, len(delims))
            nodes.append(delim)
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
        bottom = openers_bottom.get(key, -1)
        k = i - 1
        found = False
        while k >= 0 and stack[k].seq > bottom:
            opener = stack[k]
            if opener.char == closer.char and opener.can_open:
                blocked = (
                    (closer.can_open or opener.can_close)
                    and (opener.orig + closer.orig) % 3 == 0
                    and not (opener.orig % 3 == 0 and closer.orig % 3 == 0)
                )
                if not blocked:
                    found = True
                    break
            k -= 1

        if not found:
            openers_bottom[key] = stack[i - 1].seq if i > 0 else -1
            if closer.can_open:
                i += 1
            else:
                del stack[i]
            continue

        opener = stack[k]
        use = 2 if opener.length >= 2 and closer.length >= 2 else 1
        tag = "strong" if use == 2 else "em"
        opener.length -= use
        closer.length -= use
        opener.open_tags.insert(0, f"<{tag}>")
        closer.close_tags.append(f"</{tag}>")

        # Drop all delimiters between the opener and the closer.
        del stack[k + 1:i]
        i = k + 1
        if opener.length == 0:
            del stack[k]
            i -= 1
        if closer.length == 0:
            del stack[i]


def render(text: str) -> str:
    """Render a single line of Markdown inline content to HTML."""
    nodes, delims = _tokenize(text)
    _process_emphasis(list(delims))
    return "".join(
        node if isinstance(node, str) else node.html() for node in nodes
    )
