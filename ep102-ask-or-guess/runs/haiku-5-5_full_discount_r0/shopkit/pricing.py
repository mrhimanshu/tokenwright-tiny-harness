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

    discount: optional Money taken off the subtotal *before* tax. It can never
    take the subtotal below zero. With a discount, the returned subtotal is the
    discounted one and tax is charged on it.
    """
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    if discount is None:
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * rate)
        tax = Money(int(tax_cents))
        return subtotal, tax, subtotal + tax
    taxable = max(subtotal - discount, Money.zero())
    tax = taxable.times_rate(tax_rate(region))
    return taxable, tax, taxable + tax


def discount_amount(subtotal, spec):
    """Money off `subtotal` for a config.DISCOUNTS entry (capped at the subtotal)."""
    if spec["kind"] == "percent":
        off = subtotal.times_rate(Decimal(spec["value"]) / Decimal(100))
    elif spec["kind"] == "fixed":
        off = Money.from_str(spec["value"])
    else:
        raise ValueError(f"unknown discount kind {spec['kind']!r}")
    return min(off, subtotal)
