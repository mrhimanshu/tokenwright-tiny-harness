"""
Inline Markdown renderer following CommonMark 0.31.2 inline rules
(emphasis, strong emphasis, code spans, backslash escapes), without <p>.
Standard library only.
"""

_ASCII_PUNCT = set('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~')
_WS = set(' \t\n\r\f\v')


class _Text:
    __slots__ = ("content",)

    def __init__(self, content):
        self.content = content


class _Code:
    __slots__ = ("content",)

    def __init__(self, content):
        self.content = content


class _Delim:
    __slots__ = ("ch", "count", "orig", "can_open", "can_close")

    def __init__(self, ch, count, can_open, can_close):
        self.ch = ch
        self.count = count
        self.orig = count
        self.can_open = can_open
        self.can_close = can_close


class _Emph:
    __slots__ = ("tag", "children")

    def __init__(self, tag, children):
        self.tag = tag
        self.children = children


def _is_ws(c):
    return c == "" or c in _WS


def _is_punct(c):
    return c != "" and c in _ASCII_PUNCT


def _find_closing_run(raw, start, n):
    """Return index of a backtick run of exactly n backticks at or after start, or -1."""
    k = start
    length = len(raw)
    while k < length:
        if raw[k] == "`":
            r = k
            while r < length and raw[r] == "`":
                r += 1
            if r - k == n:
                return k
            k = r
        else:
            k += 1
    return -1


def _normalize_code(content):
    # Line endings are absent in this input domain, so only the space-stripping rule applies.
    if len(content) >= 2 and content[0] == " " and content[-1] == " " and content.strip(" ") != "":
        return content[1:-1]
    return content


def _tokenize(raw):
    nodes = []
    buf = []

    def flush():
        if buf:
            nodes.append(_Text("".join(buf)))
            buf.clear()

    n = len(raw)
    i = 0
    while i < n:
        ch = raw[i]
        if ch == "\\" and i + 1 < n and raw[i + 1] in _ASCII_PUNCT:
            buf.append(raw[i + 1])
            i += 2
        elif ch == "`":
            r = i
            while r < n and raw[r] == "`":
                r += 1
            run = r - i
            close = _find_closing_run(raw, r, run)
            if close < 0:
                buf.append("`" * run)
                i = r
            else:
                flush()
                nodes.append(_Code(_normalize_code(raw[r:close])))
                i = close + run
        elif ch in ("*", "_"):
            r = i
            while r < n and raw[r] == ch:
                r += 1
            run = r - i
            before = raw[i - 1] if i > 0 else ""
            after = raw[r] if r < n else ""
            left_flanking = (not _is_ws(after)) and (
                not _is_punct(after) or _is_ws(before) or _is_punct(before))
            right_flanking = (not _is_ws(before)) and (
                not _is_punct(before) or _is_ws(after) or _is_punct(after))
            if ch == "*":
                can_open = left_flanking
                can_close = right_flanking
            else:
                can_open = left_flanking and (not right_flanking or _is_punct(before))
                can_close = right_flanking and (not left_flanking or _is_punct(after))
            flush()
            nodes.append(_Delim(ch, run, can_open, can_close))
            i = r
        else:
            buf.append(ch)
            i += 1
    flush()
    return nodes


def _process_emphasis(nodes):
    """CommonMark 'process emphasis' algorithm over a flat node list."""
    bottom = {}  # key -> node object at which the opener search stops (exclusive)
    i = 0
    while i < len(nodes):
        c = nodes[i]
        if not (isinstance(c, _Delim) and c.can_close and c.count > 0):
            i += 1
            continue
        key = (c.ch, c.can_open, c.orig % 3)
        lower = bottom.get(key)
        opener = -1
        j = i - 1
        while j >= 0 and nodes[j] is not lower:
            o = nodes[j]
            if isinstance(o, _Delim) and o.ch == c.ch and o.can_open and o.count > 0:
                odd = ((o.can_close or c.can_open)
                       and (o.orig + c.orig) % 3 == 0
                       and not (o.orig % 3 == 0 and c.orig % 3 == 0))
                if not odd:
                    opener = j
                    break
            j -= 1
        if opener < 0:
            bottom[key] = nodes[i - 1] if i > 0 else None
            i += 1
            continue

        o = nodes[opener]
        use = 2 if (o.count >= 2 and c.count >= 2) else 1
        o.count -= use
        c.count -= use
        tag = "strong" if use == 2 else "em"
        emph = _Emph(tag, nodes[opener + 1:i])

        left = nodes[:opener]
        if o.count > 0:
            left.append(o)
        left.append(emph)
        right = nodes[i:]  # right[0] is the closer c
        if c.count == 0:
            right = right[1:]
        nodes = left + right
        i = len(left)  # closer (if still present) or the following node
    return nodes


def _escape_html(s):
    return (s.replace("&", "&amp;")
             .replace("<", "&lt;")
             .replace(">", "&gt;")
             .replace('"', "&quot;"))


def _render_nodes(nodes):
    out = []
    for node in nodes:
        if isinstance(node, _Text):
            out.append(_escape_html(node.content))
        elif isinstance(node, _Code):
            out.append("<code>" + _escape_html(node.content) + "</code>")
        elif isinstance(node, _Delim):
            out.append(_escape_html(node.ch * node.count))
        elif isinstance(node, _Emph):
            out.append("<%s>%s</%s>" % (node.tag, _render_nodes(node.children), node.tag))
    return "".join(out)


def render(text: str) -> str:
    tokens = _tokenize(text)
    tokens = _process_emphasis(tokens)
    return _render_nodes(tokens)
