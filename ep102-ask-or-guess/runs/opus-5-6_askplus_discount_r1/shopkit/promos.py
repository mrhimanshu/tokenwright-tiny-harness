"""Promo codes: checking them and working out the discount."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def normalize_code(code):
    """Trim and upper-case what the customer typed; None if they left it blank."""
    if code is None:
        return None
    if not isinstance(code, str):
        raise ValidationError("promo code must be text")
    return code.strip().upper() or None


def discount_for(store, customer_id, code, subtotal, now):
    """Discount (Money, never more than subtotal) for a normalized code.

    Raises ValidationError if this customer can't use the code at `now`.
    """
    promo = config.DISCOUNTS.get(code)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if promo.get("first_order_only") and _has_ordered(store, customer_id):
        raise ValidationError(f"promo code {code!r} is for first orders only")

    if promo["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        discount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"bad kind for {code!r} in config.DISCOUNTS: {promo['kind']!r}")
    return min(discount, subtotal)


def _has_ordered(store, customer_id):
    return any(o.customer_id == customer_id and o.status != "cancelled" for o in store.orders.values())
