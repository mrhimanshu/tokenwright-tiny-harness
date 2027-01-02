from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def _allocate(discount, amounts):
    """Split `discount` across line amounts in proportion to each amount.

    Each share is rounded down to the cent and the last line takes the remainder,
    so the shares always add up to exactly `discount`.
    """
    all_cents = sum(a.cents for a in amounts)
    if not amounts or discount.cents == 0 or all_cents == 0:
        return [Money.zero() for _ in amounts]
    shares = []
    remaining = discount.cents
    for a in amounts[:-1]:
        s = discount.cents * a.cents // all_cents
        shares.append(Money(s))
        remaining -= s
    shares.append(Money(remaining))
    return shares


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before discount. The discount comes off before tax, and
    total = subtotal - discount + tax.
    """
    discount = discount or Money.zero()
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    shares = _allocate(discount, [i.amount for i in items])
    tax_cents = 0
    for i, share in zip(items, shares):
        tax_cents += round((i.amount.cents - share.cents) * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal - discount + tax
