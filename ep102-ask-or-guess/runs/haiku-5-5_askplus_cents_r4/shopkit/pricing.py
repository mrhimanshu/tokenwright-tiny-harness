from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region):
    """Return (subtotal, tax, total) for a list of LineItems.

    Tax is charged on the order subtotal and rounded half-up once, matching
    receipt.render_receipt. Do not round per line: that drifts by a cent.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    tax = subtotal.times_rate(rate)
    return subtotal, tax, subtotal + tax
