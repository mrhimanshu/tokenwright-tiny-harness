def render(text: str) -> str:
    s = text
    n = len(s)
    PUNCT = set("*_`\\.,()!?'\"-;:")

    def esc(t):
        return t.replace('"', '&quot;')

    items = []   # ('text', str) or delimiter dict
    buf = []

    def flush():
        if buf:
            items.append({'t': 'text', 's': ''.join(buf)})
            buf.clear()

    i = 0
    while i < n:
        c = s[i]
        if c == '\\':
            if i + 1 < n and s[i + 1] in PUNCT:
                buf.append(esc(s[i + 1]))
                i += 2
            else:
                buf.append('\\')
                i += 1
        elif c == '`':
            j = i
            while j < n and s[j] == '`':
                j += 1
            ln = j - i
            # search for closing run
            k = j
            found = -1
            while k < n:
                if s[k] == '`':
                    m = k
                    while m < n and s[m] == '`':
                        m += 1
                    if m - k == ln:
                        found = k
                        break
                    k = m
                else:
                    k += 1
            if found < 0:
                buf.append('`' * ln)
                i = j
            else:
                content = s[j:found]
                if (len(content) >= 2 and content[0] == ' ' and content[-1] == ' '
                        and content.strip(' ') != ''):
                    content = content[1:-1]
                flush()
                items.append({'t': 'text', 's': '<code>' + esc(content) + '</code>'})
                i = found + ln
        elif c == '*' or c == '_':
            j = i
            while j < n and s[j] == c:
                j += 1
            before = s[i - 1] if i > 0 else ' '
            after = s[j] if j < n else ' '
            bw = before == ' '
            aw = after == ' '
            bp = before in PUNCT
            ap = after in PUNCT
            left = (not aw) and ((not ap) or bw or bp)
            right = (not bw) and ((not bp) or aw or ap)
            if c == '*':
                can_open, can_close = left, right
            else:
                can_open = left and ((not right) or bp)
                can_close = right and ((not left) or ap)
            flush()
            items.append({'t': 'delim', 'ch': c, 'count': j - i, 'orig': j - i,
                          'open': can_open, 'close': can_close})
            i = j
        else:
            buf.append(esc(c))
            i += 1
    flush()

    def render_items(lst):
        out = []
        for it in lst:
            if it['t'] == 'text':
                out.append(it['s'])
            else:
                out.append(it['ch'] * it['count'])
        return ''.join(out)

    bottoms = {}
    ci = 0
    while ci < len(items):
        c = items[ci]
        if c['t'] != 'delim' or not c['close'] or c['count'] <= 0:
            ci += 1
            continue
        key = (c['ch'], c['open'], c['orig'] % 3)
        bottom = bottoms.get(key)
        oi = ci - 1
        found = -1
        while oi >= 0:
            o = items[oi]
            if bottom is not None and o is bottom:
                break
            if o['t'] == 'delim' and o['ch'] == c['ch'] and o['open']:
                odd = ((o['close'] or c['open'])
                       and (o['orig'] + c['orig']) % 3 == 0
                       and not (o['orig'] % 3 == 0 and c['orig'] % 3 == 0))
                if not odd:
                    found = oi
                    break
            oi -= 1
        if found < 0:
            if ci > 0:
                bottoms[key] = items[ci - 1]
            else:
                bottoms[key] = None
            if not c['open']:
                # cannot be used as opener; just leave as literal
                c['close'] = False
            ci += 1
            continue
        o = items[found]
        use = 2 if (o['count'] >= 2 and c['count'] >= 2) else 1
        o['count'] -= use
        c['count'] -= use
        tag = 'strong' if use == 2 else 'em'
        inner = render_items(items[found + 1:ci])
        node = {'t': 'text', 's': '<%s>%s</%s>' % (tag, inner, tag)}
        items[found + 1:ci] = [node]
        ci = found + 2  # closer index
        if o['count'] == 0:
            del items[found]
            ci -= 1
        if c['count'] == 0:
            del items[ci]
        # else: same closer is processed again

    return render_items(items)
