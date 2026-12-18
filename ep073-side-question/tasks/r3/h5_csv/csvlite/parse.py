"""A small CSV reader/writer (RFC 4180 style), no csv module.

parse(text, delimiter=",") -> list of rows (lists of str):
  * Rows end at \n or \r\n. A final line ending does NOT create an extra empty row; an empty text gives [].
  * A field may be wrapped in double quotes. Inside quotes, the delimiter and line endings are literal,
    and "" stands for one ". A quote in the middle of an unquoted field is literal (ab"c -> ab"c).
  * Empty fields are kept: "a,,b" -> ["a", "", "b"]; a line that is just "" (blank line) -> [""].
  * Unclosed quote at end of text -> ValueError.
write(rows, delimiter=",") -> text: quote a field only if it contains the delimiter, a quote, \r or \n
  (doubling inner quotes); rows joined with \r\n and a final \r\n. parse(write(rows)) == rows."""


def parse(text, delimiter=","):
    rows, row, field = [], [], ""
    i, inq = 0, False
    while i < len(text):
        ch = text[i]
        if inq:
            if ch == '"':
                inq = False
            else:
                field += ch
        else:
            if ch == '"':
                inq = True
            elif ch == delimiter:
                row.append(field); field = ""
            elif ch == "\n":
                row.append(field); rows.append(row); row, field = [], ""
            else:
                field += ch
        i += 1
    row.append(field); rows.append(row)
    return rows


def write(rows, delimiter=","):
    out = []
    for row in rows:
        cells = []
        for f in row:
            if delimiter in f or '"' in f:
                f = '"' + f + '"'
            cells.append(f)
        out.append(delimiter.join(cells))
    return "\n".join(out)
