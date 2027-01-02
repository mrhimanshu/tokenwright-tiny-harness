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

    discount is an optional Money taken off the subtotal before tax. When a
    discount is given, the returned subtotal is the discounted amount and tax
    is charged on it.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if discount is not None and discount.cents:
        subtotal = subtotal - discount
        tax = subtotal.times_rate(rate)
        return subtotal, tax, subtotal + tax
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * float(rate))
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
