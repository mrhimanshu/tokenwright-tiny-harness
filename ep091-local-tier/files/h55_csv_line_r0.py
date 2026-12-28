def parse_csv_line(line: str) -> list:
    """Parse one CSV line into a list of field strings.

    Rules:
      * Fields are separated by commas.
      * A field starting with a double quote is quoted. It ends at the next
        double quote that is not doubled. Inside it, "" stands for one ",
        and commas are literal.
      * After a quoted field's closing quote, the next character must be a
        comma or the end of the line; otherwise ValueError is raised.
      * An unterminated quoted field raises ValueError.
      * Unquoted fields are taken literally (a quote in the middle of an
        unquoted field is an ordinary character).
      * An empty line yields [""].
    """
    fields = []
    n = len(line)
    i = 0
    while True:
        if i < n and line[i] == '"':
            # Quoted field
            i += 1
            buf = []
            while True:
                if i >= n:
                    raise ValueError("unterminated quoted field")
                c = line[i]
                if c == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                    else:
                        i += 1  # consume closing quote
                        break
                else:
                    buf.append(c)
                    i += 1
            if i < n and line[i] != ',':
                raise ValueError(
                    f"unexpected character {line[i]!r} after closing quote"
                )
            fields.append(''.join(buf))
        else:
            # Unquoted field: taken literally up to the next comma
            j = line.find(',', i)
            if j == -1:
                j = n
            fields.append(line[i:j])
            i = j

        if i >= n:
            return fields
        # line[i] is a comma separator; skip it and parse the next field
        i += 1
