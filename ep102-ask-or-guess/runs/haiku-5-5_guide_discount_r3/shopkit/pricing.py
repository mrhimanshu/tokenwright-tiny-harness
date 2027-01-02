from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region, line_discounts=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    line_discounts is one Money per item (see promo.line_discounts). Tax is charged on
    each line after its discount. With no discounts, the result matches the old behaviour.
    """
    rate = float(tax_rate(region))
    if line_discounts is None:
        line_discounts = [Money.zero() for _ in items]
    subtotal = total(i.amount for i in items)
    discount = total(line_discounts)
    tax_cents = 0
    for i, d in zip(items, line_discounts):
        tax_cents += round((i.amount - d).cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, discount, tax, subtotal - discount + tax
