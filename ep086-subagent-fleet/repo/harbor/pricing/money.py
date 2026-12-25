def to_cents(amount_str):
    """'12.34' -> 1234"""
    whole, _, frac = amount_str.partition(".")
    frac = (frac + "00")[:2]
    return int(whole) * 100 + int(frac)


def apply_margin(cents, margin_bp):
    """Add a margin given in basis points, rounding half up."""
    return (cents * (10000 + margin_bp) + 5000) // 10000


def split_evenly(cents, parts):
    """Split cents into `parts` integers that add up exactly; larger shares first."""
    base, extra = divmod(cents, parts)
    return [base + 1 if i < extra else base for i in range(parts)]
