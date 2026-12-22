"""Render one line of CommonMark (0.31.2) inline content to HTML.

Supports emphasis, strong emphasis, code spans and backslash escapes.
"""

import string

_PUNCTUATION = frozenset(string.punctuation)


class _Delimiter:
    """A run of '*' or '_' characters that may open or close emphasis."""

    def __init__(self, ident, char, count, can_open, can_close):
        self.ident = ident          # increasing position in the line
        self.char = char
        self.count = count          # characters not yet used
        self.original = count       # original run length (rule of 3)
        self.can_open = can_open
        self.can_close = can_close
        self.opening = ""           # tags emitted after the leftover chars
        self.closing = ""           # tags emitted before the leftover chars

    def html(self):
        return self.closing + self.char * self.count + self.opening


def _escape(s):
    return s.replace('"', "&quot;")


def _run_end(text, start):
    """Return the index just past the run of identical characters at start."""
    end = start
    while end < len(text) and text[end] == text[start]:
        end += 1
    return end


def _find_closing_backticks(text, start, length):
    """Find the next backtick string of exactly `length`; return its start or -1."""
    i = text.find("`", start)
    while i != -1:
        end = _run_end(text, i)
        if end - i == length:
            return i
        i = text.find("`", end)
    return -1


def _make_delimiter(text, start, end, ident):
    char = text[start]
    # The start and end of the line count as whitespace.
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "

    before_space = before.isspace()
    after_space = after.isspace()
    before_punct = before in _PUNCTUATION
    after_punct = after in _PUNCTUATION

    left = not after_space and (not after_punct or before_space or before_punct)
    right = not before_space and (not before_punct or after_space or after_punct)

    if char == "*":
        can_open, can_close = left, right
    else:
        can_open = left and (not right or before_punct)
        can_close = right and (not left or after_punct)

    return _Delimiter(ident, char, end - start, can_open, can_close)


def _tokenize(text):
    """Split into a list of HTML strings and _Delimiter objects."""
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\\":
            if i + 1 < n and text[i + 1] in _PUNCTUATION:
                tokens.append(_escape(text[i + 1]))
                i += 2
            else:
                tokens.append("\\")
                i += 1
        elif c == "`":
            end = _run_end(text, i)
            length = end - i
            close = _find_closing_backticks(text, end, length)
            if close == -1:
                tokens.append("`" * length)
                i = end
            else:
                code = text[end:close]
                if code.startswith(" ") and code.endswith(" ") and code.strip(" "):
                    code = code[1:-1]
                tokens.append("<code>" + _escape(code) + "</code>")
                i = close + length
        elif c in "*_":
            end = _run_end(text, i)
            tokens.append(_make_delimiter(text, i, end, len(tokens)))
            i = end
        else:
            tokens.append(_escape(c))
            i += 1
    return tokens


def _process_emphasis(stack):
    """Match openers with closers, recording tags on the delimiters."""
    openers_bottom = {}
    i = 0
    while i < len(stack):
        closer = stack[i]
        if not closer.can_close:
            i += 1
            continue

        key = (closer.char, closer.can_open, closer.original % 3)
        bottom = openers_bottom.get(key, -1)
        j = i - 1
        found = False
        while j >= 0 and stack[j].ident > bottom:
            opener = stack[j]
            if opener.char == closer.char and opener.can_open:
                blocked_by_three = (
                    (closer.can_open or opener.can_close)
                    and closer.original % 3 != 0
                    and (opener.original + closer.original) % 3 == 0
                )
                if not blocked_by_three:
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
        # Later matches are further out.
        opener.opening = f"<{tag}>" + opener.opening
        closer.closing += f"</{tag}>"

        # Delimiters between the pair can no longer match.
        del stack[j + 1:i]
        i = j + 1
        if opener.count == 0:
            del stack[j]
            i -= 1
        if closer.count == 0:
            del stack[i]


def render(text: str) -> str:
    """Render one line of Markdown inline content to HTML."""
    tokens = _tokenize(text)
    _process_emphasis([t for t in tokens if isinstance(t, _Delimiter)])
    return "".join(t if isinstance(t, str) else t.html() for t in tokens)
