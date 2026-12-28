import typing

def glob_match(pattern: str, name: str) -> bool:
    """
    Returns True if name matches the whole pattern based on glob syntax rules.

    Pattern syntax:
    * matches any run of characters (including none)
    ? matches exactly one character
    [abc] matches one character in the set
    [a-f] allows ranges
    [!abc] matches one character NOT in the set
    """

    # Memoization cache: (pattern_index, name_index) -> boolean
    memo: typing.Dict[typing.Tuple[int, int], bool] = {}

    def parse_set(pattern: str, start_p_index: int) -> typing.Optional[typing.Set[str]]:
        """
        Parses the content inside a glob bracket [...] and returns the set of matching characters.
        Returns None if the pattern is invalid or the set is empty/unparsable.
        """
        # Start parsing immediately after the '['
        i = start_p_index + 1

        # Handle literal '[' based on the specific rule: 
        # If ']' follows immediately after '[' or '[!', it's a literal set member.
        # We interpret this as: if the content is empty, return a set containing only the literal brackets.
        if i >= len(pattern):
             return None # Should not happen if caller checks for ']'

        is_negated = (pattern[i] == '!')
        i += 1 # Move past '!' if present

        chars = set()
        
        while i < len(pattern) and pattern[i] != ']':
            current_char = pattern[i]
            
            if current_char == '-':
                # Potential start of a range: [a-f]
                if i > 0 and pattern[i-1] not in '?![]*':
                    try:
                        start_char = pattern[i-1]
                        end_char = pattern[i+1]
                        # Check if the characters are comparable (i.e., ASCII/Unicode)
                        if ord(start_char) <= ord(end_char):
                            for char_code in range(ord(start_char), ord(end_char) + 1):
                                chars.add(chr(char_code))
                            i += 2 # Move past both start and end
                            continue # Range processed
                        else:
                             # Not a valid increasing range, treat '-' as literal
                             chars.add('-')
                             i += 1
                             continue
                    except (TypeError, IndexError):
                        # Range parsing failed, treat '-' as literal
                        chars.add('-')
                        i += 1
                        continue

            elif current_char == ']':
                # Should have been caught by the while loop condition, but safety check
                break
            else:
                # Literal character
                chars.add(current_char)
                i += 1

        if i < len(pattern) and pattern[i] == ']':
            return chars
        return None # Missing closing bracket

    def match_recursive(p_idx: int, n_idx: int) -> bool:
        state = (p_idx, n_idx)
        if state in memo:
            return memo[state]

        # Base Case 1: Both strings exhausted successfully
        if p_idx == len(pattern):
            return n_idx == len(name)

        # Base Case 2: Pattern exhausted, but name remains
        if n_idx == len(name):
            # If name is done, check if remaining pattern is only '*'
            for j in range(p_idx, len(pattern)):
                if pattern[j] != '*':
                    return False
            return True

        p_char = pattern[p_idx]
        
        result = False

        if p_char == '*':
            # '*' matches zero characters OR '*' matches one character and continues matching
            
            # 1. '*' matches zero characters (Skip '*')
            match_zero = match_recursive(p_idx + 1, n_idx)
            
            # 2. '*' matches one or more characters (Keep '*' and consume one char from name)
            match_one_or_more = match_recursive(p_idx, n_idx + 1)
            
            result = match_zero or match_one_or_more

        elif p_char == '?':
            # '?' matches exactly one character
            result = match_recursive(p_idx + 1, n_idx + 1)
        
        elif p_char == '[':
            # Handle bracket notation
            set_data = parse_set(pattern, p_idx)
            
            if set_data is not None:
                # Check if current name character is in the set
                is_in_set = name[n_idx] in set_data
                
                if is_in_set:
                    # If it matches, move past the entire bracket structure
                    # We find the closing bracket manually since parse_set didn't return the index
                    end_p_idx = pattern.find(']', p_idx)
                    if end_p_idx != -1:
                         result = match_recursive(end_p_idx + 1, n_idx + 1)
                else:
                    result = False
            else:
                # Literal bracket matching (e.g., pattern contains '[]' or '[!')
                # If the set parsing failed to find a valid bracket structure, treat the whole thing as a literal
                literal_match = (p_char == name[n_idx])
                result = match_recursive(p_idx + 1, n_idx + 1) if literal_match else False

        else:
            # Standard literal character match
            result = (p_char == name[n_idx]) and match_recursive(p_idx + 1, n_idx + 1)

        memo[state] = result
        return result

    return match_recursive(0, 0)

if __name__ == '__main__':
    # Test cases provided in prompt
    print(f"*.py vs main.py: {glob_match('*.py', 'main.py')} (Expected: True)")
    print(f"a?c vs abbc: {glob_match('a?c', 'abbc')} (Expected: False)") # Length mismatch
    print(f"[!a-c]x vs dx: {glob_match('[!a-c]x', 'dx')} (Expected: True)") # d is outside a-c

    # Additional comprehensive tests
    print(f"test vs test: {glob_match('test', 'test')} (Expected: True)")
    print(f"test vs Test: {glob_match('test', 'Test')} (Expected: False)") # Case sensitive
    print(f"a*b vs acb: {glob_match('a*b', 'acb')} (Expected: True)")
    print(f"a*b vs ab: {glob_match('a*b', 'ab')} (Expected: True)")
    print(f"a*b vs axb: {glob_match('a*b', 'axb')} (Expected: True)")
    print(f"a*b vs c: {glob_match('a*b', 'c')} (Expected: False)")
    print(f"??? vs abc: {glob_match('???', 'abc')} (Expected: True)")
    print(f"?? vs a: {glob_match('??', 'a')} (Expected: False)")
    
    # Bracket tests
    print(f"[abc] vs a: {glob_match('[abc]', 'a')} (Expected: True)")
    print(f"[abc] vs d: {glob_match('[abc]', 'd')} (Expected: False)")
    print(f"[a-z] vs b: {glob_match('[a-z]', 'b')} (Expected: True)")
    print(f"[1-3] vs 2: {glob_match('[1-3]', '2')} (Expected: True)")
    print(f"[a-A] vs z: {glob_match('[a-A]', 'z')} (Expected: False)")
    print(f"[a-A] vs Z: {glob_match('[a-A]', 'Z')} (Expected: True)")

    # Negated set tests
    print(f"[!a-c] vs d: {glob_match('[!a-c]', 'd')} (Expected: True)")
    print(f"[!a-c] vs b: {glob_match('[!a-c]', 'b')} (Expected: False)")
    print(f"[!a-z] vs Z: {glob_match('[!a-z]', 'Z')} (Expected: True)")
    print(f"[!a] vs b: {glob_match('[!a]', 'b')} (Expected: True)")
    print(f"[!a] vs a: {glob_match('[!a]', 'a')} (Expected: False)")

    # Edge/Literal cases
    print(f"[*] vs abc: {glob_match('[*]', 'abc')} (Expected: True) (Literal bracket)")
    print(f"[] vs abc: {glob_match('[]', 'abc')} (Expected: False) (Empty literal set)")
    print(f"[] vs [] : {glob_match('[]', '[]')} (Expected: True) (Literal bracket match)")

