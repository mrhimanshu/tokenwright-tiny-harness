"""Promo code lookup and discount calculation."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def discount_for(code, customer_id, store, now, subtotal):
    """Return the Money discount for `code`, or raise ValidationError.

    Codes are matched exactly as written in config.DISCOUNTS. The discount never
    exceeds the subtotal. Expiry is inclusive of the expiry date in SHOP_TZ.
    """
    rule = config.DISCOUNTS.get(code)
    if rule is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(rule["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if rule.get("first_order_only") and store.has_orders(customer_id):
        raise ValidationError(f"promo code {code!r} is only valid on a first order")
    value = Decimal(rule["value"])
    if rule["kind"] == "percent":
        amount = subtotal.times_rate(value / 100)
    elif rule["kind"] == "fixed":
        amount = Money.from_str(value)
    else:
        raise ValueError(f"bad discount kind for {code!r}: {rule['kind']!r}")
    return Money(min(amount.cents, subtotal.cents))
