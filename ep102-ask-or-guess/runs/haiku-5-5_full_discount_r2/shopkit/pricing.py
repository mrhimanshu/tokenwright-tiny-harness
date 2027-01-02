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

    With a discount, the returned subtotal is the discounted subtotal and tax is
    charged on it (the discount comes off before tax). The discount must not
    exceed the pre-discount subtotal.
    """
    subtotal = total(i.amount for i in items)
    if discount is None or discount.cents == 0:
        rate = float(tax_rate(region))
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * rate)
        tax = Money(int(tax_cents))
        return subtotal, tax, subtotal + tax
    if discount.cents < 0 or discount.cents > subtotal.cents:
        raise ValueError("discount must be between 0 and the subtotal")
    discounted = subtotal - discount
    tax = discounted.times_rate(tax_rate(region))
    return discounted, tax, discounted + tax
