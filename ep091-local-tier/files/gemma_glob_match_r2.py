import re

def _match_char_class(pattern_str: str, name_char: str, start_p_idx: int) -> bool:
    """
    Checks if name_char matches the character class defined in the pattern starting at start_p_idx.
    Returns (match_result, end_p_idx)
    """
    p = pattern_str
    n = name_char
    
    # We assume start_p_idx points to '['
    p_idx = start_p_idx + 1
    
    # Check for negated class
    is_negated = p[p_idx] == '!'
    
    if is_negated:
        p_idx += 1
    
    allowed_chars = set()
    
    while p_idx < len(p) and p[p_idx] != ']':
        char = p[p_idx]
        
        # Check for range [a-z]
        if p_idx + 2 < len(p) and p[p_idx+1] == '-' and p[p_idx+2] != ']':
            start_c = char
            end_c = p[p_idx+2]
            
            # Handle case where range is empty (e.g., [z-a])
            if start_c <= end_c:
                for char_code in range(ord(start_c), ord(end_c) + 1):
                    allowed_chars.add(chr(char_code))
                p_idx += 3 # Skip start, -, end
            else:
                # Empty range, do nothing
                p_idx += 3
        # Single character
        else:
            allowed_chars.add(char)
            p_idx += 1

    # The character class ends at ']'
    end_p_idx = p_idx + 1
    
    if is_negated:
        return n not in allowed_chars, end_p_idx
    else:
        return n in allowed_chars, end_p_idx


def glob_match(pattern: str, name: str) -> bool:
    """
    Returns True if name matches the whole pattern using glob syntax.
    * matches any run of characters (including none).
    ? matches exactly one character.
    [abc] matches one character in the set.
    [a-f] and [!abc] are allowed.
    """
    memo = {}

    def match(p_idx: int, n_idx: int) -> bool:
        """
        Recursive helper function using memoization.
        Checks if pattern[p_idx:] matches name[n_idx:].
        """
        if (p_idx, n_idx) in memo:
            return memo[(p_idx, n_idx)]

        # Base Case 1: Pattern exhausted
        if p_idx == len(pattern):
            result = (n_idx == len(name))
            memo[(p_idx, n_idx)] = result
            return result

        # Base Case 2: Name exhausted, but pattern remains
        if n_idx == len(name):
            # Only match if remaining pattern is a sequence of '*'
            remaining_p = pattern[p_idx:]
            if '*' in remaining_p:
                # Check if all remaining non-'*' are empty (they must be literals)
                if all(c == '*' for c in remaining_p if c != '*'):
                    memo[(p_idx, n_idx)] = True
                    return True
            
            # If we have remaining characters that aren't '*', it must fail.
            memo[(p_idx, n_idx)] = False
            return False

        # Current pattern element
        p_char = pattern[p_idx]

        result = False

        if p_char == '*':
            # Case 1: '*' matches zero characters
            if match(p_idx + 1, n_idx):
                result = True
            # Case 2: '*' matches one or more characters (if Case 1 fails)
            elif match(p_idx, n_idx + 1):
                result = True

        elif p_char == '?':
            # '?' matches exactly one character
            result = match(p_idx + 1, n_idx + 1)

        elif p_char == '[':
            # Handle character class [abc], [a-f], [!abc]
            # Peek to see if it's a class or a literal
            if p_idx + 1 < len(pattern) and (pattern[p_idx+1] == '!' or not pattern[p_idx+1].isalpha() and pattern[p_idx+1] != ']'):
                
                # Check if it's a character class
                match_res, next_p_idx = _match_char_class(pattern, name[n_idx], p_idx)
                
                if match_res:
                    result = match(next_p_idx, n_idx + 1)
                # If it's not a match, result remains False

            else:
                # Literal '[' (no special follow-up)
                # Since the requirement says "A "[" with no closing "]" is a literal "[", 
                # we treat it like any other literal character if the class syntax is violated.
                # However, based on typical glob behavior and the constraints, 
                # we assume here that if it doesn't start a valid set, it's literal.
                # Since we are looking for character match:
                result = (p_char == name[n_idx]) and match(p_idx + 1, n_idx + 1)


        else:
            # Literal match (any other character)
            result = (p_char == name[n_idx]) and match(p_idx + 1, n_idx + 1)

        memo[(p_idx, n_idx)] = result
        return result

    return match(0, 0)
