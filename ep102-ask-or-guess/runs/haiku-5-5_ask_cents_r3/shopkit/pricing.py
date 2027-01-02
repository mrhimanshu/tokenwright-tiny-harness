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

    Tax is computed once on the order subtotal, rounded half-up to the cent,
    exactly as render_receipt() does, so the charged total matches the receipt.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    tax = subtotal.times_rate(Decimal(rate))
    return subtotal, tax, subtotal + tax
