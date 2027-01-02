from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region, discounts=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is the pre-discount amount. discounts is an optional per-item list of Money
    taken off each line; tax is charged on the discounted line amounts.
    """
    rate = float(tax_rate(region))
    if discounts is None:
        discounts = [Money.zero() for _ in items]
    subtotal = total(i.amount for i in items)
    discount = total(discounts)
    tax_cents = 0
    for i, d in zip(items, discounts):
        tax_cents += round((i.amount.cents - d.cents) * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal - discount + tax
