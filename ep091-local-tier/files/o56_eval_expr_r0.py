import re
from fractions import Fraction

_TOKEN = re.compile(r"\s*(?:([0-9]+)|([-+*/()]))")

_PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3}


def _tokenize(s: str) -> list:
    s = s.rstrip()
    tokens = []
    pos = 0
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if m is None:
            raise ValueError(f"invalid character near position {pos}")
        if m.group(1) is not None:
            tokens.append(int(m.group(1)))
        else:
            tokens.append(m.group(2))
        pos = m.end()
    return tokens


def _apply(op: str, values: list) -> None:
    if op == "neg":
        values.append(-values.pop())
        return
    b = values.pop()
    a = values.pop()
    if op == "+":
        values.append(a + b)
    elif op == "-":
        values.append(a - b)
    elif op == "*":
        values.append(a * b)
    else:
        if b == 0:
            raise ZeroDivisionError("division by zero")
        values.append(a / b)


def eval_expr(s: str) -> Fraction:
    """Evaluate an arithmetic expression exactly.

    Raises ZeroDivisionError on division by zero and ValueError on
    malformed input.
    """
    values = []
    ops = []
    expect_operand = True

    for tok in _tokenize(s):
        if expect_operand:
            if isinstance(tok, int):
                values.append(Fraction(tok))
                expect_operand = False
            elif tok == "-":
                ops.append("neg")
            elif tok == "(":
                ops.append("(")
            else:
                raise ValueError(f"unexpected token {tok!r}")
        else:
            if tok == ")":
                while ops and ops[-1] != "(":
                    _apply(ops.pop(), values)
                if not ops:
                    raise ValueError("unbalanced parentheses")
                ops.pop()
            elif isinstance(tok, str) and tok in _PREC:
                while ops and ops[-1] != "(" and _PREC[ops[-1]] >= _PREC[tok]:
                    _apply(ops.pop(), values)
                ops.append(tok)
                expect_operand = True
            else:
                raise ValueError(f"unexpected token {tok!r}")

    if expect_operand:
        raise ValueError("unexpected end of expression")

    while ops:
        op = ops.pop()
        if op == "(":
            raise ValueError("unbalanced parentheses")
        _apply(op, values)

    return values[0]
