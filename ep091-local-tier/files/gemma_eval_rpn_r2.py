def eval_rpn(tokens: list) -> int:
    """
    Evaluates an expression in reverse Polish notation.
    Tokens are strings representing integers (possibly negative) or operators (+, -, *, /).
    Division truncates toward zero.
    """
    stack = []
    
    operators = {'+', '-', '*', '/'}

    for token in tokens:
        if token in operators:
            # Operator encountered. Pop two operands.
            # Note: RPN order dictates that the second popped is the first operand (op1).
            # Example: 2 3 - -> 2 - 3 = 2 - 3
            try:
                operand2 = stack.pop()
                operand1 = stack.pop()
            except IndexError:
                # Should not happen based on constraints
                raise ValueError("Invalid RPN expression: insufficient operands")

            result = 0
            if token == '+':
                result = operand1 + operand2
            elif token == '-':
                result = operand1 - operand2
            elif token == '*':
                result = operand1 * operand2
            elif token == '/':
                # Truncates toward zero, matching C/C++ integer division behavior.
                # We use float division followed by int() conversion.
                result = int(operand1 / operand2)
            
            stack.append(result)
        else:
            # Number encountered. Convert string token to integer and push onto stack.
            try:
                stack.append(int(token))
            except ValueError:
                # Should not happen based on constraints
                raise ValueError(f"Invalid token: {token}")

    # After processing all tokens, the result is the single item left on the stack.
    if not stack:
        return 0
    return stack[0]
