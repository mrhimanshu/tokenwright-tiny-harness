def parse(text, delimiter=","):
    rows, row, field = [], [], ""
    i, inq, started = 0, False, False
    n = len(text)
    while i < n:
        ch = text[i]
        if inq:
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':
                    field += '"'; i += 1
                else:
                    inq = False
            else:
                field += ch
        else:
            if ch == '"' and field == "" and not started:
                inq = True; started = True
            elif ch == delimiter:
                row.append(field); field = ""; started = False
            elif ch == "\r" and i + 1 < n and text[i + 1] == "\n":
                pass
            elif ch == "\n":
                row.append(field); rows.append(row); row, field, started = [], "", False
            else:
                field += ch; started = True
        i += 1
    if inq:
        raise ValueError("unclosed quote")
    if field or row or started:
        row.append(field); rows.append(row)
    return rows


def write(rows, delimiter=","):
    out = []
    for row in rows:
        cells = []
        for f in row:
            if any(c in f for c in (delimiter, '"', "\r", "\n")):
                f = '"' + f.replace('"', '""') + '"'
            cells.append(f)
        out.append(delimiter.join(cells) + "\r\n")
    return "".join(out)
