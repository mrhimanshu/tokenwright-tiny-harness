import re
from fractions import Fraction

_TOKEN = re.compile(r"\s*(?:([0-9]+)|([-+*/()]))")

_PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3}


def _tokenize(s: str) -> list:
    tokens = []
    pos = 0
    end = len(s.rstrip())
    while pos < end:
        m = _TOKEN.match(s, pos)
        if m is None:
            raise ValueError(f"invalid character at or after position {pos}")
        if m.group(1) is not None:
            tokens.append(Fraction(int(m.group(1))))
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
    """Evaluate an arithmetic expression exactly and return a Fraction."""
    values = []
    ops = []
    expect_operand = True

    for tok in _tokenize(s):
        if expect_operand:
            if isinstance(tok, Fraction):
                values.append(tok)
                expect_operand = False
            elif tok == "(":
                ops.append(tok)
            elif tok == "-":
                ops.append("neg")
            else:
                raise ValueError(f"expected an operand, got {tok!r}")
        else:
            if isinstance(tok, Fraction) or tok == "(":
                raise ValueError("expected an operator between operands")
            if tok == ")":
                while ops and ops[-1] != "(":
                    _apply(ops.pop(), values)
                if not ops:
                    raise ValueError("unbalanced ')'")
                ops.pop()
            else:
                while ops and ops[-1] != "(" and _PREC[ops[-1]] >= _PREC[tok]:
                    _apply(ops.pop(), values)
                ops.append(tok)
                expect_operand = True

    if expect_operand:
        raise ValueError("unexpected end of expression")

    while ops:
        op = ops.pop()
        if op == "(":
            raise ValueError("unbalanced '('")
        _apply(op, values)

    return values[0]
