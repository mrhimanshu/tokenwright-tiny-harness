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
    """Return (canonical code, rule) for a promo code that is valid on `day`."""
    if isinstance(code, str):
        wanted = code.strip().upper()
        for name, rule in config.DISCOUNTS.items():
            if name.upper() == wanted:
                if day > date.fromisoformat(rule["expires"]):  # valid through the expiry day
                    raise ValidationError(f"promo code {name!r} has expired")
                return name, rule
    raise ValidationError(f"unknown promo code {code!r}")


def discount_amount(subtotal, rule):
    """Money to take off `subtotal`, never more than the subtotal itself."""
    if rule["kind"] == "percent":
        off = subtotal.times_rate(Decimal(rule["value"]) / 100)
    else:
        off = Money.from_str(rule["value"])
    return min(off, subtotal)


def compute_totals(items, region, rule=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    subtotal is before the discount.
    """
    subtotal = total(i.amount for i in items)
    if rule is not None:
        discount = discount_amount(subtotal, rule)
        taxable = subtotal - discount
        tax = taxable.times_rate(tax_rate(region))  # same rounding as the receipt
        return subtotal, discount, tax, taxable + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, Money.zero(), tax, subtotal + tax
