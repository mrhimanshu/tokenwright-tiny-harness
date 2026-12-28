def parse_csv_line(line: str) -> list:
    """
    Parses one CSV line into a list of field strings, handling quoted fields
    with escaped quotes ("") and enforcing CSV structure constraints.
    """
    if not line:
        # Specific requirement: "" (empty line) gives [""]
        return ['']

    fields = []
    current_field_parts = []
    i = 0
    in_quotes = False
    n = len(line)

    while i < n:
        char = line[i]

        if char == '"':
            if not in_quotes:
                # Opening quote: Start of a quoted field.
                in_quotes = True
            else:
                # Inside quotes. Check for escaped quote ("") or closing quote (").
                if i + 1 < n and line[i+1] == '"':
                    # Escaped quote: "" -> "
                    current_field_parts.append('"')
                    i += 2
                    continue
                else:
                    # Closing quote
                    in_quotes = False
                    
                    # Constraint check: After a closing quote, the next character must be a comma or EOL.
                    if i + 1 < n and line[i+1] != ',':
                        raise ValueError("Invalid CSV format: Character after closing quoted field must be comma or end of line.")
                    
                    i += 1
                    # If i is now at the end of the line, the loop terminates and the field is finalized later.
                    continue
        
        elif char == ',':
            # End of field detected (unquoted or quoted field just ended).
            fields.append("".join(current_field_parts))
            current_field_parts = []
            i += 1
            continue
        
        else:
            # Regular character (or quote inside an unquoted field).
            current_field_parts.append(char)
            i += 1
            continue
            
    # Final checks and processing

    if in_quotes:
        # If we reached the end of the line while inside quotes, it's an error.
        raise ValueError("Unterminated quoted field.")
        
    # Append the final field (which handles non-comma terminated fields and trailing empty fields)
    fields.append("".join(current_field_parts))

    return fields
