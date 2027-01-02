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
    """Return (discount, normalized_code) for a promo code applied to `subtotal`.

    Raises ValidationError for unknown or expired codes. Expiry is the last valid
    day on the shop's clock (config.SHOP_TZ). The discount never exceeds subtotal.
    """
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(spec["expires"]):
        raise ValidationError(f"promo code {key} has expired")
    if spec["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(spec["value"]) / 100)
    elif spec["kind"] == "fixed":
        discount = Money.from_str(spec["value"])
    else:
        raise ValueError(f"unknown discount kind {spec['kind']!r} for {key}")
    return min(discount, subtotal), key


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    With a discount, `subtotal` is the post-discount amount and tax is charged once
    on it (matching the receipt). Without one, totals are computed exactly as before.
    """
    rate = float(tax_rate(region))
    subtotal = total(i.amount for i in items)
    if discount is not None and discount.cents:
        net = subtotal - discount
        tax = net.times_rate(tax_rate(region))
        return net, tax, net + tax
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
