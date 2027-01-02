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


def promo_discount(code, gross, now):
    """Money off `gross` for promo `code`, valid on `now`'s business day (SHOP_TZ).

    Raises ValidationError for unknown or expired codes. Never discounts below zero.
    """
    entry = config.DISCOUNTS.get(code)
    if entry is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(entry["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if entry["kind"] == "percent":
        off = gross.times_rate(Decimal(entry["value"]) / 100)
    elif entry["kind"] == "fixed":
        off = Money.from_str(entry["value"])
    else:
        raise ValidationError(f"promo code {code!r} is misconfigured")
    return min(off, gross)


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    `discount` (Money off the items' sum) comes off before tax. Without a discount,
    tax is summed per line exactly as before.
    """
    gross = total(i.amount for i in items)
    if discount is None or discount.cents == 0:
        rate = float(tax_rate(region))
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * rate)
        tax = Money(int(tax_cents))
        subtotal = gross
    else:
        subtotal = gross - discount
        tax = subtotal.times_rate(tax_rate(region))
    return subtotal, tax, subtotal + tax
