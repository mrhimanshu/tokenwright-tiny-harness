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
    """Return (canonical code, amount off) for a promo code used at `now`.

    Codes ignore case and surrounding spaces. A code works through the end of its
    expiry date on the shop's clock. The amount never exceeds the subtotal.
    """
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
        raise ValueError(f"promo code {key!r} has unknown kind {promo['kind']!r}")
    return key, min(amount, subtotal)


def compute_totals(items, region, discount=Money.zero()):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before the discount; tax and total are after it.
    """
    subtotal = total(i.amount for i in items)
    if discount.cents:
        # Tax the discounted amount, rounded once, as the receipt does.
        taxable = subtotal - discount
        tax = taxable.times_rate(tax_rate(region))
        return subtotal, tax, taxable + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
