"""Integer expression evaluator with Python 3 semantics (no eval/ast)."""

import operator
import re

_TOKEN = re.compile(r" *(?:([0-9]+)|(\*\*|//|[-+*%()]))")

_BINARY = {
    "+": (1, operator.add),
    "-": (1, operator.sub),
    "*": (2, operator.mul),
    "//": (2, operator.floordiv),
    "%": (2, operator.mod),
    "**": (4, operator.pow),
}

# Unary operators bind tighter than * // % but looser than ** on their left.
_UNARY = {
    "+": (3, operator.pos),
    "-": (3, operator.neg),
}


def calc(expr: str) -> int:
    """Evaluate an integer expression exactly as Python 3 would.

    Raises ZeroDivisionError for division or modulo by zero,
    and SyntaxError for malformed input.
    """
    values: list[int] = []
    # Entries are (precedence, arity, function); None marks an open parenthesis.
    ops: list = []
    expect_operand = True

    def reduce_top() -> None:
        _, arity, func = ops.pop()
        if arity == 1:
            values[-1] = func(values[-1])
        else:
            right = values.pop()
            values[-1] = func(values[-1], right)

    pos = 0
    end = len(expr.rstrip(" "))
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
                ops.append(None)
            elif symbol in _UNARY:
                # A prefix operator never forces earlier operators to reduce.
                precedence, func = _UNARY[symbol]
                ops.append((precedence, 1, func))
            else:
                raise SyntaxError(f"expected an operand, got {symbol!r}")
        elif symbol == ")":
            while ops and ops[-1] is not None:
                reduce_top()
            if not ops:
                raise SyntaxError("unmatched ')'")
            ops.pop()
        elif symbol in _BINARY:
            precedence, func = _BINARY[symbol]
            right_assoc = symbol == "**"
            while ops and ops[-1] is not None and (
                ops[-1][0] > precedence
                or (ops[-1][0] == precedence and not right_assoc)
            ):
                reduce_top()
            ops.append((precedence, 2, func))
            expect_operand = True
        else:
            raise SyntaxError("expected an operator")

    if expect_operand:
        raise SyntaxError("unexpected end of expression")
    while ops:
        if ops[-1] is None:
            raise SyntaxError("unmatched '('")
        reduce_top()
    return values[0]
