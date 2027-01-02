from datetime import date, datetime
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


def gross_subtotal(items):
    return total(i.amount for i in items)


def promo_discount(code, subtotal, now):
    """Return (normalized_code, discount Money) for a promo code applied to subtotal.

    Raises ValidationError for unknown or expired codes. Expiry is the last valid
    day, judged on the shop's business clock (config.SHOP_TZ).
    """
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(spec["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")
    if spec["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(spec["value"]) / 100)
    elif spec["kind"] == "fixed":
        discount = Money.from_str(spec["value"])
    else:
        raise ValueError(f"bad discount kind for {key!r}: {spec['kind']!r}")
    return key, min(discount, subtotal)


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    discount (Money, optional) is taken off the pre-tax subtotal. With a discount,
    tax is computed once on the discounted subtotal, matching shopkit.receipt.
    Without one, tax is summed per line as before.
    """
    rate = float(tax_rate(region))
    if discount is not None and discount.cents:
        net = gross_subtotal(items) - discount
        tax = net.times_rate(tax_rate(region))
        return net, tax, net + tax
    subtotal = gross_subtotal(items)
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
