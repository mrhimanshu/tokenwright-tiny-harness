def eval_rpn(tokens: list) -> int:
    """Evaluate a reverse Polish notation expression.

    Tokens are integers written as strings (possibly negative) or the
    operators +, -, *, /. Division truncates toward zero.
    """
    stack = []
    for tok in tokens:
        if tok in ("+", "-", "*", "/"):
            b = stack.pop()
            a = stack.pop()
            if tok == "+":
                stack.append(a + b)
            elif tok == "-":
                stack.append(a - b)
            elif tok == "*":
                stack.append(a * b)
            else:
                # Truncate toward zero, using integer arithmetic to avoid
                # floating-point precision loss on large values.
                q = abs(a) // abs(b)
                stack.append(q if (a < 0) == (b < 0) else -q)
        else:
            stack.append(int(tok))
    return stack[-1]
