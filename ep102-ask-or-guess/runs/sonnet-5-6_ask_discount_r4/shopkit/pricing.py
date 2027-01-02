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
    """Return (canonical code, rule) for a promo code that is still valid at `now`.

    Matching ignores case and surrounding spaces. The expiry date is the last
    valid day on the shop's clock.
    """
    key = code.strip().upper()
    rule = config.DISCOUNTS.get(key)
    if rule is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(rule["expires"]):
        raise ValidationError(f"promo code {key} has expired")
    return key, rule


def discount_amount(rule, subtotal):
    """Money taken off `subtotal` by a rule, never more than the subtotal."""
    if rule["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(rule["value"]) / 100)
    else:
        amount = Money.from_str(rule["value"])
    return min(amount, subtotal)


def compute_totals(items, region, rule=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    subtotal is before the discount; tax is charged on what is left after it.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if rule is None:
        discount = Money.zero()
        tax = Money(sum(round(i.amount.cents * float(rate)) for i in items))
    else:
        # An order-level discount has no per-line split, so tax the remainder
        # once, the same way the receipt does.
        discount = discount_amount(rule, subtotal)
        tax = (subtotal - discount).times_rate(rate)
    return subtotal, discount, tax, subtotal - discount + tax
