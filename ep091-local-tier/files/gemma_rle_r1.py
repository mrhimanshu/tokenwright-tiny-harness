def rle_encode(s: str) -> str:
    """
    Run-length encodes the input string s.

    Each maximal run of the same character is encoded as the character 
    followed by the run length in decimal. Returns "" for an empty input string.
    """
    if not s:
        return ""

    encoded_parts = []
    i = 0
    n = len(s)

    while i < n:
        current_char = s[i]
        count = 0
        j = i
        while j < n and s[j] == current_char:
            count += 1
            j += 1
        
        encoded_parts.append(f"{current_char}{count}")
        i = j
        
    return "".join(encoded_parts)
