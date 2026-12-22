import string

_PUNCT = set(string.punctuation)
_WS = set(" \t\n\r\f\v")


class _Delim:
    __slots__ = ("ch", "n", "orig", "can_open", "can_close")

    def __init__(self, ch, n, can_open, can_close):
        self.ch = ch
        self.n = n
        self.orig = n
        self.can_open = can_open
        self.can_close = can_close


class _Code:
    __slots__ = ("content",)

    def __init__(self, content):
        self.content = content


class _Emph:
    __slots__ = ("tag", "children")

    def __init__(self, tag, children):
        self.tag = tag
        self.children = children


def _is_ws(c):
    return c is None or c in _WS


def _is_punct(c):
    return c is not None and c in _PUNCT


def _tokenize(s):
    nodes = []
    text = []

    def flush():
        if text:
            nodes.append("".join(text))
            text.clear()

    n = len(s)
    i = 0
    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n and s[i + 1] in _PUNCT:
            text.append(s[i + 1])
            i += 2
        elif c == "`":
            m = 0
            while i + m < n and s[i + m] == "`":
                m += 1
            # search for a closing backtick run of exactly length m
            k = i + m
            match = None
            while True:
                idx = s.find("`", k)
                if idx == -1:
                    break
                r = 0
                while idx + r < n and s[idx + r] == "`":
                    r += 1
                if r == m:
                    match = idx
                    break
                k = idx + r
            if match is not None:
                content = s[i + m:match]
                if (len(content) >= 2 and content[0] == " " and content[-1] == " "
                        and content.strip(" ") != ""):
                    content = content[1:-1]
                flush()
                nodes.append(_Code(content))
                i = match + m
            else:
                text.append("`" * m)
                i += m
        elif c in "*_":
            j = i
            while j < n and s[j] == c:
                j += 1
            prev = s[i - 1] if i > 0 else None
            nxt = s[j] if j < n else None
            left = (not _is_ws(nxt)) and (
                not _is_punct(nxt) or _is_ws(prev) or _is_punct(prev))
            right = (not _is_ws(prev)) and (
                not _is_punct(prev) or _is_ws(nxt) or _is_punct(nxt))
            if c == "*":
                co, cc = left, right
            else:
                co = left and (not right or _is_punct(prev))
                cc = right and (not left or _is_punct(nxt))
            flush()
            nodes.append(_Delim(c, j - i, co, cc))
            i = j
        else:
            text.append(c)
            i += 1
    flush()
    return nodes


_START = object()


def _process_emphasis(nodes):
    bottoms = {}
    ci = 0
    while ci < len(nodes):
        cl = nodes[ci]
        if not (isinstance(cl, _Delim) and cl.can_close and cl.n > 0):
            ci += 1
            continue
        key = (cl.ch, cl.can_open, cl.orig % 3)
        bottom = bottoms.get(key, _START)
        found = None
        j = ci - 1
        while j >= 0 and nodes[j] is not bottom:
            op = nodes[j]
            if isinstance(op, _Delim) and op.ch == cl.ch and op.can_open and op.n > 0:
                ok = True
                if cl.can_open or op.can_close:
                    if ((op.orig + cl.orig) % 3 == 0
                            and not (op.orig % 3 == 0 and cl.orig % 3 == 0)):
                        ok = False
                if ok:
                    found = j
                    break
            j -= 1
        if found is not None:
            oi = found
            op = nodes[oi]
            use = 2 if (op.n >= 2 and cl.n >= 2) else 1
            op.n -= use
            cl.n -= use
            children = nodes[oi + 1:ci]
            emph = _Emph("strong" if use == 2 else "em", children)
            nodes[oi + 1:ci] = [emph]
            ci = oi + 2
            if op.n == 0:
                del nodes[oi]
                ci -= 1
            if cl.n == 0:
                del nodes[ci]
            # otherwise keep the same closer and try again
        else:
            bottoms[key] = nodes[ci - 1] if ci > 0 else _START
            if not cl.can_open:
                nodes[ci] = cl.ch * cl.n
            ci += 1
    return nodes


def _esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _to_html(x):
    if isinstance(x, str):
        return _esc(x)
    if isinstance(x, _Delim):
        return _esc(x.ch * x.n)
    if isinstance(x, _Code):
        return "<code>" + _esc(x.content) + "</code>"
    if isinstance(x, _Emph):
        inner = "".join(_to_html(c) for c in x.children)
        return "<%s>%s</%s>" % (x.tag, inner, x.tag)
    return ""


def render(text: str) -> str:
    nodes = _tokenize(text)
    nodes = _process_emphasis(nodes)
    return "".join(_to_html(x) for x in nodes)
