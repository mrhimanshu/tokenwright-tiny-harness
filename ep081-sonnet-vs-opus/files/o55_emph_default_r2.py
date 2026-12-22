import string

_PUNCT = set(string.punctuation)


def _esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


class _Delim:
    __slots__ = ("ch", "count", "orig", "can_open", "can_close", "pos")

    def __init__(self, ch, count, can_open, can_close, pos):
        self.ch = ch
        self.count = count
        self.orig = count
        self.can_open = can_open
        self.can_close = can_close
        self.pos = pos


class _Elem:
    __slots__ = ("tag", "children")

    def __init__(self, tag, children):
        self.tag = tag
        self.children = children


def _tokenize(text):
    nodes = []
    delims = []
    buf = []
    n = len(text)
    i = 0
    pos = 0

    def flush():
        if buf:
            nodes.append(("text", "".join(buf)))
            buf.clear()

    while i < n:
        c = text[i]
        if c == "\\":
            if i + 1 < n and text[i + 1] in _PUNCT:
                buf.append(text[i + 1])
                i += 2
            else:
                buf.append("\\")
                i += 1
        elif c == "`":
            m = i
            while m < n and text[m] == "`":
                m += 1
            length = m - i
            k = m
            found = -1
            while k < n:
                if text[k] == "`":
                    r = k
                    while r < n and text[r] == "`":
                        r += 1
                    if r - k == length:
                        found = k
                        break
                    k = r
                else:
                    k += 1
            if found >= 0:
                content = text[m:found]
                if (len(content) >= 2 and content[0] == " " and content[-1] == " "
                        and content.strip(" ") != ""):
                    content = content[1:-1]
                flush()
                nodes.append(("code", content))
                i = found + length
            else:
                buf.append("`" * length)
                i = m
        elif c in "*_":
            m = i
            while m < n and text[m] == c:
                m += 1
            length = m - i
            prev = text[i - 1] if i > 0 else " "
            nxt = text[m] if m < n else " "
            prev_ws = prev.isspace()
            next_ws = nxt.isspace()
            prev_p = prev in _PUNCT
            next_p = nxt in _PUNCT
            left = (not next_ws) and ((not next_p) or prev_ws or prev_p)
            right = (not prev_ws) and ((not prev_p) or next_ws or next_p)
            if c == "*":
                co, cc = left, right
            else:
                co = left and ((not right) or prev_p)
                cc = right and ((not left) or next_p)
            flush()
            d = _Delim(c, length, co, cc, pos)
            pos += 1
            nodes.append(d)
            delims.append(d)
            i = m
        else:
            buf.append(c)
            i += 1
    flush()
    return nodes, delims


def _process(nodes, delims):
    openers_bottom = {}
    ci = 0
    while ci < len(delims):
        closer = delims[ci]
        if not closer.can_close:
            ci += 1
            continue
        key = (closer.ch, closer.can_open, closer.orig % 3)
        bottom = openers_bottom.get(key, -1)
        oi = ci - 1
        found = -1
        while oi >= 0 and delims[oi].pos > bottom:
            op = delims[oi]
            if op.ch == closer.ch and op.can_open:
                if ((op.can_close or closer.can_open)
                        and (op.orig + closer.orig) % 3 == 0
                        and not (op.orig % 3 == 0 and closer.orig % 3 == 0)):
                    pass
                else:
                    found = oi
                    break
            oi -= 1
        if found >= 0:
            opener = delims[found]
            use = 2 if (opener.count >= 2 and closer.count >= 2) else 1
            opener.count -= use
            closer.count -= use
            a = next(k for k, x in enumerate(nodes) if x is opener)
            b = next(k for k, x in enumerate(nodes) if x is closer)
            elem = _Elem("strong" if use == 2 else "em", nodes[a + 1:b])
            nodes[a + 1:b] = [elem]
            del delims[found + 1:ci]
            ci = found + 1
            if opener.count == 0:
                nodes.remove_obj = None
                idx = next(k for k, x in enumerate(nodes) if x is opener)
                del nodes[idx]
                del delims[found]
                ci -= 1
            if closer.count == 0:
                idx = next(k for k, x in enumerate(nodes) if x is closer)
                del nodes[idx]
                del delims[ci]
        else:
            openers_bottom[key] = delims[ci - 1].pos if ci > 0 else -1
            if not closer.can_open:
                del delims[ci]
            else:
                ci += 1


class _NodeList(list):
    pass


def _render_nodes(nodes):
    out = []
    for x in nodes:
        if isinstance(x, _Delim):
            out.append(x.ch * x.count)
        elif isinstance(x, _Elem):
            out.append("<%s>%s</%s>" % (x.tag, _render_nodes(x.children), x.tag))
        else:
            kind, s = x
            if kind == "text":
                out.append(_esc(s))
            else:
                out.append("<code>" + _esc(s) + "</code>")
    return "".join(out)


def render(text: str) -> str:
    nodes, delims = _tokenize(text)
    nodes = _NodeList(nodes)
    _process(nodes, delims)
    return _render_nodes(nodes)
