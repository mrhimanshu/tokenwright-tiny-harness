def rle_encode(s: str) -> str:
    """
    Run-length encodes the string s: each maximal run of the same character 
    becomes the character followed by the run length in decimal.
    Returns "" for an empty string.
    """
    if not s:
        return ""

    encoded_parts = []
    i = 0
    n = len(s)

    while i < n:
        char = s[i]
        count = 1
        j = i + 1
        
        # Count the length of the current run
        while j < n and s[j] == char:
            count += 1
            j += 1
        
        # Append the character and its count
        encoded_parts.append(char)
        encoded_parts.append(str(count))
        
        # Move the index to the start of the next run
        i = j
        
    return "".join(encoded_parts)

if __name__ == '__main__':
    # Test cases
    assert rle_encode('aaab') == 'a3b1'
    assert rle_encode('abc') == 'a1b1c1'
    assert rle_encode('') == ''
    assert rle_encode('aaaa') == 'a4'
    assert rle_encode('AABBCC') == 'A2B2C2'
