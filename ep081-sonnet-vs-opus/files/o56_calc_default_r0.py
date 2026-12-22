import operator
import re

_TOKEN = re.compile(r"(0|[1-9][0-9]*)|(\*\*|//|[-+*%()])")

_BINARY = {
    "+": (1, operator.add),
    "-": (1, operator.sub),
    "*": (2, operator.mul),
    "//": (2, operator.floordiv),
    "%": (2, operator.mod),
    "**": (4, operator.pow),
}
_UNARY_PREC = 3


def _tokenize(expr):
    pos = 0
    n = len(expr)
    while pos < n:
        if expr[pos].isspace():
            pos += 1
            continue
        m = _TOKEN.match(expr, pos)
        if m is None:
            raise SyntaxError(f"unexpected character {expr[pos]!r} at {pos}")
        yield m.group(1), m.group(2)
        pos = m.end()


def calc(expr: str) -> int:
    values = []
    # Entries are (precedence, function, arity); "(" is (0, None, 0).
    ops = []

    def apply_top():
        _, func, arity = ops.pop()
        if arity == 1:
            values[-1] = func(values[-1])
        else:
            right = values.pop()
            values[-1] = func(values[-1], right)

    expect_operand = True
    for number, op in _tokenize(expr):
        if expect_operand:
            if number is not None:
                values.append(int(number))
                expect_operand = False
            elif op == "(":
                ops.append((0, None, 0))
            elif op == "-":
                ops.append((_UNARY_PREC, operator.neg, 1))
            elif op == "+":
                ops.append((_UNARY_PREC, operator.pos, 1))
            else:
                raise SyntaxError(f"expected operand, got {op!r}")
        else:
            if number is not None or op == "(":
                raise SyntaxError("expected operator")
            if op == ")":
                while ops and ops[-1][0] > 0:
                    apply_top()
                if not ops:
                    raise SyntaxError("unmatched ')'")
                ops.pop()
            else:
                prec, func = _BINARY[op]
                if op == "**":  # right-associative
                    while ops and ops[-1][0] > prec:
                        apply_top()
                else:
                    while ops and ops[-1][0] >= prec:
                        apply_top()
                ops.append((prec, func, 2))
                expect_operand = True

    if expect_operand:
        raise SyntaxError("unexpected end of expression")
    while ops:
        if ops[-1][0] == 0:
            raise SyntaxError("'(' was never closed")
        apply_top()
    return values[0]
