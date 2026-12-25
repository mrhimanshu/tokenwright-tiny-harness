import math
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction


def split_bill(total: int, people: list[str], weights: dict | None = None,
               tip_percent: float = 0) -> dict:
    """Split a bill (in pence) among people, including a tip.

    The tip is tip_percent % of total, rounded half up to the penny and added
    on. Shares are proportional to weights (default 1 each; people missing
    from weights get 1). The returned shares sum exactly to total + tip.
    Leftover pennies go one at a time to the largest weights first, with ties
    broken by order in `people`.
    """
    if total < 0:
        raise ValueError("total must be non-negative")
    if tip_percent < 0:
        raise ValueError("tip_percent must be non-negative")
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")

    if weights is None:
        weights = {}
    unknown = set(weights) - set(people)
    if unknown:
        raise ValueError(f"weights given for unknown people: {sorted(unknown)!r}")

    w = {}
    for name in people:
        raw = weights.get(name, 1)
        if raw < 0:
            raise ValueError(f"weight for {name!r} must be non-negative")
        w[name] = Fraction(str(raw))

    total_weight = sum(w.values(), Fraction(0))
    if total_weight == 0:
        raise ValueError("at least one weight must be positive")

    tip = int((Decimal(total) * Decimal(str(tip_percent)) / Decimal(100))
              .quantize(Decimal(1), rounding=ROUND_HALF_UP))
    grand = total + tip

    exact = {name: Fraction(grand) * w[name] / total_weight for name in people}
    result = {name: math.floor(exact[name]) for name in people}
    leftover = grand - sum(result.values())

    # Largest weight first; ties keep their order in `people`.
    order = sorted(range(len(people)), key=lambda i: (-w[people[i]], i))
    for i in range(leftover):
        result[people[order[i]]] += 1

    return result
