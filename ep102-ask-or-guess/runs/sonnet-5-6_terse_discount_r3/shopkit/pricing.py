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
    """Money off `subtotal` for a promo code used at `now` (timezone-aware).

    A code is good through the end of its `expires` date on the shop's clock.
    """
    promo = config.DISCOUNTS.get(code)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if promo["kind"] == "percent":
        return subtotal.times_rate(Decimal(promo["value"]) / 100)
    # fixed amount: never take off more than the goods cost
    return min(Money.from_str(promo["value"]), subtotal)


def compute_totals(items, region, code=None, now=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    `now` is required when a promo code is given. Subtotal is before the discount.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if code is None:
        discount = Money.zero()
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * float(rate))
        tax = Money(int(tax_cents))
    else:
        discount = discount_for(code, subtotal, now)
        # tax what the customer pays, rounded once, as the receipt does
        tax = (subtotal - discount).times_rate(rate)
    return subtotal, discount, tax, subtotal - discount + tax
