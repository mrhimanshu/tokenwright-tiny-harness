import string

_PUNCT = set(string.punctuation)


class _Node:
    __slots__ = ("type", "text", "prev", "next", "children", "char", "count",
                 "orig", "can_open", "can_close", "id")

    def __init__(self, type_, text="", **kw):
        self.type = type_
        self.text = text
        self.prev = None
        self.next = None
        self.children = None
        self.char = ""
        self.count = 0
        self.orig = 0
        self.can_open = False
        self.can_close = False
        self.id = 0
        for k, v in kw.items():
            setattr(self, k, v)


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _parse_inlines(text):
    nodes = []
    buf = []
    n = len(text)
    i = 0
    counter = 0

    def flush():
        if buf:
            nodes.append(_Node("text", "".join(buf)))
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
            run = j - i
            # search for closing run of equal length
            k = j
            found = -1
            while k < n:
                if text[k] == "`":
                    m = k
                    while m < n and text[m] == "`":
                        m += 1
                    if m - k == run:
                        found = k
                        break
                    k = m
                else:
                    k += 1
            if found >= 0:
                content = text[j:found]
                if (len(content) >= 2 and content[0] == " " and content[-1] == " "
                        and content.strip(" ") != ""):
                    content = content[1:-1]
                flush()
                nodes.append(_Node("code", content))
                i = found + run
            else:
                buf.append("`" * run)
                i = j
        elif c == "*" or c == "_":
            j = i
            while j < n and text[j] == c:
                j += 1
            run = j - i
            before = text[i - 1] if i > 0 else " "
            after = text[j] if j < n else " "
            ws_b = before == " "
            ws_a = after == " "
            p_b = before in _PUNCT
            p_a = after in _PUNCT
            left = (not ws_a) and ((not p_a) or ws_b or p_b)
            right = (not ws_b) and ((not p_b) or ws_a or p_a)
            if c == "*":
                co, cc = left, right
            else:
                co = left and ((not right) or p_b)
                cc = right and ((not left) or p_a)
            flush()
            counter += 1
            nodes.append(_Node("delim", char=c, count=run, orig=run,
                               can_open=co, can_close=cc, id=counter))
            i = j
        else:
            buf.append(c)
            i += 1
    flush()
    return nodes


def _process_emphasis(head):
    bottoms = {}
    current = head.next
    while current is not None:
        if current.type == "delim" and current.can_close and current.count > 0:
            key = (current.char, current.can_open, current.orig % 3)
            bottom_id = bottoms.get(key, -1)
            o = current.prev
            found = None
            while o is not None and o is not head:
                if o.type == "delim":
                    if o.id < bottom_id:
                        break
                    if o.can_open and o.char == current.char and o.count > 0:
                        if ((o.can_close or current.can_open)
                                and (o.orig + current.orig) % 3 == 0
                                and not (o.orig % 3 == 0 and current.orig % 3 == 0)):
                            pass
                        else:
                            found = o
                            break
                o = o.prev
            if found is not None:
                o = found
                use = 2 if (o.count >= 2 and current.count >= 2) else 1
                new = _Node("strong" if use == 2 else "em")
                children = []
                x = o.next
                while x is not current:
                    children.append(x)
                    x = x.next
                new.children = children
                o.next = new
                new.prev = o
                new.next = current
                current.prev = new
                o.count -= use
                current.count -= use
                if o.count == 0:
                    o.prev.next = o.next
                    o.next.prev = o.prev
                    o.type = "removed"
                if current.count == 0:
                    current.prev.next = current.next
                    if current.next is not None:
                        current.next.prev = current.prev
                    current.type = "removed"
                    current = current.next
                # else: stay on current
            else:
                bottoms[key] = current.id
                if not current.can_open:
                    current.type = "text"
                    current.text = current.char * current.count
                current = current.next
        else:
            current = current.next


def _render_nodes(nodes):
    out = []
    for nd in nodes:
        t = nd.type
        if t == "text":
            out.append(_esc(nd.text))
        elif t == "delim":
            out.append(nd.char * nd.count)
        elif t == "code":
            out.append("<code>" + _esc(nd.text) + "</code>")
        elif t == "em":
            out.append("<em>" + _render_nodes(nd.children) + "</em>")
        elif t == "strong":
            out.append("<strong>" + _render_nodes(nd.children) + "</strong>")
    return "".join(out)


def render(text: str) -> str:
    nodes = _parse_inlines(text)
    head = _Node("head")
    prev = head
    for nd in nodes:
        prev.next = nd
        nd.prev = prev
        prev = nd
    _process_emphasis(head)
    result = []
    x = head.next
    while x is not None:
        result.append(x)
        x = x.next
    return _render_nodes(result)
