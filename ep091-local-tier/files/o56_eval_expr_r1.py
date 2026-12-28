import re
from fractions import Fraction

_TOKEN = re.compile(r"\s*(?:([0-9]+)|([-+*/()]))")
_PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3}


def _tokenize(s: str) -> list[str]:
    s = s.rstrip()
    tokens = []
    pos = 0
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if m is None:
            raise ValueError(f"invalid character near position {pos}")
        tokens.append(m.group(1) or m.group(2))
        pos = m.end()
    return tokens


def _apply(op: str, values: list[Fraction]) -> None:
    b = values.pop()
    if op == "neg":
        values.append(-b)
        return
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
    """Evaluate an arithmetic expression exactly."""
    values: list[Fraction] = []
    ops: list[str] = []
    expect_operand = True

    for tok in _tokenize(s):
        if expect_operand:
            if tok == "-":
                ops.append("neg")
            elif tok == "(":
                ops.append("(")
            elif tok[0].isdigit():
                values.append(Fraction(int(tok)))
                expect_operand = False
            else:
                raise ValueError(f"unexpected token {tok!r}")
        elif tok == ")":
            while ops and ops[-1] != "(":
                _apply(ops.pop(), values)
            if not ops:
                raise ValueError("unbalanced ')'")
            ops.pop()
        elif tok in _PREC:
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
            raise ValueError("unbalanced '('")
        _apply(op, values)

    return values[0]
