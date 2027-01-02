"""Money is stored as integer cents. Never use floats for money."""
from decimal import Decimal, ROUND_HALF_UP
from functools import total_ordering


@total_ordering
class Money:
    __slots__ = ("cents",)

    def __init__(self, cents=0):
        if not isinstance(cents, int):
            raise TypeError("Money takes integer cents")
        self.cents = cents

    @classmethod
    def from_str(cls, s):
        d = Decimal(str(s)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return cls(int(d * 100))

    @classmethod
    def zero(cls):
        return cls(0)

    def times_rate(self, rate):
        """Multiply by a Decimal rate (tax, discount) and round half-up to the cent."""
        d = (Decimal(self.cents) * Decimal(rate)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return Money(int(d))

    def __add__(self, other):
        return Money(self.cents + other.cents)

    def __sub__(self, other):
        return Money(self.cents - other.cents)

    def __mul__(self, n):
        if not isinstance(n, int):
            raise TypeError("use times_rate() for non-integer factors")
        return Money(self.cents * n)

    __rmul__ = __mul__

    def __neg__(self):
        return Money(-self.cents)

    def __eq__(self, other):
        return isinstance(other, Money) and self.cents == other.cents

    def __lt__(self, other):
        return self.cents < other.cents

    def __hash__(self):
        return hash(self.cents)

    def plain(self):
        sign = "-" if self.cents < 0 else ""
        c = abs(self.cents)
        return f"{sign}{c // 100}.{c % 100:02d}"

    def __str__(self):
        return "$" + self.plain()

    def __repr__(self):
        return f"Money({self.plain()})"


def total(amounts):
    t = Money.zero()
    for a in amounts:
        t = t + a
    return t
