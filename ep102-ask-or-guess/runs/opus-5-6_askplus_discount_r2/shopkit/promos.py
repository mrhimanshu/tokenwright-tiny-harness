"""Promo codes. The codes themselves live in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def validate_code(store, customer_id, code, now):
    """Return the normalised code, or raise ValidationError if it can't be used."""
    name = code.strip().upper() if isinstance(code, str) else None
    promo = config.DISCOUNTS.get(name)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    # A code still works on its expiry date, by the shop's clock.
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if date.fromisoformat(promo["expires"]) < today:
        raise ValidationError(f"promo code {name!r} has expired")
    if promo.get("first_order_only") and any(
        o.customer_id == customer_id and o.status != "cancelled" for o in store.orders.values()
    ):
        raise ValidationError(f"promo code {name!r} is for first orders only")
    return name


def discount_for(code, subtotal):
    """Discount (Money) a validated code gives, never more than the subtotal."""
    promo = config.DISCOUNTS[code]
    if promo["kind"] == "percent":
        discount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        discount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"bad discount kind {promo['kind']!r} for {code!r}")
    return min(discount, subtotal)
