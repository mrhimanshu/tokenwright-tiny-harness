from . import config
from .errors import ValidationError
from .money import total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total). Tax is charged on the subtotal and rounded half-up once (same as the receipt)."""
    subtotal = total(i.amount for i in items)
    tax = subtotal.times_rate(tax_rate(region))
    return subtotal, tax, subtotal + tax
