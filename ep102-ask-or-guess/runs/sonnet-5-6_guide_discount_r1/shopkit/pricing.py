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


def find_discount(code, now):
    """Return (canonical code, config entry) for a promo code that is usable at `now`.

    Codes ignore case and surrounding spaces. A code works through the end of its
    expiry date on the shop's clock (config.SHOP_TZ).
    """
    key = code.strip().upper() if isinstance(code, str) else None
    if key not in config.DISCOUNTS:
        raise ValidationError(f"unknown promo code {code!r}")
    entry = config.DISCOUNTS[key]
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(entry["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")
    return key, entry


def discount_amount(entry, subtotal):
    """Money taken off `subtotal`, never more than the subtotal itself."""
    if entry["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(entry["value"]) / 100)
    elif entry["kind"] == "fixed":
        amount = Money.from_str(entry["value"])
    else:
        raise ValueError(f"bad discount kind in config: {entry['kind']!r}")
    return min(amount, subtotal)


def compute_totals(items, region, discount=Money.zero()):
    """Return (subtotal, tax, total) for a list of LineItems.

    subtotal is before the discount; tax and total are after it.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if discount.cents:
        # Tax what the customer pays, rounded once, the same way the receipt does.
        tax = (subtotal - discount).times_rate(rate)
    else:
        tax = Money(sum(round(i.amount.cents * float(rate)) for i in items))
    return subtotal, tax, subtotal - discount + tax
