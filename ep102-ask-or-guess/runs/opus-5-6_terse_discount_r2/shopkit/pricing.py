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
    """Return the Money that promo `code` takes off `subtotal`.

    Codes work through the end of their expiry date on the shop's clock.
    """
    promo = config.DISCOUNTS.get(code)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if promo["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        discount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"bad kind {promo['kind']!r} for promo code {code!r} in config")
    return min(discount, subtotal)


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before the discount; tax is charged on what is left after it.
    """
    subtotal = total(i.amount for i in items)
    if discount is not None:
        # Same maths as the receipt: tax the net amount, rounded half-up once.
        net = subtotal - discount
        tax = net.times_rate(tax_rate(region))
        return subtotal, tax, net + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
