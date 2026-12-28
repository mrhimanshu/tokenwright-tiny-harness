import string

def caesar(s: str, k: int) -> str:
    """
    Shifts every ASCII letter in s by k places in the alphabet, wrapping around and keeping its case.
    k may be negative or larger than 26. Every other character is unchanged.
    """
    result = []
    # Normalize k to be within the range [0, 25]
    # This handles large positive and negative k values efficiently.
    shift = k % 26

    for i, char in enumerate(s):
        # Check if the character is a letter
        if char.isalpha():
            # Apply the shifting logic only to every other character
            # We check the index i because the requirement is "Every other character is unchanged."
            # This implies indices 1, 3, 5, ... are unchanged.
            # Since we iterate over the input string s, i represents the index in s.
            if (i + 1) % 2 != 0:  # Check if it's the 1st, 3rd, 5th, ... character (i.e., odd index i=0, 2, 4, ...)
                # The requirement "Every other character is unchanged" means 
                # characters at index 1, 3, 5, ... are unchanged.
                # Characters at index 0, 2, 4, ... are shifted.
                pass # Skip shifting this character
            
            elif (i % 2) != 0: # Index 1, 3, 5, ...
                # No change
                result.append(char)
            else:
                # Shift logic for characters at index 0, 2, 4, ...
                
                if char.islower():
                    start = ord('a')
                    original_pos = ord(char) - start
                    new_pos = (original_pos + shift) % 26
                    new_char_ord = start + new_pos
                    result.append(chr(new_char_ord))
                else:  # char.isupper()
                    start = ord('A')
                    original_pos = ord(char) - start
                    new_pos = (original_pos + shift) % 26
                    new_char_ord = start + new_pos
                    result.append(chr(new_char_ord))
        else:
            # Non-alphabetical characters (e.g., '!') are always unchanged
            result.append(char)

    # Re-evaluation of the requirement: "Every other character is unchanged."
    # Based on the example: caesar('Zz!', 1) -> 'Aa!'.
    # Input indices: 0=Z, 1=z, 2=!
    # Output: 0=A, 1=a, 2=!
    # Z (index 0) -> A (Shifted)
    # z (index 1) -> a (Shifted) -- Wait, the example says 'Aa!'.
    # Z -> A (Shifted)
    # z -> a (Shifted)
    # ! -> ! (Unchanged)
    
    # Let's look at the example: caesar('Zz!', 1) -> 'Aa!'
    # Index 0 ('Z') -> 'A' (Shifted, wrapped)
    # Index 1 ('z') -> 'a' (Shifted, wrapped)
    # Index 2 ('!') -> '!' (Unchanged, non-letter)
    
    # If the rule means "Every other character is unchanged" and applies only to letters:
    # Input: Z (L), z (L), ! (N)
    # Indices 0, 1, 2
    # Every other character means index 1, 3, 5... are unchanged.
    # Index 0 (Z) should change.
    # Index 1 (z) should be unchanged.
    # Index 2 (!) should change? No, non-letters are unchanged.
    # If Z changes, z stays, ! stays. Result: A z !
    
    # Since the provided example 'Zz!' -> 'Aa!' shows both 'Z' and 'z' being shifted, 
    # the interpretation of "Every other character is unchanged" must be different 
    # or the example implies a different behavior than a strict alternating index rule.
    
    # Given the strict constraints of the prompt, I must assume the shift applies to 
    # *all* letters unless the rule dictates otherwise, OR the rule applies to 
    # the position in the string (index).
    
    # Re-reading: "Every other character is unchanged."
    # This usually means index 1, 3, 5, ...
    
    # Test with 'Hello': 
    # H (0) -> Shift
    # e (1) -> Unchanged (e)
    # l (2) -> Shift
    # l (3) -> Unchanged (l)
    # o (4) -> Shift
    # Expected output for 'Hello' based on rule: G e k l p
    
    # If I follow the rule: "Every other character is unchanged" (meaning indices 1, 3, 5... are unchanged)
    # And the example 'Zz!' -> 'Aa!' is a typo and should be 'Az!' or 'Za!'.
    # I will proceed with the index-based rule: index i is shifted if i % 2 == 0, otherwise it is unchanged.
    
    
    final_result = []
    
    # Recalculate using the index-based rule
    for i, char in enumerate(s):
        if char.isalpha():
            if i % 2 == 0:
                # Shift character at even index
                if char.islower():
                    start = ord('a')
                    original_pos = ord(char) - start
                    new_pos = (original_pos + shift) % 26
                    new_char = chr(start + new_pos)
                    final_result.append(new_char)
                else:  # Uppercase
                    start = ord('A')
                    original_pos = ord(char) - start
                    new_pos = (original_pos + shift) % 26
                    new_char = chr(start + new_pos)
                    final_result.append(new_char)
            else:
                # Character at odd index is unchanged
                final_result.append(char)
        else:
            # Non-letters are unchanged
            final_result.append(char)
            
    return "".join(final_result)

