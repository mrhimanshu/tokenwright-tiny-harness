from fractions import Fraction

def _apply_op(op: str, b: Fraction, a: Fraction) -> Fraction:
    """Applies the operation to two Fraction operands."""
    if op == '+':
        return a + b
    elif op == '-':
        return a - b
    elif op == '*':
        return a * b
    elif op == '/':
        if b == 0:
            raise ZeroDivisionError("Division by zero")
        return a / b
    raise ValueError(f"Unknown operator: {op}")

def _precedence(op: str) -> int:
    """Returns the precedence level of an operator."""
    return {
        '+': 1, '-': 1,
        '*': 2, '/': 2,
    }.get(op, 0)

def _tokenize(s: str) -> list[str]:
    """
    Converts the input string into a list of tokens, handling numbers, 
    operators, parentheses, and correctly identifying unary minus.
    """
    tokens = []
    s = s.replace(' ', '')  # Remove all whitespace
    n = len(s)
    i = 0
    
    # States to track if the next minus sign should be treated as unary
    # True if we are at the start, after an open parenthesis, or after an operator
    expect_operand = True 

    while i < n:
        char = s[i]

        if char.isdigit():
            j = i
            while j < n and s[j].isdigit():
                j += 1
            tokens.append(s[i:j])
            i = j
            expect_operand = False
            continue

        if char in ('+', '-', '*', '/', '(', ')'):
            if char == '-':
                if expect_operand:
                    # Unary minus: Convert '-(X)' or '-X' into '0 - X'
                    tokens.append('0')
                    tokens.append('-')
                    # The next token must be an operand, so expect_operand remains True
                    # (because 0 is treated as a constant, but the operation -X still requires X)
                else:
                    # Binary minus
                    tokens.append('-')
                    expect_operand = True
            else:
                # +, *, /, (, )
                tokens.append(char)
                expect_operand = (char == '(')
            i += 1
        else:
            # Should not happen given the problem constraints
            raise ValueError(f"Invalid character encountered: {char}")

    return tokens

def _shunting_yard(tokens: list[str]) -> list[str]:
    """Converts an infix list of tokens to Reverse Polish Notation (RPN)."""
    output_queue = []
    operator_stack = []
    
    for token in tokens:
        if token.isdigit() or (token.startswith('-') and token[1:].isdigit()):
            # Number (or literal integer)
            output_queue.append(token)
        elif token == '(':
            operator_stack.append(token)
        elif token == ')':
            while operator_stack and operator_stack[-1] != '(':
                output_queue.append(operator_stack.pop())
            if operator_stack and operator_stack[-1] == '(':
                operator_stack.pop() # Discard the '('
            else:
                raise ValueError("Mismatched parentheses")
        else:
            # Token is an operator (+, -, *, /)
            while (operator_stack and operator_stack[-1] != '(' and
                   _precedence(operator_stack[-1]) >= _precedence(token)):
                output_queue.append(operator_stack.pop())
            operator_stack.append(token)
    
    # Pop any remaining operators
    while operator_stack:
        op = operator_stack.pop()
        if op == '(' or op == ')':
            raise ValueError("Mismatched parentheses")
        output_queue.append(op)
        
    return output_queue

def eval_expr(s: str) -> Fraction:
    """
    Evaluates an arithmetic expression exactly and returns a fractions.Fraction.
    Uses the Shunting-Yard algorithm without using eval().
    """
    if not s.strip():
        raise ValueError("Expression is empty")

    try:
        # 1. Tokenize
        tokens = _tokenize(s)
        
        # 2. Convert to RPN
        rpn = _shunting_yard(tokens)
        
        # 3. Evaluate RPN
        operand_stack = []
        for token in rpn:
            if token.isdigit():
                operand_stack.append(Fraction(int(token)))
            else:
                # Operator found
                if len(operand_stack) < 2:
                    raise ValueError("Malformed expression: Not enough operands")
                
                b = operand_stack.pop()
                a = operand_stack.pop()
                
                result = _apply_op(token, b, a)
                operand_stack.append(result)

        if len(operand_stack) != 1:
            raise ValueError("Malformed expression: Too many operands")
            
        return operand_stack[0]

    except ZeroDivisionError as e:
        raise e
    except Exception as e:
        # Re-raise general parsing errors as ValueError
        if isinstance(e, ValueError):
             raise e
        raise ValueError(f"Error processing expression: {e}")


if __name__ == '__main__':
    # Example Tests
    
    # Basic precedence
    assert eval_expr('1 + 2 * 3') == Fraction(7, 1)
    print(f"1 + 2 * 3 = {eval_expr('1 + 2 * 3')}")

    # Parentheses
    assert eval_expr('(1+2)/4') == Fraction(3, 4)
    print(f"(1+2)/4 = {eval_expr('(1+2)/4')}")

    # Unary minus (start of expression)
    assert eval_expr('-3 * 2') == Fraction(-6, 1)
    print(f"-3 * 2 = {eval_expr('-3 * 2')}")

    # Unary minus (after operator)
    assert eval_expr('2 * -3') == Fraction(-6, 1)
    print(f"2 * -3 = {eval_expr('2 * -3')}")

    # Complex expression
    complex_expr = '(1 + 2) * (3 - 4) + 1'
    expected = Fraction(1)
    actual = eval_expr(complex_expr)
    assert actual == expected
    print(f"{complex_expr} = {actual}")

    # Division check
    assert eval_expr('10 / (2 + 3)') == Fraction(2, 5)
    print(f"10 / (2 + 3) = {eval_expr('10 / (2 + 3)')}")

    # Left associativity check
    assert eval_expr('8 / 4 / 2') == Fraction(1, 2)
    print(f"8 / 4 / 2 = {eval_expr('8 / 4 / 2')}")
    
    # Testing spaces
    spaced_expr = " 1 + 2 * 3 "
    assert eval_expr(spaced_expr) == Fraction(7, 1)
    print(f"Spaced expr '{spaced_expr}' = {eval_expr(spaced_expr)}")

    # Testing ZeroDivisionError
    try:
        eval_expr('5 / (3 - 3)')
    except ZeroDivisionError as e:
        print(f"Successfully caught expected error: {e}")
    
    # Testing unary minus inside parens
    assert eval_expr('2 * (-(1+1))') == Fraction(-4, 1)
    print(f'2 * (-(1+1)) = {eval_expr("2 * (-(1+1))")} (Note: Fraction(0, 1) * -4 is -4)')
