def parse_csv_line(line: str) -> list:
    """
    Parses one CSV line into a list of field strings according to specified CSV rules.

    Rules:
    1. Fields are separated by commas.
    2. Fields can be quoted using double quotes.
    3. Inside quotes, "" means a literal double quote, and commas are literal.
    4. After a quoted field's closing quote, the next character must be a comma or EOF.
    5. An unterminated quoted field raises ValueError.
    6. An empty input string ("") returns [''].
    """
    if line == "":
        # Special handling for the empty line requirement
        return [""]

    fields = []
    current_field = []
    i = 0
    in_quotes = False
    n = len(line)

    while i < n:
        char = line[i]

        if in_quotes:
            if char == '"':
                # Check if this quote is an escaped quote ("")
                if i + 1 < n and line[i + 1] == '"':
                    current_field.append('"')
                    i += 2
                    continue
                else:
                    # This is the closing quote
                    in_quotes = False
                    i += 1

                    # CRITICAL VALIDATION: After closing quote, must be ',' or EOF
                    if i < n and line[i] != ',':
                        raise ValueError(f"Invalid CSV format: characters after closing quote in line: {line}")
                    continue
            else:
                # Inside quotes, all characters are literal
                current_field.append(char)
                i += 1
        
        else:  # Not in quotes (Standard field processing)
            if char == ',':
                # End of field
                fields.append("".join(current_field))
                current_field = []
                i += 1
            elif char == '"':
                # Start of a quoted field. Must be the first non-whitespace/non-delimiter character.
                # Since we are tracking the current field content, if current_field is non-empty,
                # the quote is treated as a literal character inside an unquoted field.
                if current_field:
                    current_field.append(char)
                    i += 1
                else:
                    in_quotes = True
                    i += 1
            else:
                # Regular character
                current_field.append(char)
                i += 1

    # Post-loop validation
    if in_quotes:
        # Unterminated quoted field
        raise ValueError(f"Unterminated quoted field in line: {line}")

    # Process the final collected field
    fields.append("".join(current_field))

    return fields
