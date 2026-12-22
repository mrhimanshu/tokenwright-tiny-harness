import string

_PUNCT = set(string.punctuation)


class _Node:
    __slots__ = ("type", "text", "children")

    def __init__(self, type_, text="", children=None):
        self.type = type_
        self.text = text
        self.children = children if children is not None else []


class _Delim:
    __slots__ = ("node", "char", "count", "orig", "can_open", "can_close", "pos")

    def __init__(self, node, char, count, can_open, can_close, pos):
        self.node = node
        self.char = char
        self.count = count
        self.orig = count
        self.can_open = can_open
        self.can_close = can_close
        self.pos = pos


def _esc(s):
    return s.replace('"', "&quot;")


def _is_ws(c):
    return c.isspace()


def _parse(text):
    n = len(text)
    nodes = []
    delims = []
    buf = []

    def flush():
        if buf:
            nodes.append(_Node("text", "".join(buf)))
            buf.clear()

    i = 0
    while i < n:
        ch = text[i]
        if ch == "\\":
            if i + 1 < n and text[i + 1] in _PUNCT:
                buf.append(text[i + 1])
                i += 2
            else:
                buf.append("\\")
                i += 1
        elif ch == "`":
            k = i
            while k < n and text[k] == "`":
                k += 1
            runlen = k - i
            j = k
            match = -1
            while j < n:
                if text[j] == "`":
                    m = j
                    while m < n and text[m] == "`":
                        m += 1
                    if m - j == runlen:
                        match = j
                        break
                    j = m
                else:
                    j += 1
            if match < 0:
                buf.append("`" * runlen)
                i = k
            else:
                content = text[k:match]
                if (len(content) >= 2 and content[0] == " " and content[-1] == " "
                        and content.strip(" ") != ""):
                    content = content[1:-1]
                flush()
                nodes.append(_Node("code", content))
                i = match + runlen
        elif ch == "*" or ch == "_":
            k = i
            while k < n and text[k] == ch:
                k += 1
            count = k - i
            prev = text[i - 1] if i > 0 else " "
            nxt = text[k] if k < n else " "
            prev_ws = _is_ws(prev)
            next_ws = _is_ws(nxt)
            prev_p = prev in _PUNCT
            next_p = nxt in _PUNCT
            left = (not next_ws) and ((not next_p) or prev_ws or prev_p)
            right = (not prev_ws) and ((not prev_p) or next_ws or next_p)
            if ch == "*":
                can_open = left
                can_close = right
            else:
                can_open = left and ((not right) or prev_p)
                can_close = right and ((not left) or next_p)
            flush()
            node = _Node("text", ch * count)
            nodes.append(node)
            delims.append(_Delim(node, ch, count, can_open, can_close, i))
            i = k
        else:
            buf.append(ch)
            i += 1
    flush()
    return nodes, delims


def _index_of(nodes, node):
    for idx, x in enumerate(nodes):
        if x is node:
            return idx
    return -1


def _process(nodes, stack):
    ob = {}
    ci = 0
    while ci < len(stack):
        c = stack[ci]
        if not c.can_close:
            ci += 1
            continue
        key = (c.char, c.can_open, c.orig % 3)
        bottom = ob.get(key, -1)
        oi = ci - 1
        found = None
        while oi >= 0 and stack[oi].pos > bottom:
            o = stack[oi]
            if o.char == c.char and o.can_open:
                odd = ((o.can_close or c.can_open)
                       and (o.orig + c.orig) % 3 == 0
                       and not (o.orig % 3 == 0 and c.orig % 3 == 0))
                if not odd:
                    found = oi
                    break
            oi -= 1
        if found is None:
            ob[key] = stack[ci - 1].pos if ci > 0 else -1
            if not c.can_open:
                del stack[ci]
            else:
                ci += 1
            continue
        o = stack[found]
        use = 2 if (o.count >= 2 and c.count >= 2) else 1
        o.count -= use
        c.count -= use
        o.node.text = o.node.text[:-use]
        c.node.text = c.node.text[:-use]
        a = _index_of(nodes, o.node)
        b = _index_of(nodes, c.node)
        children = nodes[a + 1:b]
        new = _Node("strong" if use == 2 else "em", children=children)
        nodes[a + 1:b] = [new]
        del stack[found + 1:ci]
        ci = found + 1
        if o.count == 0:
            idx = _index_of(nodes, o.node)
            del nodes[idx]
            del stack[found]
            ci -= 1
        if c.count == 0:
            idx = _index_of(nodes, c.node)
            del nodes[idx]
            del stack[ci]


def _render_nodes(nodes):
    out = []
    for nd in nodes:
        if nd.type == "text":
            out.append(_esc(nd.text))
        elif nd.type == "code":
            out.append("<code>" + _esc(nd.text) + "</code>")
        elif nd.type == "em":
            out.append("<em>" + _render_nodes(nd.children) + "</em>")
        elif nd.type == "strong":
            out.append("<strong>" + _render_nodes(nd.children) + "</strong>")
    return "".join(out)


def render(text: str) -> str:
    nodes, delims = _parse(text)
    _process(nodes, delims)
    return _render_nodes(nodes)
