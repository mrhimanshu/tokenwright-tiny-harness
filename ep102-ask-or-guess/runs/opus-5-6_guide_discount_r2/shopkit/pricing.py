from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region):
    """Return (subtotal, tax, total) for a list of LineItems."""
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax


def normalize_code(code):
    """Customers type codes by hand, so ignore case and surrounding spaces."""
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
    return code.strip().upper()


def promo_discount(code, subtotal, now):
    """Return the Money that a normalized promo code takes off subtotal.

    Codes work through the end of their expiry date on the shop's clock.
    The discount never exceeds the subtotal.
    """
    promo = config.DISCOUNTS.get(code)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    if now.astimezone(ZoneInfo(config.SHOP_TZ)).date() > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if promo["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        discount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"promo code {code!r} has unsupported kind {promo['kind']!r}")
    return min(discount, subtotal)


def compute_discounted_totals(subtotal, discount, region):
    """Return (tax, total), taxing the discounted subtotal with the receipt's rounding."""
    taxable = subtotal - discount
    tax = taxable.times_rate(tax_rate(region))
    return tax, taxable + tax
