"""Render one line of CommonMark inline content (emphasis, code spans, escapes)."""

# ASCII punctuation, as defined by CommonMark.
_PUNCT = frozenset("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


class _Delim:
    """A run of * or _ characters, with the tags attached to it by matching."""

    def __init__(self, ident, char, count, can_open, can_close):
        self.ident = ident
        self.char = char
        self.count = count          # characters not yet used
        self.orig = count           # original run length (for the rule of 3)
        self.can_open = can_open
        self.can_close = can_close
        self.opens = []             # opening tags, innermost first
        self.closes = []            # closing tags, innermost first

    def html(self):
        return (
            "".join(self.closes)
            + self.char * self.count
            + "".join(reversed(self.opens))
        )


def _escape(s):
    # The input alphabet has no &, < or >, but escaping them is harmless.
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _run_end(text, start):
    """Return the index just past the run of identical characters at start."""
    end = start
    while end < len(text) and text[end] == text[start]:
        end += 1
    return end


def _find_closing_backticks(text, start, length):
    """Return the start of the next backtick run of exactly this length, or -1."""
    i = text.find("`", start)
    while i != -1:
        end = _run_end(text, i)
        if end - i == length:
            return i
        i = text.find("`", end)
    return -1


def _make_delim(text, start, end, ident):
    char = text[start]
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "

    before_space = before.isspace()
    after_space = after.isspace()
    before_punct = before in _PUNCT
    after_punct = after in _PUNCT

    left = not after_space and (not after_punct or before_space or before_punct)
    right = not before_space and (not before_punct or after_space or after_punct)

    if char == "*":
        can_open, can_close = left, right
    else:
        can_open = left and (not right or before_punct)
        can_close = right and (not left or after_punct)

    return _Delim(ident, char, end - start, can_open, can_close)


def _tokenize(text):
    """Split into a list of HTML strings and _Delim objects."""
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
            end = _run_end(text, i)
            length = end - i
            close = _find_closing_backticks(text, end, length)
            if close == -1:
                nodes.append("`" * length)
                i = end
            else:
                code = text[end:close]
                if code.startswith(" ") and code.endswith(" ") and code.strip(" "):
                    code = code[1:-1]
                nodes.append("<code>" + _escape(code) + "</code>")
                i = close + length
        elif c in "*_":
            end = _run_end(text, i)
            delim = _make_delim(text, i, end, len(delims))
            nodes.append(delim)
            delims.append(delim)
            i = end
        else:
            nodes.append(_escape(c))
            i += 1
    return nodes, delims


def _process_emphasis(delims):
    stack = list(delims)
    openers_bottom = {}
    i = 0
    while i < len(stack):
        closer = stack[i]
        if not closer.can_close:
            i += 1
            continue

        key = (closer.char, closer.can_open, closer.orig % 3)
        bottom = openers_bottom.get(key, -1)
        j = i - 1
        found = False
        while j >= 0 and stack[j].ident > bottom:
            opener = stack[j]
            if opener.char == closer.char and opener.can_open:
                odd_match = (
                    (closer.can_open or opener.can_close)
                    and closer.orig % 3 != 0
                    and (opener.orig + closer.orig) % 3 == 0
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
        opener.opens.append(f"<{tag}>")
        closer.closes.append(f"</{tag}>")

        # Delimiters between the opener and closer can no longer match.
        del stack[j + 1:i]
        i = j + 1
        if opener.count == 0:
            del stack[j]
            i -= 1
        if closer.count == 0:
            del stack[i]


def render(text: str) -> str:
    nodes, delims = _tokenize(text)
    _process_emphasis(delims)
    return "".join(
        node.html() if isinstance(node, _Delim) else node for node in nodes
    )
