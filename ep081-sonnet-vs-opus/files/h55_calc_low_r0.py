"""Integer expression evaluator that mirrors Python 3 integer semantics.

Grammar (same precedence and associativity as Python):

    arith   := term (('+' | '-') term)*
    term    := factor (('*' | '//' | '%') factor)*
    factor  := ('+' | '-') factor | power
    power   := primary ['**' factor]
    primary := INT | '(' arith ')'

The right operand of '**' is a factor, so it may begin with unary
operators, and '**' binds tighter than a unary operator on its left
(-2**2 == -4) while being right-associative (2**3**2 == 512).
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
            tokens.append(("NUM", int(expr[i:j])))
            i = j
        elif expr.startswith("**", i):
            tokens.append(("OP", "**"))
            i += 2
        elif expr.startswith("//", i):
            tokens.append(("OP", "//"))
            i += 2
        elif c in "+-*%":
            tokens.append(("OP", c))
            i += 1
        elif c in "()":
            tokens.append((c, c))
            i += 1
        else:
            raise ValueError(f"invalid character {c!r} in expression")
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return (None, None)

    def advance(self):
        tok = self.peek()
        self.pos += 1
        return tok

    def is_op(self, *ops):
        kind, val = self.peek()
        return kind == "OP" and val in ops

    def parse(self):
        if not self.tokens:
            raise ValueError("empty expression")
        value = self.parse_arith()
        if self.pos != len(self.tokens):
            raise ValueError("unexpected trailing tokens")
        return value

    def parse_arith(self):
        value = self.parse_term()
        while self.is_op("+", "-"):
            _, op = self.advance()
            rhs = self.parse_term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def parse_term(self):
        value = self.parse_factor()
        while self.is_op("*", "//", "%"):
            _, op = self.advance()
            rhs = self.parse_factor()
            if op == "*":
                value = value * rhs
            elif op == "//":
                value = value // rhs
            else:
                value = value % rhs
        return value

    def parse_factor(self):
        if self.is_op("+"):
            self.advance()
            return +self.parse_factor()
        if self.is_op("-"):
            self.advance()
            return -self.parse_factor()
        return self.parse_power()

    def parse_power(self):
        base = self.parse_primary()
        if self.is_op("**"):
            self.advance()
            exponent = self.parse_factor()
            return base ** exponent
        return base

    def parse_primary(self):
        kind, val = self.peek()
        if kind == "NUM":
            self.advance()
            return val
        if kind == "(":
            self.advance()
            value = self.parse_arith()
            if self.peek()[0] != ")":
                raise ValueError("expected ')'")
            self.advance()
            return value
        raise ValueError("unexpected token or end of expression")


def calc(expr: str) -> int:
    """Evaluate an integer expression exactly as Python 3 would."""
    tokens = _tokenize(expr)
    return _Parser(tokens).parse()
