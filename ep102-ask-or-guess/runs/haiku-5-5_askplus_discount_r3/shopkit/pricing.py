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

    `discount` (Money) comes off the merchandise before tax. It is clamped to the
    gross amount, so the returned subtotal is never negative. The returned subtotal
    is the discounted one. Each line is taxed on its share of the discount, so with
    no discount the result is the same as before.
    """
    rate = float(tax_rate(region))
    gross = total(i.amount for i in items)
    discount = discount or Money.zero()
    if discount > gross:
        discount = gross
    subtotal = gross - discount
    tax_cents = 0
    allocated = 0
    last = len(items) - 1
    for idx, i in enumerate(items):
        if idx == last:
            share = discount.cents - allocated  # last line takes the rounding remainder
        elif gross.cents:
            # integer round-half-up of discount * line / gross
            share = (discount.cents * i.amount.cents * 2 + gross.cents) // (2 * gross.cents)
        else:
            share = 0
        allocated += share
        tax_cents += round((i.amount.cents - share) * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
