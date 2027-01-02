from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def allocate_discount(items, discount):
    """Split an order-level discount across line items in cents, summing exactly to `discount`.

    Each line gets the floor of its proportional share; the leftover cents go one each to
    the lines with the largest fractional remainders.
    """
    subtotal = total(i.amount for i in items).cents
    if subtotal == 0:
        return [0 for _ in items]
    exact = [discount.cents * i.amount.cents / subtotal for i in items]
    shares = [int(x) for x in exact]
    leftover = discount.cents - sum(shares)
    by_fraction = sorted(range(len(items)), key=lambda k: exact[k] - shares[k], reverse=True)
    for k in by_fraction[:leftover]:
        shares[k] += 1
    return shares


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    `subtotal` is before any discount. A promo `discount` is taken off before tax, so tax
    is charged on the discounted price, and total = subtotal - discount + tax.
    """
    discount = discount or Money.zero()
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    if not 0 <= discount.cents <= subtotal.cents:
        raise ValueError("discount must be between zero and the subtotal")
    shares = allocate_discount(items, discount)
    tax_cents = 0
    for i, share in zip(items, shares):
        net_cents = i.amount.cents - share
        tax_cents += round(net_cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal - discount + tax
