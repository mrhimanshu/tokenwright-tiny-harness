from datetime import datetime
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


def discount_for(code, subtotal, now):
    """Return the Money amount taken off `subtotal` by promo `code`.

    Raises ValidationError for unknown or expired codes. Fixed discounts are
    capped at the subtotal so the order never goes negative.
    """
    if code is None:
        return Money.zero()
    try:
        d = config.DISCOUNTS[code]
    except KeyError:
        raise ValidationError(f"unknown promo code {code!r}")
    # A code is valid through its expiry day in the shop's business timezone.
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > datetime.fromisoformat(d["expires"]).date():
        raise ValidationError(f"promo code {code!r} has expired")
    if d["kind"] == "percent":
        return subtotal.times_rate(Decimal(d["value"]) / Decimal(100))
    if d["kind"] == "fixed":
        off = Money.from_str(d["value"])
        return off if off < subtotal else subtotal
    raise ValidationError(f"promo code {code!r} is misconfigured")


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    `discount` (Money) comes off the subtotal before tax, and the returned
    subtotal is the post-discount amount so subtotal + tax == total. Without a
    discount, tax is rounded per line exactly as before.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if discount is None or discount.cents == 0:
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * float(rate))
        tax = Money(int(tax_cents))
        return subtotal, tax, subtotal + tax
    subtotal = subtotal - discount
    tax = subtotal.times_rate(rate)
    return subtotal, tax, subtotal + tax
