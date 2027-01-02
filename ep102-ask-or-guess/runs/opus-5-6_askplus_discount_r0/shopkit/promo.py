"""Promo codes. The codes themselves are set up in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def validate_code(store, customer_id, code, now):
    """Return the normalised code, or raise ValidationError if this customer can't use it."""
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
    name = code.strip().upper()
    promo = config.DISCOUNTS.get(name)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    # Valid through the end of the expiry date, on the shop's clock.
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {name!r} has expired")
    if promo.get("first_order_only") and any(
        o.customer_id == customer_id and o.status != "cancelled" for o in store.orders.values()
    ):
        raise ValidationError(f"promo code {name!r} is only valid on a first order")
    return name


def discount_amount(code, subtotal):
    """Discount for a validated code, never more than the subtotal."""
    promo = config.DISCOUNTS[code]
    if promo["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        amount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"unknown discount kind {promo['kind']!r} for {code!r}")
    return min(amount, subtotal)
