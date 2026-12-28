def parse_csv_line(line: str) -> list:
    """Parse a single CSV line into a list of field strings.

    Raises ValueError on an unterminated quoted field or on unexpected
    characters after a closing quote.
    """
    fields = []
    n = len(line)
    i = 0

    while True:
        if i < n and line[i] == '"':
            # Quoted field
            i += 1
            parts = []
            while True:
                j = line.find('"', i)
                if j == -1:
                    raise ValueError("unterminated quoted field")
                parts.append(line[i:j])
                if j + 1 < n and line[j + 1] == '"':
                    parts.append('"')
                    i = j + 2
                else:
                    i = j + 1
                    break
            fields.append("".join(parts))
            if i < n and line[i] != ",":
                raise ValueError(
                    f"unexpected character after closing quote at index {i}"
                )
        else:
            # Unquoted field, taken literally
            j = line.find(",", i)
            if j == -1:
                j = n
            fields.append(line[i:j])
            i = j

        # Here i is either at a comma or at the end of the line
        if i >= n:
            return fields
        i += 1  # skip the comma; a trailing comma yields a final empty field
