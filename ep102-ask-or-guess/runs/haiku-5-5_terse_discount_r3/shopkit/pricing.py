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
    """Money off `subtotal` for promo `code`, capped at the subtotal.

    Expiry is checked against the shop's business day (config.SHOP_TZ); a code is
    valid through its `expires` date inclusive.
    """
    entry = config.DISCOUNTS.get(code)
    if entry is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(entry["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if entry["kind"] == "percent":
        off = subtotal.times_rate(Decimal(entry["value"]) / 100)
    elif entry["kind"] == "fixed":
        off = Money.from_str(entry["value"])
    else:
        raise ValueError(f"bad discount kind for {code!r}: {entry['kind']!r}")
    return Money(min(off.cents, subtotal.cents))


def compute_totals(items, region):
    """Return (subtotal, tax, total) for a list of LineItems."""
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
