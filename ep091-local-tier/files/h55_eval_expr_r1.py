from fractions import Fraction


def _tokenize(s: str):
    tokens = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
        elif c.isdigit():
            j = i
            while j < n and s[j].isdigit():
                j += 1
            tokens.append(("NUM", int(s[i:j])))
            i = j
        elif c in "+-*/()":
            tokens.append((c, c))
            i += 1
        else:
            raise ValueError(f"Invalid character {c!r} at position {i}")
    tokens.append(("END", None))
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos][0]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse(self) -> Fraction:
        value = self.expr()
        if self.peek() != "END":
            raise ValueError("Unexpected token after expression")
        return value

    def expr(self) -> Fraction:
        value = self.term()
        while self.peek() in ("+", "-"):
            op = self.advance()[0]
            rhs = self.term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def term(self) -> Fraction:
        value = self.unary()
        while self.peek() in ("*", "/"):
            op = self.advance()[0]
            rhs = self.unary()
            if op == "*":
                value = value * rhs
            else:
                if rhs == 0:
                    raise ZeroDivisionError("division by zero")
                value = value / rhs
        return value

    def unary(self) -> Fraction:
        if self.peek() == "-":
            self.advance()
            return -self.unary()
        if self.peek() == "+":
            self.advance()
            return self.unary()
        return self.primary()

    def primary(self) -> Fraction:
        kind = self.peek()
        if kind == "NUM":
            _, val = self.advance()
            return Fraction(val)
        if kind == "(":
            self.advance()
            value = self.expr()
            if self.peek() != ")":
                raise ValueError("Expected ')'")
            self.advance()
            return value
        raise ValueError("Unexpected token in expression")


def eval_expr(s: str) -> Fraction:
    """Evaluate an arithmetic expression exactly, returning a Fraction.

    Supports non-negative integer literals, + - * /, parentheses,
    unary minus/plus, and arbitrary whitespace. Raises ZeroDivisionError
    on division by zero and ValueError on malformed input.
    """
    tokens = _tokenize(s)
    return _Parser(tokens).parse()
