"""Split restaurant bills. Money is Decimal, rounded to cents."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN

CENT = Decimal("0.01")


def to_cents(x):
    return Decimal(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def line_total(price, qty, tax_rate):
    """Price * qty plus tax, tax rounded once per line (half up)."""
    net = to_cents(price) * qty
    tax = net * Decimal(str(tax_rate))
    return net + to_cents(tax)


def bill_total(lines, tip_percent=0):
    """lines = [(price, qty, tax_rate)]. Tip is a percent of the pre-tax subtotal, rounded half up."""
    total = sum(line_total(p, q, t) for p, q, t in lines)
    subtotal = sum(to_cents(p) * q for p, q, _ in lines)
    tip = to_cents(subtotal * tip_percent / 100)
    return to_cents(total + tip)


def split_even(total, people):
    """Split total into `people` shares that differ by at most 1 cent and sum exactly to total.
    The extra cents go to the FIRST people in the list."""
    if people <= 0:
        raise ValueError("people must be positive")
    total = to_cents(total)
    base = (total / people).quantize(CENT, rounding=ROUND_DOWN)
    extra = int((total - base * people) / CENT)
    return [base + CENT if i < extra else base for i in range(people)]


def split_weighted(total, weights):
    """Split total by weights (e.g. what each person ordered). Shares sum exactly to total.
    Largest-remainder method: floor each share to the cent, then give the leftover cents
    one by one to the largest remainders (ties: earlier person first)."""
    total = to_cents(total)
    wsum = sum(weights)
    raw = [total * Decimal(str(w)) / Decimal(str(wsum)) for w in weights]
    floors = [r.quantize(CENT, rounding=ROUND_DOWN) for r in raw]
    left = int((total - sum(floors)) / CENT)
    order = sorted(range(len(raw)), key=lambda i: (-(raw[i] - floors[i]), i))
    for i in order[:left]:
        floors[i] += CENT
    return floors
