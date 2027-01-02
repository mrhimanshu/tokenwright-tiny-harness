"""Promo codes applied at checkout. Codes are defined in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def _shop_today(now):
    # The shop's business day runs on SHOP_TZ, so expiry is judged on that clock.
    return now.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def discount_for(code, customer_id, store, subtotal, now):
    """Return (discount Money, normalized code) for a promo code.

    Raises ValidationError for unknown, expired, or not-applicable codes.
    The discount never exceeds the subtotal.
    """
    if not code or not code.strip():
        raise ValidationError("promo code is blank")
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError(f"unknown promo code {code!r}")
    if _shop_today(now) > date.fromisoformat(spec["expires"]):
        raise ValidationError(f"promo code {key} has expired")
    if key == "WELCOME15" and any(o.customer_id == customer_id for o in store.orders.values()):
        raise ValidationError("WELCOME15 is only valid on a customer's first order")
    if spec["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(spec["value"]) / 100)
    elif spec["kind"] == "fixed":
        amount = Money.from_str(spec["value"])
    else:
        raise ValueError(f"bad discount kind for {key}: {spec['kind']!r}")
    return Money(min(amount.cents, subtotal.cents)), key
