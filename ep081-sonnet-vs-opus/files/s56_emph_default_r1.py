"""Render one line of CommonMark inline content (emphasis, code spans, escapes)."""

import string

_PUNCT = frozenset(string.punctuation)


class _Delim:
    """A run of * or _ characters that may open and/or close emphasis."""

    def __init__(self, ident, char, length, can_open, can_close):
        self.ident = ident
        self.char = char
        self.count = length      # characters not yet used
        self.length = length     # original run length (for the rule of 3)
        self.can_open = can_open
        self.can_close = can_close
        self.opens = []          # opening tags, outermost first
        self.closes = []         # closing tags, innermost first

    def html(self):
        return "".join(self.closes) + self.char * self.count + "".join(self.opens)


def _escape(s):
    return s.replace('"', "&quot;")


def _run_end(text, i):
    """Return the index just past the run of text[i] starting at i."""
    j = i
    while j < len(text) and text[j] == text[i]:
        j += 1
    return j


def _find_closing_backticks(text, start, length):
    """Return the start of the next backtick string of exactly this length, or -1."""
    i = text.find("`", start)
    while i != -1:
        j = _run_end(text, i)
        if j - i == length:
            return i
        i = text.find("`", j)
    return -1


def _flanking(text, start, end):
    """Return (can_open, can_close) for the delimiter run text[start:end]."""
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "
    before_space, after_space = before.isspace(), after.isspace()
    before_punct, after_punct = before in _PUNCT, after in _PUNCT

    left = not after_space and (not after_punct or before_space or before_punct)
    right = not before_space and (not before_punct or after_space or after_punct)

    if text[start] == "*":
        return left, right
    return (left and (not right or before_punct),
            right and (not left or after_punct))


def _tokenize(text):
    """Split text into HTML strings and _Delim objects."""
    nodes = []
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
            can_open, can_close = _flanking(text, i, j)
            delim = _Delim(len(delims), c, j - i, can_open, can_close)
            nodes.append(delim)
            delims.append(delim)
            i = j
        else:
            nodes.append(_escape(c))
            i += 1
    return nodes, delims


def _process_emphasis(delims):
    """Match openers with closers, recording tags on the delimiter objects."""
    stack = list(delims)
    openers_bottom = {}
    i = 0
    while i < len(stack):
        closer = stack[i]
        if not closer.can_close:
            i += 1
            continue

        key = (closer.char, closer.can_open, closer.length % 3)
        bottom = openers_bottom.get(key, -1)
        j = i - 1
        found = False
        while j >= 0 and stack[j].ident > bottom:
            opener = stack[j]
            if opener.char == closer.char and opener.can_open:
                odd_match = (
                    (opener.can_close or closer.can_open)
                    and (opener.length + closer.length) % 3 == 0
                    and not (opener.length % 3 == 0 and closer.length % 3 == 0)
                )
                if not odd_match:
                    found = True
                    break
            j -= 1

        if not found:
            openers_bottom[key] = stack[i - 1].ident if i > 0 else -1
            if closer.can_open:
                i += 1
            else:
                del stack[i]
            continue

        opener = stack[j]
        use = 2 if opener.count >= 2 and closer.count >= 2 else 1
        tag = "strong" if use == 2 else "em"
        opener.count -= use
        closer.count -= use
        opener.opens.insert(0, f"<{tag}>")
        closer.closes.append(f"</{tag}>")

        # Delimiters between the pair can no longer match anything.
        del stack[j + 1:i]
        i = j + 1
        if opener.count == 0:
            del stack[j]
            i -= 1
        if closer.count == 0:
            del stack[i]


def render(text: str) -> str:
    """Render a single line of Markdown inline content to HTML."""
    nodes, delims = _tokenize(text)
    _process_emphasis(delims)
    return "".join(
        node.html() if isinstance(node, _Delim) else node
        for node in nodes
    )
