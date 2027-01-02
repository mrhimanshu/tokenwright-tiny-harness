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
    subtotal = total(i.amount for i in items)
    # Tax the subtotal and round once, as the receipt does; rounding per line drifts by a cent.
    tax = subtotal.times_rate(tax_rate(region))
    return subtotal, tax, subtotal + tax
