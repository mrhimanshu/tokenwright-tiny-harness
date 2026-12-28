def parse_csv_line(line: str) -> list:
    """Parse one CSV line into a list of field strings.

    Rules:
      * Fields are separated by commas.
      * A field starting with a double quote is quoted. It ends at the next
        double quote that is not doubled. Inside it, "" stands for a single ",
        and commas are literal.
      * The character after a quoted field's closing quote must be a comma or
        the end of the line, otherwise ValueError is raised.
      * An unterminated quoted field raises ValueError.
      * Unquoted fields are taken literally.
      * An empty line gives [""].
    """
    n = len(line)
    fields = []
    i = 0

    while True:
        if i < n and line[i] == '"':
            # Quoted field
            i += 1  # skip opening quote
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
                        i += 1  # skip closing quote
                        break
                else:
                    buf.append(c)
                    i += 1
            fields.append(''.join(buf))
            if i < n and line[i] != ',':
                raise ValueError(
                    f"unexpected character {line[i]!r} after closing quote at position {i}"
                )
        else:
            # Unquoted field: literal up to next comma or end of line
            j = line.find(',', i)
            if j == -1:
                j = n
            fields.append(line[i:j])
            i = j

        if i >= n:
            break
        i += 1  # skip the separating comma

    return fields
