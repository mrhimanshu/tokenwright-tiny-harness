import sys

# Increase recursion limit for deep glob matching
# This is necessary for patterns like '*' matching many characters.
sys.setrecursionlimit(2000)


def glob_match(pattern: str, name: str) -> bool:
    """
    Returns True if name matches the whole pattern based on glob syntax.

    * matches any run of characters (including none).
    ? matches exactly one character.
    [abc] matches one character in the set, ranges like [a-f] are allowed,
    [!abc] matches one character NOT in the set.
    Literal [ and ] are handled by the parser.
    """
    memo = {}

    def _match(p_start: int, n_start: int) -> bool:
        state = (p_start, n_start)
        if state in memo:
            return memo[state]

        # Base case 1: Pattern exhausted
        if p_start == len(pattern):
            result = n_start == len(name)
            memo[state] = result
            return result

        p_char = pattern[p_start]

        # Base case 2: Name exhausted (and pattern is not just '*')
        if n_start == len(name):
            # If remaining pattern consists only of '*', it matches the empty suffix
            is_all_stars = True
            for i in range(p_start, len(pattern)):
                if pattern[i] != '*':
                    is_all_stars = False
                    break
            memo[state] = is_all_stars
            return is_all_stars

        result = False

        if p_char == '*':
            # '*' matches zero characters: (p_start + 1, n_start)
            # OR '*' matches one or more characters: (p_start, n_start + 1)
            result = _match(p_start + 1, n_start) or _match(p_start, n_start + 1)

        elif p_char == '?':
            # '?' matches exactly one character
            result = _match(p_start + 1, n_start + 1)

        elif p_char == '[':
            # --- Character Class Processing ---
            
            # 1. Find closing bracket
            try:
                p_end = pattern.index(']', p_start + 1)
            except ValueError:
                # Literal '[' (no closing bracket found)
                if p_char == name[n_start]:
                    result = _match(p_start + 1, n_start + 1)
                else:
                    result = False
                memo[state] = result
                return result

            # 2. Parse the class content
            content = pattern[p_start + 1:p_end]
            
            allowed_chars = set()
            is_negated = False
            
            if content.startswith('!'):
                is_negated = True
                content = content[1:]
                
            i = 0
            while i < len(content):
                char_start = content[i]

                if i + 2 < len(content) and content[i+1] == '-':
                    # Range detection (e.g., 'a-f')
                    char_end = content[i+2]
                    try:
                        start_ord = ord(char_start)
                        end_ord = ord(char_end)
                        
                        if start_ord <= end_ord:
                            for c_ord in range(start_ord, end_ord + 1):
                                allowed_chars.add(chr(c_ord))
                            i += 3  # Skip start, dash, end
                        else:
                            # Invalid range, treat as literal characters
                            allowed_chars.add(char_start)
                            i += 1
                            continue
                    except TypeError:
                        # Should not happen with valid string input
                        allowed_chars.add(char_start)
                        i += 1
                else:
                    # Single character
                    allowed_chars.add(char_start)
                    i += 1

            # 3. Check character match against the current character in name
            char_to_match = name[n_start]
            
            if is_negated:
                # Match if NOT in the defined set
                is_match = char_to_match not in allowed_chars
            else:
                # Match if IN the defined set
                is_match = char_to_match in allowed_chars

            # 4. Recurse if matched
            if is_match:
                result = _match(p_end + 1, n_start + 1)
            else:
                result = False

        else:
            # Normal character match (literal)
            if p_char == name[n_start]:
                result = _match(p_start + 1, n_start + 1)
            else:
                result = False

        memo[state] = result
        return result

    return _match(0, 0)
