"""Render one line of CommonMark inline content (without the <p> wrapper).

Supports emphasis/strong emphasis (* and _), code spans, and backslash
escapes of ASCII punctuation. Output escapes the double quote as &quot;.
"""

import string

_PUNCT = frozenset(string.punctuation)  # ASCII punctuation set from the spec
_WS = frozenset(' \t\n\r\f\v')


def _is_ws(ch: str) -> bool:
    return ch in _WS


def _is_punct(ch: str) -> bool:
    return ch in _PUNCT


class _Delim:
    """A delimiter run of '*' or '_' that is still (or was) in the source."""
    __slots__ = ('ch', 'count', 'orig', 'co', 'cc', 'seq')

    def __init__(self, ch, count, co, cc, seq):
        self.ch = ch
        self.count = count
        self.orig = count
        self.co = co      # can open
        self.cc = cc      # can close
        self.seq = seq    # position in the delimiter stack order


class _Code:
    __slots__ = ('content',)

    def __init__(self, content):
        self.content = content


class _Emph:
    __slots__ = ('kind', 'children')

    def __init__(self, kind, children):
        self.kind = kind          # 1 = em, 2 = strong
        self.children = children


def _escape(s: str) -> str:
    return (s.replace('&', '&amp;')
             .replace('<', '&lt;')
             .replace('>', '&gt;')
             .replace('"', '&quot;'))


def _index_of(nodes, obj) -> int:
    for k, n in enumerate(nodes):
        if n is obj:
            return k
    raise ValueError("node not found")


def _process_emphasis(nodes, stack):
    """Process emphasis per the CommonMark 'process emphasis' algorithm."""
    pos = 0
    openers_bottom = {}  # key -> seq threshold; openers must have seq > threshold
    while pos < len(stack):
        closer = stack[pos]
        if not closer.cc or closer.count == 0:
            pos += 1
            continue

        key = (closer.ch, closer.co, closer.orig % 3)
        threshold = openers_bottom.get(key, -1)

        oi = -1
        j = pos - 1
        while j >= 0:
            o = stack[j]
            if o.seq <= threshold:
                break
            if o.ch == closer.ch and o.co and o.count > 0:
                # rule of 3
                if ((o.cc or closer.co)
                        and (o.orig + closer.orig) % 3 == 0
                        and not (o.orig % 3 == 0 and closer.orig % 3 == 0)):
                    pass
                else:
                    oi = j
                    break
            j -= 1

        if oi < 0:
            openers_bottom[key] = stack[pos - 1].seq if pos > 0 else -1
            if not closer.co:
                del stack[pos]          # pos now points at the next delimiter
            else:
                pos += 1
            continue

        opener = stack[oi]
        use = 2 if (opener.count >= 2 and closer.count >= 2) else 1
        opener.count -= use
        closer.count -= use

        ni = _index_of(nodes, opener)
        nj = _index_of(nodes, closer)
        inner = nodes[ni + 1:nj]
        nodes[ni + 1:nj] = [_Emph(use, inner)]

        # delimiters strictly between opener and closer leave the stack
        del stack[oi + 1:pos]
        pos = oi + 1                    # closer is now at oi + 1
        if opener.count == 0:
            del stack[oi]
            pos = oi                    # closer shifted down to oi
        if closer.count == 0:
            del stack[pos]              # pos now points at the next delimiter


def _render_nodes(items) -> str:
    out = []
    for it in items:
        if isinstance(it, str):
            out.append(_escape(it))
        elif isinstance(it, _Code):
            out.append('<code>' + _escape(it.content) + '</code>')
        elif isinstance(it, _Emph):
            tag = 'strong' if it.kind == 2 else 'em'
            out.append('<' + tag + '>' + _render_nodes(it.children) + '</' + tag + '>')
        elif isinstance(it, _Delim):
            out.append(it.ch * it.count)
    return ''.join(out)


def render(text: str) -> str:
    src = text
    L = len(src)
    nodes = []
    buf = []
    stack = []
    seq = 0

    def flush():
        if buf:
            nodes.append(''.join(buf))
            buf.clear()

    i = 0
    while i < L:
        c = src[i]
        if c == '\\':
            if i + 1 < L and _is_punct(src[i + 1]):
                buf.append(src[i + 1])
                i += 2
            else:
                buf.append('\\')
                i += 1
        elif c == '`':
            j = i
            while j < L and src[j] == '`':
                j += 1
            n = j - i
            # search for a closing backtick string of exactly length n
            k = j
            close = -1
            while k < L:
                if src[k] == '`':
                    m = k
                    while m < L and src[m] == '`':
                        m += 1
                    if m - k == n:
                        close = k
                        break
                    k = m
                else:
                    k += 1
            if close >= 0:
                content = src[j:close]
                if (len(content) >= 2 and content[0] == ' ' and content[-1] == ' '
                        and content.strip(' ')):
                    content = content[1:-1]
                flush()
                nodes.append(_Code(content))
                i = close + n
            else:
                buf.append(src[i:j])
                i = j
        elif c in '*_':
            j = i
            while j < L and src[j] == c:
                j += 1
            before = src[i - 1] if i > 0 else ' '
            after = src[j] if j < L else ' '
            lf = (not _is_ws(after)) and (
                (not _is_punct(after)) or _is_ws(before) or _is_punct(before))
            rf = (not _is_ws(before)) and (
                (not _is_punct(before)) or _is_ws(after) or _is_punct(after))
            if c == '*':
                co, cc = lf, rf
            else:
                co = lf and ((not rf) or _is_punct(before))
                cc = rf and ((not lf) or _is_punct(after))
            d = _Delim(c, j - i, co, cc, seq)
            seq += 1
            flush()
            nodes.append(d)
            stack.append(d)
            i = j
        else:
            buf.append(c)
            i += 1
    flush()

    _process_emphasis(nodes, stack)
    return _render_nodes(nodes)
