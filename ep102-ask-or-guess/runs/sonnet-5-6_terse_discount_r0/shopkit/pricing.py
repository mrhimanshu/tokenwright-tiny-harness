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
    """Return the Money that promo `code` takes off `subtotal` at time `now`."""
    promo = config.DISCOUNTS.get(code)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    # A code is good through the end of its expiry date on the shop's clock.
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if promo["kind"] == "percent":
        return subtotal.times_rate(Decimal(promo["value"]) / 100)
    # fixed amount: never take off more than the order is worth
    return min(Money.from_str(promo["value"]), subtotal)


def compute_totals(items, region, discount=Money.zero()):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before the discount; tax and total are after it.
    """
    subtotal = total(i.amount for i in items)
    if discount.cents:
        # Taxed once on the discounted subtotal, as the receipt does.
        taxable = subtotal - discount
        tax = taxable.times_rate(tax_rate(region))
        return subtotal, tax, taxable + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
