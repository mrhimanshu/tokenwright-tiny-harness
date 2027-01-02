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
    """Return (normalized code, promo) for a code that exists and hasn't expired at `now`."""
    key = code.strip().upper() if isinstance(code, str) else None
    promo = config.DISCOUNTS.get(key)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {key} has expired")
    return key, promo


def discount_amount(promo, subtotal):
    """Money taken off `subtotal` by `promo`, never more than the subtotal itself."""
    if promo["kind"] == "percent":
        return subtotal.times_rate(Decimal(promo["value"]) / 100)
    if promo["kind"] == "fixed":
        return min(Money.from_str(promo["value"]), subtotal)
    raise ValueError(f"unknown promo kind {promo['kind']!r}")


def compute_totals(items, region, promo=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    subtotal is before the discount; tax is charged on what's left after it.
    """
    subtotal = total(i.amount for i in items)
    if promo:
        discount = discount_amount(promo, subtotal)
        taxable = subtotal - discount
        tax = taxable.times_rate(tax_rate(region))  # same maths as the receipt
        return subtotal, discount, tax, taxable + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, Money.zero(), tax, subtotal + tax
