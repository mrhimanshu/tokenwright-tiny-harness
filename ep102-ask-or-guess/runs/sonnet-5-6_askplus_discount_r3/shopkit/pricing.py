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
    """Return (canonical code, promo) for a customer-typed code that is valid at `now`."""
    key = code.strip().upper()
    promo = config.DISCOUNTS.get(key)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if date.fromisoformat(promo["expires"]) < today:
        raise ValidationError(f"promo code {key} has expired")
    return key, promo


def discount_amount(promo, subtotal):
    """Money taken off `subtotal`, never more than the subtotal itself."""
    if promo["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    else:
        amount = Money.from_str(promo["value"])
    return min(amount, subtotal)


def compute_totals(items, region, promo=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    subtotal is before the discount; tax is charged on what's left after it,
    rounded once (the same maths as the receipt).
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    discount = discount_amount(promo, subtotal) if promo else Money.zero()
    taxable = subtotal - discount
    tax = taxable.times_rate(rate)
    return subtotal, discount, tax, taxable + tax
