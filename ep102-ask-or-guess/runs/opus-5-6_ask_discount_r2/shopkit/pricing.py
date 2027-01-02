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


def compute_totals(items, region):
    """Return (subtotal, tax, total) for a list of LineItems."""
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax


def compute_discount(code, subtotal, now):
    """Return the Money that promo `code` takes off `subtotal` for an order placed at `now`.

    A code is valid through the end of its expiry date on the shop's clock.
    """
    promo = config.DISCOUNTS.get(code)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    if date.fromisoformat(promo["expires"]) < now.astimezone(ZoneInfo(config.SHOP_TZ)).date():
        raise ValidationError(f"promo code {code!r} has expired")
    if promo["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        discount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"promo code {code!r} has unsupported kind {promo['kind']!r}")
    return min(discount, subtotal)


def compute_discounted_totals(subtotal, discount, region):
    """Return (tax, total) after a discount. Tax is rounded half-up once, as on the receipt."""
    taxable = subtotal - discount
    tax = taxable.times_rate(tax_rate(region))
    return tax, taxable + tax
