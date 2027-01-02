from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ShopError, ValidationError
from .money import Money, total


def find_discount(code, now):
    """Return (normalised code, config entry), or raise ValidationError if unknown or expired.

    A code works through the end of its expiry date on the shop's clock.
    """
    key = code.strip().upper() if isinstance(code, str) else None
    promo = config.DISCOUNTS.get(key)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    if now.astimezone(ZoneInfo(config.SHOP_TZ)).date() > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")
    return key, promo


def discount_amount(promo, subtotal):
    """Money off the pre-tax subtotal, never more than the subtotal itself."""
    if promo["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        amount = Money.from_str(promo["value"])
    else:
        raise ShopError(f"unsupported discount kind {promo['kind']!r}")
    return min(amount, subtotal)


def compute_discounted_totals(items, region, promo):
    """Return (subtotal, discount, tax, total); subtotal is before the discount.

    Tax is charged on the discounted subtotal and rounded once, as on the receipt.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    discount = discount_amount(promo, subtotal)
    taxable = subtotal - discount
    tax = taxable.times_rate(rate)
    return subtotal, discount, tax, taxable + tax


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
