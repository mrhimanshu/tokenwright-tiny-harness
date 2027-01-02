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
    """Return (normalised code, discount Money) for a promo code entered at checkout.

    A code is good through the end of its expiry date on the shop's clock.
    The discount never exceeds the subtotal.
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
        raise ValueError(f"bad discount kind for {key!r}: {promo['kind']!r}")
    return key, min(amount, subtotal)


def compute_totals(items, region, discount=Money.zero()):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before the discount; tax and total are after it.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if discount.cents:
        # Same maths as the receipt: tax the discounted amount, rounded half-up once.
        tax = (subtotal - discount).times_rate(rate)
    else:
        tax = Money(sum(round(i.amount.cents * float(rate)) for i in items))
    return subtotal, tax, subtotal - discount + tax
