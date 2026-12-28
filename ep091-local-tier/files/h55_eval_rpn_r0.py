def eval_rpn(tokens: list) -> int:
    """Evaluate a reverse Polish notation expression with integer operands.

    Supported operators: + - * /
    Division truncates toward zero (C-style), not floor division.
    """
    def trunc_div(a: int, b: int) -> int:
        q = abs(a) // abs(b)
        return -q if (a < 0) != (b < 0) else q

    ops = {
        "+": lambda a, b: a + b,
        "-": lambda a, b: a - b,
        "*": lambda a, b: a * b,
        "/": trunc_div,
    }

    stack = []
    for tok in tokens:
        if tok in ops:
            b = stack.pop()
            a = stack.pop()
            stack.append(ops[tok](a, b))
        else:
            stack.append(int(tok))

    return stack[-1]
