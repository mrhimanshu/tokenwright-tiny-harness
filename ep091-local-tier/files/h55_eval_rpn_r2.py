def eval_rpn(tokens: list) -> int:
    """Evaluate a reverse Polish notation expression.

    Supports integers (possibly negative, given as strings) and the
    operators +, -, *, /. Division truncates toward zero.
    """

    def div_trunc(a: int, b: int) -> int:
        # Integer division truncating toward zero (C semantics),
        # computed exactly without floating point.
        q = abs(a) // abs(b)
        return q if (a < 0) == (b < 0) else -q

    stack = []
    for tok in tokens:
        t = str(tok).strip()
        if t in ("+", "-", "*", "/"):
            b = stack.pop()
            a = stack.pop()
            if t == "+":
                stack.append(a + b)
            elif t == "-":
                stack.append(a - b)
            elif t == "*":
                stack.append(a * b)
            else:
                stack.append(div_trunc(a, b))
        else:
            stack.append(int(t))
    return stack[-1]
