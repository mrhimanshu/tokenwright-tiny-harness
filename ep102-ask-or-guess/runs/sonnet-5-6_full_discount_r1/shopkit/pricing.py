from datetime import date
from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def find_discount(code, day):
    """Return (name, rule) for a promo code that is still valid on `day` (a date)."""
    if isinstance(code, str):
        wanted = code.strip().upper()
        for name, rule in config.DISCOUNTS.items():
            if name.upper() == wanted:
                # the code still works on its expiry date
                if day > date.fromisoformat(rule["expires"]):
                    raise ValidationError(f"promo code {name} has expired")
                return name, rule
    raise ValidationError(f"unknown promo code {code!r}")


def discount_amount(rule, subtotal):
    """Money taken off `subtotal`, never more than the subtotal itself."""
    if rule["kind"] == "percent":
        off = subtotal.times_rate(Decimal(rule["value"]) / 100)
    elif rule["kind"] == "fixed":
        off = Money.from_str(rule["value"])
    else:
        raise ValueError(f"bad discount kind {rule['kind']!r}")
    return min(off, subtotal)


def compute_totals(items, region, rule=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before any discount; tax and total are after it.
    """
    subtotal = total(i.amount for i in items)
    if rule is not None:
        taxable = subtotal - discount_amount(rule, subtotal)
        tax = taxable.times_rate(tax_rate(region))  # same maths as the receipt
        return subtotal, tax, taxable + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
