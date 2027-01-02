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


def find_discount(code, subtotal, now):
    """Return (normalised code, amount off) for a promo code used at `now` (aware datetime).

    A code is valid through the end of its expiry date on the shop's clock.
    """
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
    key = code.strip().upper()
    promo = config.DISCOUNTS.get(key)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")
    if promo["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        amount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"bad discount kind {promo['kind']!r} for {key}")
    return key, min(amount, subtotal)  # never below zero


def compute_totals(items, region):
    """Return (subtotal, tax, total) for a list of LineItems."""
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
