def caesar(s: str, k: int) -> str:
    """
    Shifts every letter in s by k places in the alphabet, wrapping around 
    and keeping its case. Non-letter characters remain unchanged.
    Handles large positive or negative k values.
    """
    
    # Normalizes the shift k to be within 0-25.
    # This handles shifts larger than 26 or negative shifts correctly.
    shift = k % 26
    
    result = []
    for char in s:
        if 'a' <= char <= 'z':
            # Handle lowercase letters
            start_ord = ord('a')
            # Calculate new position: (current - base + shift) % 26
            new_pos = (ord(char) - start_ord + shift) % 26
            new_char = chr(start_ord + new_pos)
            result.append(new_char)
        
        elif 'A' <= char <= 'Z':
            # Handle uppercase letters
            start_ord = ord('A')
            # Calculate new position
            new_pos = (ord(char) - start_ord + shift) % 26
            new_char = chr(start_ord + new_pos)
            result.append(new_char)
        
        else:
            # Non-alphabetic characters remain unchanged
            result.append(char)
            
    return "".join(result)

if __name__ == '__main__':
    # Test cases based on the provided examples
    assert caesar('abc', 1) == 'bcd'
    assert caesar('Zz!', 1) == 'Aa!'
    # -27 % 26 = -1. A shift of -27 is equivalent to a shift of -1.
    assert caesar('Hello', -27) == 'Gdkkn'

    # Additional edge cases
    assert caesar('XYZ', 1) == 'YZA'
    assert caesar('abc', 26) == 'abc'
    assert caesar('Abc', -1) == 'Zab'
    assert caesar('Test 123!', 1) == 'Uftu 123!'
    print("All tests passed.")
