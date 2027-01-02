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
    """Return (canonical code, promo) or raise ValidationError if unknown or expired.

    Codes are case-insensitive and stay valid through the end of their expiry date
    on the shop's clock (config.SHOP_TZ).
    """
    key = code.strip().upper() if isinstance(code, str) else None
    promo = config.DISCOUNTS.get(key)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")
    return key, promo


def discount_amount(promo, subtotal):
    """Money off the subtotal, never more than the subtotal itself."""
    if promo["kind"] == "percent":
        off = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        off = Money.from_str(promo["value"])
    else:
        raise ValueError(f"bad promo kind in config: {promo['kind']!r}")
    return min(off, subtotal)


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before the discount; tax and total are after it.
    """
    subtotal = total(i.amount for i in items)
    if discount is not None:
        # Same maths as the receipt: tax what the customer pays, rounded once.
        taxable = subtotal - discount
        tax = taxable.times_rate(tax_rate(region))
        return subtotal, tax, taxable + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
