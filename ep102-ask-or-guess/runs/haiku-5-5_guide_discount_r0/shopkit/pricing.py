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

    `discount` (Money, optional) comes off the merchandise before tax. It is spread across
    the lines in proportion to their amounts, so tax is charged on the discounted amount.
    The returned subtotal is the post-discount merchandise total.
    """
    rate = float(tax_rate(region))
    gross = total(i.amount for i in items)
    off = discount.cents if discount else 0
    if off < 0 or off > gross.cents:
        raise ValueError("discount must be between 0 and the order subtotal")

    # Allocate the discount to lines: floor share each, then hand out leftover cents in order.
    shares = [off * i.amount.cents // gross.cents if gross.cents else 0 for i in items]
    for k in range(off - sum(shares)):
        shares[k] += 1

    tax_cents = 0
    for i, share in zip(items, shares):
        tax_cents += round((i.amount.cents - share) * rate)
    subtotal = gross - Money(off)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
