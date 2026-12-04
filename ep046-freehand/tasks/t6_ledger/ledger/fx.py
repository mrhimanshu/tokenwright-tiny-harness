from decimal import Decimal, ROUND_HALF_UP

RATES = {"GBP": Decimal("1"), "EUR": Decimal("0.85"), "USD": Decimal("0.79"), "JPY": Decimal("0.0052")}


def to_gbp(amount, currency):
    """Convert to GBP, rounded half-up to whole pence. Returns Decimal."""
    rate = RATES[currency]
    return (Decimal(amount) * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
