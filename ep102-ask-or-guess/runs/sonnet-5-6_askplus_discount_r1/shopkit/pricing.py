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


def find_promo(code, now):
    """Return (canonical code, promo) for a customer-typed code, valid at `now`.

    A code works through the end of its expiry date on the shop's clock.
    """
    if not isinstance(code, str):
        raise ValidationError(f"unknown promo code {code!r}")
    key = code.strip().upper()
    promo = config.DISCOUNTS.get(key)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {key} has expired")
    return key, promo


def discount_amount(promo, subtotal):
    """Money taken off `subtotal`, never more than the subtotal itself."""
    if promo["kind"] == "percent":
        off = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        off = Money.from_str(promo["value"])
    else:
        raise ValueError(f"unknown promo kind {promo['kind']!r}")
    return min(off, subtotal)


def compute_totals(items, region, promo=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    Subtotal is before the discount. Tax is on the discounted subtotal, rounded once
    (the same maths as the receipt).
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    discount = discount_amount(promo, subtotal) if promo else Money.zero()
    taxable = subtotal - discount
    tax = taxable.times_rate(rate)
    return subtotal, discount, tax, taxable + tax
