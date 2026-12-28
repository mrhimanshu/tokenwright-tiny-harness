from fractions import Fraction

def eval_expr(s: str) -> Fraction:
    """
    Evaluates an arithmetic expression exactly and returns a fractions.Fraction.
    Supports +, -, *, /, parentheses, and unary minus.
    """
    
    def skip_whitespace(i: int) -> int:
        """Skips any leading whitespace."""
        while i < len(s) and s[i].isspace():
            i += 1
        return i

    def parse_factor(i: int) -> Fraction:
        """
        Handles primary expressions: numbers, unary minus, or parenthesized expressions.
        """
        i = skip_whitespace(i)
        
        # 1. Parentheses
        if i < len(s) and s[i] == '(':
            i += 1
            result = parse_expr(i)
            i = skip_whitespace(i)
            if i >= len(s) or s[i] != ')':
                raise SyntaxError(f"Expected closing parenthesis, found end of input at index {i}.")
            i += 1
            return result, i

        # 2. Unary Minus
        elif i < len(s) and s[i] == '-':
            i += 1
            # Recurse to handle the rest of the factor
            result, i = parse_factor(i)
            return Fraction(-result), i

        # 3. Numbers
        elif i < len(s) and s[i].isdigit():
            start = i
            while i < len(s) and s[i].isdigit():
                i += 1
            num_str = s[start:i]
            return Fraction(int(num_str)), i

        # If we reach here, we likely hit an invalid character or incomplete expression
        raise SyntaxError(f"Unexpected character at index {i}: {s[i]}")


    def parse_term(i: int) -> Fraction:
        """
        Handles multiplication and division (* /).
        """
        # Start with a factor
        result, i = parse_factor(i)
        
        while True:
            i = skip_whitespace(i)
            if i >= len(s):
                break
            
            op = s[i]
            if op == '*':
                i += 1
                rhs, i = parse_factor(i)
                result *= rhs
            elif op == '/':
                i += 1
                rhs, i = parse_factor(i)
                if rhs == 0:
                    raise ZeroDivisionError("Division by zero")
                result /= rhs
            else:
                break
        return result, i


    def parse_expr(i: int) -> Fraction:
        """
        Handles addition and subtraction (+ -).
        """
        # Start with a term
        result, i = parse_term(i)
        
        while True:
            i = skip_whitespace(i)
            if i >= len(s):
                break
            
            op = s[i]
            if op == '+':
                i += 1
                rhs, i = parse_term(i)
                result += rhs
            elif op == '-':
                i += 1
                rhs, i = parse_term(i)
                result -= rhs
            else:
                break
        return result, i

    # Entry point: Start parsing from the beginning of the string
    result, final_idx = parse_expr(0)

    # Check if there are remaining non-whitespace characters
    final_idx = skip_whitespace(final_idx)
    if final_idx < len(s):
        raise SyntaxError(f"Unexpected characters remaining after parsing: {s[final_idx:]}")

    return result

# Example usage/Tests (Optional, but helpful for verification)
if __name__ == '__main__':
    print(f"'1 + 2 * 3' -> {eval_expr('1 + 2 * 3')}") # Expected: 7
    print(f"'(1+2)/4' -> {eval_expr('(1+2)/4')}") # Expected: 3/4
    print(f"'2*-3' -> {eval_expr('2*-3')}") # Expected: -6
    print(f"'--4' -> {eval_expr('--4')}") # Expected: -4
    print(f"'1/2' -> {eval_expr('1/2')}") # Expected: 1/2
    print(f"'8/4/2' -> {eval_expr('8/4/2')}") # Expected: 1
    print(f"'1+-1' -> {eval_expr('1+-1')}") # Expected: 0
    print(f"' ( 5 ) ' -> {eval_expr(' ( 5 ) ')}") # Expected: 5
    
    try:
        print(f"ZeroDivisionError test: {eval_expr('1/0')}")
    except ZeroDivisionError as e:
        print(f"Caught expected error: {e}")
