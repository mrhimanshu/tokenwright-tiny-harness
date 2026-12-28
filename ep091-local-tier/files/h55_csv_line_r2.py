def parse_csv_line(line: str) -> list:
    """Parse one CSV line into a list of field strings.

    Rules:
      - Fields are separated by commas.
      - A field starting with a double quote is quoted. It ends at the next
        double quote that is not doubled. Inside, "" stands for one ", and
        commas are literal.
      - After a quoted field's closing quote, the next character must be a
        comma or the end of the line, otherwise ValueError is raised.
      - An unterminated quoted field raises ValueError.
      - Unquoted fields are taken literally; a quote in the middle of an
        unquoted field is an ordinary character.
      - An empty line gives [""].
    """
    fields = []
    n = len(line)
    i = 0

    while True:
        # Parse one field starting at position i.
        if i < n and line[i] == '"':
            # Quoted field.
            i += 1
            buf = []
            closed = False
            while i < n:
                c = line[i]
                if c == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                    else:
                        # Closing quote.
                        i += 1
                        closed = True
                        break
                else:
                    buf.append(c)
                    i += 1
            if not closed:
                raise ValueError("unterminated quoted field")
            if i < n and line[i] != ',':
                raise ValueError(
                    f"unexpected character {line[i]!r} after closing quote"
                )
            fields.append(''.join(buf))
        else:
            # Unquoted field: literal up to the next comma or end of line.
            j = line.find(',', i)
            if j == -1:
                j = n
            fields.append(line[i:j])
            i = j

        # Now i is either at a comma or at the end of the line.
        if i >= n:
            break
        # Skip the separating comma; the loop then parses the next field
        # (which may be empty, e.g. for a trailing comma).
        i += 1

    return fields
