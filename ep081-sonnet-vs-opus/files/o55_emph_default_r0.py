import string

_PUNCT = set(string.punctuation)


class _Node:
    __slots__ = ("kind", "text", "ch", "count", "orig", "can_open",
                 "can_close", "prev", "next", "tag", "children")

    def __init__(self, kind, text=""):
        self.kind = kind
        self.text = text
        self.ch = ""
        self.count = 0
        self.orig = 0
        self.can_open = False
        self.can_close = False
        self.prev = None
        self.next = None
        self.tag = ""
        self.children = None


def _esc(s):
    return s.replace('"', "&quot;")


def render(text: str) -> str:
    nodes = []
    delims = []
    n = len(text)

    def add_text(s):
        if nodes and nodes[-1].kind == "text":
            nodes[-1].text += s
        else:
            nodes.append(_Node("text", s))

    i = 0
    while i < n:
        c = text[i]
        if c == "\\":
            if i + 1 < n and text[i + 1] in _PUNCT:
                add_text(text[i + 1])
                i += 2
            else:
                add_text("\\")
                i += 1
        elif c == "`":
            j = i
            while j < n and text[j] == "`":
                j += 1
            run = j - i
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
                nodes.append(_Node("code", content))
                i = found + run
            else:
                add_text("`" * run)
                i = j
        elif c in "*_":
            j = i
            while j < n and text[j] == c:
                j += 1
            run = j - i
            before = text[i - 1] if i > 0 else " "
            after = text[j] if j < n else " "
            bws = before == " "
            aws = after == " "
            bp = before in _PUNCT
            ap = after in _PUNCT
            left = (not aws) and ((not ap) or bws or bp)
            right = (not bws) and ((not bp) or aws or ap)
            if c == "*":
                co, cc = left, right
            else:
                co = left and ((not right) or bp)
                cc = right and ((not left) or ap)
            d = _Node("delim")
            d.ch = c
            d.count = run
            d.orig = run
            d.can_open = co
            d.can_close = cc
            nodes.append(d)
            delims.append(d)
            i = j
        else:
            add_text(c)
            i += 1

    for a, b in zip(delims, delims[1:]):
        a.next = b
        b.prev = a

    def unlink(d):
        if d.prev is not None:
            d.prev.next = d.next
        if d.next is not None:
            d.next.prev = d.prev
        d.prev = d.next = None

    openers_bottom = {}
    closer = delims[0] if delims else None
    while closer is not None:
        if not closer.can_close:
            closer = closer.next
            continue
        key = (closer.ch, closer.can_open, closer.orig % 3)
        bottom = openers_bottom.get(key)
        opener = closer.prev
        found = None
        while opener is not None and opener is not bottom:
            if opener.ch == closer.ch and opener.can_open:
                if ((opener.can_close or closer.can_open)
                        and (opener.orig + closer.orig) % 3 == 0
                        and not (opener.orig % 3 == 0 and closer.orig % 3 == 0)):
                    pass
                else:
                    found = opener
                    break
            opener = opener.prev
        if found is not None:
            o = found
            use = 2 if (o.count >= 2 and closer.count >= 2) else 1
            o.count -= use
            closer.count -= use
            oi = next(k for k, x in enumerate(nodes) if x is o)
            ci = next(k for k, x in enumerate(nodes) if x is closer)
            elem = _Node("elem")
            elem.tag = "strong" if use == 2 else "em"
            elem.children = nodes[oi + 1:ci]
            nodes[oi + 1:ci] = [elem]
            o.next = closer
            closer.prev = o
            if o.count == 0:
                del nodes[oi]
                unlink(o)
            if closer.count == 0:
                ci = next(k for k, x in enumerate(nodes) if x is closer)
                del nodes[ci]
                nxt = closer.next
                unlink(closer)
                closer = nxt
        else:
            openers_bottom[key] = closer.prev
            nxt = closer.next
            if not closer.can_open:
                unlink(closer)
            closer = nxt

    def r(lst):
        out = []
        for nd in lst:
            if nd.kind == "text":
                out.append(_esc(nd.text))
            elif nd.kind == "code":
                out.append("<code>" + _esc(nd.text) + "</code>")
            elif nd.kind == "delim":
                out.append(nd.ch * nd.count)
            else:
                out.append("<%s>%s</%s>" % (nd.tag, r(nd.children), nd.tag))
        return "".join(out)

    return r(nodes)
