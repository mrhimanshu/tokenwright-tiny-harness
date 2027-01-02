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


def promo_discount(code, subtotal, now):
    """Return (canonical code, Money off) for a promo code used at `now` (aware datetime).

    Codes are case-insensitive and valid through the end of their expiry date on the
    shop's clock. Unknown or expired codes raise ValidationError. The discount never
    exceeds the subtotal.
    """
    key = code.strip().upper() if isinstance(code, str) else None
    promo = config.DISCOUNTS.get(key)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")
    if promo["kind"] == "percent":
        off = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        off = Money.from_str(promo["value"])
    else:
        raise ValueError(f"promo code {key!r} has unknown kind {promo['kind']!r}")
    return key, min(off, subtotal)


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before any discount. A discount (Money) comes off before tax.
    """
    subtotal = total(i.amount for i in items)
    if discount is not None:
        taxable = subtotal - discount
        tax = taxable.times_rate(tax_rate(region))  # rounded once, like the receipt
        return subtotal, tax, taxable + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
