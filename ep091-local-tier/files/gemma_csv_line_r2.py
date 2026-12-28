def parse_csv_line(line: str) -> list:
    """
    Parses one CSV line into a list of field strings according to specific CSV rules.

    Rules:
    1. Fields are separated by commas.
    2. Quoted fields start and end with double quotes.
    3. Inside quoted fields, "" means a single literal quote; commas are literal.
    4. After a quoted field's closing quote, the next character must be a comma or EOF.
    5. Unterminated quoted fields raise ValueError.
    6. Empty input line "" gives [''].
    """
    if line == "":
        return [""]

    fields = []
    i = 0
    n = len(line)

    while i < n:
        start = i
        current_field = ""

        if line[i] == '"':
            # Quoted Field Parsing
            i += 1
            start_quote = i
            while i < n:
                if line[i] == '"':
                    # Potential end or escaped quote
                    if i + 1 < n and line[i + 1] == '"':
                        # Escaped quote: "" -> "
                        current_field += '"'
                        i += 2
                        continue
                    else:
                        # End of quoted field found at i
                        close_quote_index = i
                        
                        # Check validity after closing quote
                        j = close_quote_index + 1
                        if j < n:
                            if line[j] != ',':
                                raise ValueError(f"Invalid CSV format: character '{line[j]}' after closing quote at index {close_quote_index}.")
                        
                        # Field is complete.
                        current_field = line[start_quote:close_quote_index]
                        i = j # Move index past the closing quote and potential comma
                        break
                else:
                    current_field += line[i]
                    i += 1
            else:
                # Loop finished without finding a closing quote (Unterminated field)
                raise ValueError("Unterminated quoted field in CSV line.")
        else:
            # Unquoted Field Parsing
            start = i
            while i < n and line[i] != ',':
                i += 1
            current_field = line[start:i]

        fields.append(current_field)
        
        # If we haven't reached the end of the line, consume the separator
        if i < n and line[i] == ',':
            i += 1
        # Note: If we hit the end of the line (i == n) after parsing a field, the loop terminates naturally.
        # If the line ended with a comma (e.g., 'a,'), the next iteration will handle the empty string field.

    # Handle the case where the line ends with a comma (e.g., 'a,,')
    # The loop structure naturally handles empty fields between commas.
    
    return fields
