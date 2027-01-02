from .errors import ValidationError
from . import config
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region):
    """Return (subtotal, tax, total) for a list of LineItems.

    Tax is computed once on the subtotal, rounded half-up to the cent. This must
    match shopkit.receipt so the charged total equals the receipt total.
    """
    subtotal = total(i.amount for i in items)
    tax = subtotal.times_rate(tax_rate(region))
    return subtotal, tax, subtotal + tax
