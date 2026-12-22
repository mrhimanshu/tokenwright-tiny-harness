import string

_PUNCT = set(string.punctuation)


def _esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


class _Delim:
    __slots__ = ("ch", "node", "count", "orig", "can_open", "can_close")

    def __init__(self, ch, node, count, can_open, can_close):
        self.ch = ch
        self.node = node
        self.count = count
        self.orig = count
        self.can_open = can_open
        self.can_close = can_close


def _index(lst, item):
    for k, x in enumerate(lst):
        if x is item:
            return k
    raise ValueError


def _render_nodes(nodes):
    out = []
    for n in nodes:
        t = n[0]
        if t == "text":
            out.append(_esc(n[1]))
        elif t == "code":
            out.append("<code>" + _esc(n[1]) + "</code>")
        elif t == "em":
            out.append("<em>" + _render_nodes(n[1]) + "</em>")
        elif t == "strong":
            out.append("<strong>" + _render_nodes(n[1]) + "</strong>")
    return "".join(out)


def _process_emphasis(nodes, stack):
    bottoms = {}
    ci = 0
    while ci < len(stack):
        closer = stack[ci]
        if not closer.can_close:
            ci += 1
            continue
        key = (closer.ch, closer.can_open, closer.orig % 3)
        bottom = bottoms.get(key)
        found = None
        oi = ci - 1
        while oi >= 0:
            o = stack[oi]
            if o is bottom:
                break
            if o.ch == closer.ch and o.can_open:
                odd = ((closer.can_open or o.can_close)
                       and closer.orig % 3 != 0
                       and (o.orig + closer.orig) % 3 == 0)
                if not odd:
                    found = oi
                    break
            oi -= 1
        if found is None:
            bottoms[key] = stack[ci - 1] if ci > 0 else None
            ci += 1
            continue
        opener = stack[found]
        use = 2 if (closer.count >= 2 and opener.count >= 2) else 1
        opener.count -= use
        closer.count -= use
        opener.node[1] = opener.ch * opener.count
        closer.node[1] = closer.ch * closer.count
        a = _index(nodes, opener.node)
        b = _index(nodes, closer.node)
        container = ["em" if use == 1 else "strong", nodes[a + 1:b]]
        nodes[a + 1:b] = [container]
        # remove delimiters between opener and closer
        del stack[found + 1:ci]
        ci = found + 1
        if opener.count == 0:
            nodes.pop(_index(nodes, opener.node))
            stack.pop(found)
            ci -= 1
        if closer.count == 0:
            nodes.pop(_index(nodes, closer.node))
            stack.pop(ci)
        # else: same closer is retried at index ci


def render(text: str) -> str:
    n = len(text)
    nodes = []
    stack = []
    i = 0
    buf = []

    def flush():
        if buf:
            nodes.append(["text", "".join(buf)])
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
            j = i
            while j < n and text[j] == "`":
                j += 1
            L = j - i
            k = j
            close = -1
            while k < n:
                if text[k] == "`":
                    m = k
                    while m < n and text[m] == "`":
                        m += 1
                    if m - k == L:
                        close = k
                        break
                    k = m
                else:
                    k += 1
            if close < 0:
                buf.append(text[i:j])
                i = j
            else:
                content = text[j:close].replace("\n", " ")
                if (len(content) >= 2 and content[0] == " "
                        and content[-1] == " " and content.strip(" ") != ""):
                    content = content[1:-1]
                flush()
                nodes.append(["code", content])
                i = close + L
        elif c == "*" or c == "_":
            j = i
            while j < n and text[j] == c:
                j += 1
            prev = text[i - 1] if i > 0 else " "
            nxt = text[j] if j < n else " "
            prev_ws = prev.isspace()
            next_ws = nxt.isspace()
            prev_p = prev in _PUNCT
            next_p = nxt in _PUNCT
            left = (not next_ws) and (not next_p or prev_ws or prev_p)
            right = (not prev_ws) and (not prev_p or next_ws or next_p)
            if c == "*":
                can_open, can_close = left, right
            else:
                can_open = left and (not right or prev_p)
                can_close = right and (not left or next_p)
            flush()
            node = ["text", text[i:j]]
            nodes.append(node)
            stack.append(_Delim(c, node, j - i, can_open, can_close))
            i = j
        else:
            j = i
            while j < n and text[j] not in "\\`*_":
                j += 1
            buf.append(text[i:j])
            i = j
    flush()
    _process_emphasis(nodes, stack)
    return _render_nodes(nodes)
