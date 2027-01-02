from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region):
    """Return (subtotal, tax, total) for a list of LineItems."""
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    tax = subtotal.times_rate(rate)  # same maths as the receipt: once, on the subtotal, half-up
    return subtotal, tax, subtotal + tax
