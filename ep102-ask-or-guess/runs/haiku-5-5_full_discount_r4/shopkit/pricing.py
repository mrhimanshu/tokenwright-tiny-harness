from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    If `discount` (a Money) is given, it comes off the subtotal before tax, the
    discounted subtotal never goes below zero, and tax is charged on what's left.
    The returned subtotal is then the discounted subtotal.
    """
    if discount is None:
        rate = float(tax_rate(region))
        subtotal = total(i.amount for i in items)
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * rate)
        tax = Money(int(tax_cents))
        return subtotal, tax, subtotal + tax

    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    discounted = subtotal - min(discount, subtotal)
    tax = discounted.times_rate(Decimal(rate))
    return discounted, tax, discounted + tax
