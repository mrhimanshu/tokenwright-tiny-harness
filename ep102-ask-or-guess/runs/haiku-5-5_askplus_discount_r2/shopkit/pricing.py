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

    subtotal is before discount. discount (a Money, already capped to the subtotal)
    comes off before tax, so tax is charged on subtotal - discount.
    total = subtotal - discount + tax.
    """
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    if discount is None or discount.cents == 0:
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * rate)
        tax = Money(int(tax_cents))
        return subtotal, tax, subtotal + tax
    taxable = subtotal - discount
    tax = Money(int(round(taxable.cents * rate)))
    return subtotal, tax, taxable + tax
