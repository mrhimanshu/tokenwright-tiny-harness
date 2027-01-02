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
    """Return (normalized code, promo settings) for a code that is valid at `now`."""
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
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
        return subtotal.times_rate(Decimal(promo["value"]) / 100)
    return min(Money.from_str(promo["value"]), subtotal)


def compute_totals(items, region, promo=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    subtotal is before the discount; tax is charged on the discounted amount.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if promo:
        discount = discount_amount(promo, subtotal)
        # Rounded once on the discounted amount, the same way the receipt does it.
        tax = (subtotal - discount).times_rate(rate)
    else:
        discount = Money.zero()
        tax = Money(sum(round(i.amount.cents * float(rate)) for i in items))
    return subtotal, discount, tax, subtotal - discount + tax
