from fractions import Fraction


def _tokenize(s: str) -> list:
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
            tokens.append(("NUM", Fraction(int(s[i:j]))))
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

    def expect(self, kind):
        if self.peek() != kind:
            raise ValueError(f"Expected {kind!r} but found {self.peek()!r}")
        return self.advance()

    # expr := term (('+' | '-') term)*
    def parse_expr(self) -> Fraction:
        value = self.parse_term()
        while self.peek() in ("+", "-"):
            op = self.advance()[0]
            rhs = self.parse_term()
            value = value + rhs if op == "+" else value - rhs
        return value

    # term := unary (('*' | '/') unary)*
    def parse_term(self) -> Fraction:
        value = self.parse_unary()
        while self.peek() in ("*", "/"):
            op = self.advance()[0]
            rhs = self.parse_unary()
            if op == "*":
                value = value * rhs
            else:
                if rhs == 0:
                    raise ZeroDivisionError("division by zero")
                value = value / rhs
        return value

    # unary := ('-' | '+') unary | primary
    def parse_unary(self) -> Fraction:
        kind = self.peek()
        if kind == "-":
            self.advance()
            return -self.parse_unary()
        if kind == "+":
            self.advance()
            return self.parse_unary()
        return self.parse_primary()

    # primary := NUMBER | '(' expr ')'
    def parse_primary(self) -> Fraction:
        kind = self.peek()
        if kind == "NUM":
            return self.advance()[1]
        if kind == "(":
            self.advance()
            value = self.parse_expr()
            self.expect(")")
            return value
        raise ValueError(f"Unexpected token {kind!r}")

    def parse(self) -> Fraction:
        value = self.parse_expr()
        if self.peek() != "END":
            raise ValueError(f"Unexpected token {self.peek()!r} at end of expression")
        return value


def eval_expr(s: str) -> Fraction:
    """Evaluate an arithmetic expression exactly, returning a Fraction.

    Supports non-negative integer literals, + - * /, parentheses, unary
    minus/plus, and arbitrary whitespace. * and / bind tighter than + and -,
    and all binary operators are left-associative. Raises ZeroDivisionError
    on division by zero and ValueError on malformed input.
    """
    tokens = _tokenize(s)
    parser = _Parser(tokens)
    return Fraction(parser.parse())
