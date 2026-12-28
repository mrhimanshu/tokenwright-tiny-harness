def eval_rpn(tokens: list) -> int:
    """
    Evaluates an expression in reverse Polish notation.

    Tokens are strings representing integers (possibly negative) or operators (+, -, *, /).
    Division truncates toward zero.
    """
    stack = []

    for token in tokens:
        try:
            # Attempt to parse the token as an integer
            number = int(token)
            stack.append(number)
        except ValueError:
            # Token must be an operator
            
            if len(stack) < 2:
                # This case should not happen based on problem description ("always valid")
                raise ValueError("Invalid RPN expression: not enough operands")

            # Operands are popped in reverse order of appearance in the expression
            # [..., operand1, operand2]
            operand2 = stack.pop()
            operand1 = stack.pop()

            if token == '+':
                result = operand1 + operand2
            elif token == '-':
                result = operand1 - operand2
            elif token == '*':
                result = operand1 * operand2
            elif token == '/':
                # Division truncates toward zero (like C/integer division),
                # which is achieved by casting the float result of standard division to int.
                # e.g., int(-7 / 2) = -3.
                # e.g., int(7 / -2) = -3.
                result = int(operand1 / operand2)
            else:
                raise ValueError(f"Unknown operator: {token}")

            stack.append(result)

    if len(stack) != 1:
        raise ValueError("Invalid RPN expression: too many operands")
        
    return stack[0]
