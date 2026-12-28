def parse_csv_line(line: str) -> list:
    """Parse one CSV line into a list of field strings."""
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
            if i == n:
                return fields
            if line[i] != ",":
                raise ValueError(
                    f"unexpected character after closing quote at index {i}"
                )
            i += 1
        else:
            # Unquoted field
            j = line.find(",", i)
            if j == -1:
                fields.append(line[i:])
                return fields
            fields.append(line[i:j])
            i = j + 1
