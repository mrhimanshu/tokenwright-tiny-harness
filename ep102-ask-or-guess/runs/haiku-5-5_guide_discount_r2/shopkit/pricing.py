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

    `discount` is an order-level Money amount taken off the subtotal before tax,
    so tax is charged on the discounted amount. Without a discount the per-line
    tax calculation is unchanged.
    """
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    if discount is None or discount.cents == 0:
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * rate)
        tax = Money(int(tax_cents))
    else:
        tax = (subtotal - discount).times_rate(tax_rate(region))
    return subtotal, tax, subtotal - (discount or Money.zero()) + tax
