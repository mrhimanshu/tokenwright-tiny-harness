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


def discount_for(code, subtotal, now):
    """Money off `subtotal` for a promo code (any case), never more than the subtotal.

    A code works through the end of its expiry date on the shop's clock.
    """
    promo = config.DISCOUNTS.get(code.upper()) if isinstance(code, str) else None
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if promo["kind"] == "percent":
        off = subtotal.times_rate(Decimal(promo["value"]) / 100)
    else:
        off = Money.from_str(promo["value"])
    return min(off, subtotal)


def compute_totals(items, region, discount=Money(0)):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before the discount; tax and total are after it.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if discount.cents:
        # Taxed once on the discounted subtotal, the same way the receipt does it.
        tax = (subtotal - discount).times_rate(rate)
    else:
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * float(rate))
        tax = Money(int(tax_cents))
    return subtotal, tax, subtotal - discount + tax
