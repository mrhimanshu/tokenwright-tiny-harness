"""Integer expression evaluator with Python 3 semantics.

The expression is tokenized, parsed by a recursive-descent parser that mirrors
Python's grammar (expr / term / factor / power / primary), and only then
evaluated. Parsing completes before evaluation so that malformed input is
reported as a syntax error before any ZeroDivisionError, as Python does.
"""


def _tokenize(expr: str):
    tokens = []
    i = 0
    n = len(expr)
    while i < n:
        c = expr[i]
        if c.isspace():
            i += 1
        elif c.isdigit() and c in "0123456789":
            j = i
            while j < n and expr[j] in "0123456789":
                j += 1
            tokens.append(("num", int(expr[i:j])))
            i = j
        elif c == "*":
            if i + 1 < n and expr[i + 1] == "*":
                tokens.append(("op", "**"))
                i += 2
            else:
                tokens.append(("op", "*"))
                i += 1
        elif c == "/":
            if i + 1 < n and expr[i + 1] == "/":
                tokens.append(("op", "//"))
                i += 2
            else:
                raise SyntaxError("invalid token '/'")
        elif c in "+-%":
            tokens.append(("op", c))
            i += 1
        elif c == "(":
            tokens.append(("lp", c))
            i += 1
        elif c == ")":
            tokens.append(("rp", c))
            i += 1
        else:
            raise SyntaxError(f"invalid character {c!r}")
    tokens.append(("end", None))
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def is_op(self, *ops):
        kind, value = self.peek()
        return kind == "op" and value in ops

    # expr: term (('+' | '-') term)*
    def parse_expr(self):
        left = self.parse_term()
        while self.is_op("+", "-"):
            op = self.advance()[1]
            right = self.parse_term()
            left = ("bin", op, left, right)
        return left

    # term: factor (('*' | '//' | '%') factor)*
    def parse_term(self):
        left = self.parse_factor()
        while self.is_op("*", "//", "%"):
            op = self.advance()[1]
            right = self.parse_factor()
            left = ("bin", op, left, right)
        return left

    # factor: ('+' | '-') factor | power
    def parse_factor(self):
        if self.is_op("+", "-"):
            op = self.advance()[1]
            operand = self.parse_factor()
            return ("neg" if op == "-" else "pos", operand)
        return self.parse_power()

    # power: primary ['**' factor]   (right operand may carry unary ops)
    def parse_power(self):
        base = self.parse_primary()
        if self.is_op("**"):
            self.advance()
            exp = self.parse_factor()
            return ("bin", "**", base, exp)
        return base

    # primary: NUMBER | '(' expr ')'
    def parse_primary(self):
        kind, value = self.peek()
        if kind == "num":
            self.advance()
            return ("num", value)
        if kind == "lp":
            self.advance()
            inner = self.parse_expr()
            if self.peek()[0] != "rp":
                raise SyntaxError("expected ')'")
            self.advance()
            return inner
        raise SyntaxError(f"unexpected token {value!r}")


def _evaluate(node) -> int:
    kind = node[0]
    if kind == "num":
        return node[1]
    if kind == "neg":
        return -_evaluate(node[1])
    if kind == "pos":
        return +_evaluate(node[1])
    # binary
    _, op, left, right = node
    a = _evaluate(left)
    b = _evaluate(right)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "//":
        return a // b
    if op == "%":
        return a % b
    if op == "**":
        return a ** b
    raise SyntaxError(f"unknown operator {op!r}")


def calc(expr: str) -> int:
    tokens = _tokenize(expr)
    parser = _Parser(tokens)
    tree = parser.parse_expr()
    if parser.peek()[0] != "end":
        raise SyntaxError("unexpected trailing input")
    return _evaluate(tree)
