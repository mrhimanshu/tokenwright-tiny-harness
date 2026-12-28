def eval_rpn(tokens: list) -> int:
    """Evaluate a reverse Polish notation expression.

    Division truncates toward zero.
    """
    stack = []
    for token in tokens:
        if token in ("+", "-", "*", "/"):
            b = stack.pop()
            a = stack.pop()
            if token == "+":
                result = a + b
            elif token == "-":
                result = a - b
            elif token == "*":
                result = a * b
            else:
                # Integer-only arithmetic avoids float precision loss.
                result = abs(a) // abs(b)
                if (a < 0) != (b < 0):
                    result = -result
            stack.append(result)
        else:
            stack.append(int(token))
    return stack[-1]
