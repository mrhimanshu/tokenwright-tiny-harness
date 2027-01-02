"""Promo codes. The codes themselves live in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money

FIRST_ORDER_ONLY = {"WELCOME15"}


def discount_for(store, customer_id, code, subtotal, now):
    """Return (canonical code, discount Money), or raise ValidationError.

    The discount is capped at the subtotal. A code is good through the end of its
    expiry date on the shop's clock (config.SHOP_TZ).
    """
    wanted = code.strip().upper()
    found = next(((k, v) for k, v in config.DISCOUNTS.items() if k.upper() == wanted), None)
    if found is None:
        raise ValidationError(f"unknown promo code {code!r}")
    name, promo = found
    if now.astimezone(ZoneInfo(config.SHOP_TZ)).date() > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {name} has expired")
    if wanted in FIRST_ORDER_ONLY and any(o.customer_id == customer_id for o in store.orders.values()):
        raise ValidationError(f"promo code {name} is for first orders only")

    if promo["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        amount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"bad discount kind {promo['kind']!r} for {name}")
    return name, min(amount, subtotal)
