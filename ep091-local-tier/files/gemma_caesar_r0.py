def caesar(s: str, k: int) -> str:
    """
    Shift every ASCII letter in s by k places in the alphabet, wrapping around and keeping its case.
    k may be negative or larger than 26. Every other character (at even indices: 0, 2, 4, ...) is shifted.
    
    Args:
        s: The input string.
        k: The shift amount.
        
    Returns:
        The encrypted string.
    """
    result = []
    # Calculate the effective shift, handling large positive or negative k
    # Python's % operator handles negative numbers correctly for modular arithmetic
    effective_k = k % 26
    
    for i, char in enumerate(s):
        # Check the condition: shift only applies to characters at even indices
        if i % 2 == 0 and char.isalpha():
            
            if char.islower():
                # Handle lowercase letters
                base = ord('a')
                # 1. Convert char to 0-25 range (p)
                # 2. Apply shift: (p + effective_k) % 26
                # 3. Convert back to ASCII: + base
                p = ord(char) - base
                new_p = (p + effective_k) % 26
                new_char = chr(new_p + base)
            
            elif char.isupper():
                # Handle uppercase letters
                base = ord('A')
                p = ord(char) - base
                new_p = (p + effective_k) % 26
                new_char = chr(new_p + base)
            
            else:
                # Character is alphabetic but not a letter (shouldn't happen if isalpha() is true, but safe)
                new_char = char
        else:
            # Index is odd, or character is not a letter, so keep it unchanged
            new_char = char
            
        result.append(new_char)
        
    return "".join(result)

if __name__ == '__main__':
    # Test cases based on strict interpretation of "Every other character is shifted"
    
    # 1. Basic positive shift
    # 'a'->'b', 'b' (keep), 'c'->'d'
    print(f"caesar('abc', 1) -> '{caesar('abc', 1)}'") # Expected based on rule: bbd

    # 2. Mixed case and non-alpha
    # 'Z'->'A', 'z' (keep), '!' (keep/not letter)
    print(f"caesar('Zz!', 1) -> '{caesar('Zz!', 1)}'") # Expected based on rule: Az!
    
    # 3. Large negative shift
    # k = -27. effective_k = -1 % 26 = 25 (shift back 1, or forward 25)
    # 'H'->'G', 'e' (keep), 'l'->'k'
    print(f"caesar('Hello', -27) -> '{caesar('Hello', -27)}'") # Expected based on rule: Gllkn
    
    # 4. Wrap around (A->Z)
    # k=1, 'A'->'B', 'b' (keep), 'C'->'D'
    print(f"caesar('AbC', 1) -> '{caesar('AbC', 1)}'") # Expected: B b D
    
    # 5. Negative wrap around (A->Z)
    # k=-1, 'A'->'Z', 'b' (keep), 'C'->'B'
    print(f"caesar('AbC', -1) -> '{caesar('AbC', -1)}'") # Expected: Z b B
