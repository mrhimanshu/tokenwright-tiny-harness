"""Evaluate integer expressions with Python 3 semantics, without eval/ast."""

import operator
import re

__all__ = ["calc"]

_TOKEN = re.compile(r" *(?:([0-9]+)|(\*\*|//|[-+*%()]))")

# Unary operators are stored as "u+" / "u-" to distinguish them from binary ones.
_PRECEDENCE = {
    "+": 1,
    "-": 1,
    "*": 2,
    "//": 2,
    "%": 2,
    "u+": 3,
    "u-": 3,
    "**": 4,
}

_BINARY = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "//": operator.floordiv,
    "%": operator.mod,
    "**": operator.pow,
}


def _apply(op: str, values: list[int]) -> None:
    """Apply one operator to the top of the value stack."""
    if op == "u-":
        values[-1] = -values[-1]
    elif op == "u+":
        values[-1] = +values[-1]
    else:
        right = values.pop()
        values[-1] = _BINARY[op](values[-1], right)


def calc(expr: str) -> int:
    """Return the value of the integer expression `expr`.

    Raises ZeroDivisionError for division or modulo by zero, and SyntaxError
    for malformed input.
    """
    values: list[int] = []
    ops: list[str] = []
    expect_operand = True
    end = len(expr.rstrip(" "))
    pos = 0

    while pos < end:
        match = _TOKEN.match(expr, pos)
        if match is None:
            raise SyntaxError(f"invalid character at position {pos}")
        pos = match.end()
        number, symbol = match.groups()

        if expect_operand:
            if number is not None:
                if number[0] == "0" and number.strip("0"):
                    raise SyntaxError("leading zeros are not allowed")
                values.append(int(number))
                expect_operand = False
            elif symbol == "(":
                ops.append(symbol)
            elif symbol in ("+", "-"):
                # A prefix operator never forces earlier operators to run.
                ops.append("u" + symbol)
            else:
                raise SyntaxError(f"expected an operand, got {symbol!r}")
        elif symbol == ")":
            while ops and ops[-1] != "(":
                _apply(ops.pop(), values)
            if not ops:
                raise SyntaxError("unmatched ')'")
            ops.pop()
        elif symbol in _BINARY:
            precedence = _PRECEDENCE[symbol]
            # ** is right-associative and binds tighter than everything else,
            # so it never reduces anything that is already on the stack.
            if symbol != "**":
                while ops and ops[-1] != "(" and _PRECEDENCE[ops[-1]] >= precedence:
                    _apply(ops.pop(), values)
            ops.append(symbol)
            expect_operand = True
        else:
            raise SyntaxError("expected an operator")

    if expect_operand:
        raise SyntaxError("unexpected end of expression")

    while ops:
        op = ops.pop()
        if op == "(":
            raise SyntaxError("unmatched '('")
        _apply(op, values)

    return values[0]
