"""Promo codes. The codes themselves live in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money

FIRST_ORDER_ONLY = "WELCOME15"


def find_promo(store, customer_id, code, now):
    """Return (canonical code, settings), or raise ValidationError if it can't be used."""
    if not isinstance(code, str):
        raise ValidationError(f"bad promo code {code!r}")
    wanted = code.strip().upper()
    for name, promo in config.DISCOUNTS.items():
        if name.upper() == wanted:
            break
    else:
        raise ValidationError(f"unknown promo code {code!r}")
    # A code is good through the end of its expiry date on the shop's clock.
    order_date = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if order_date > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {name} has expired")
    if wanted == FIRST_ORDER_ONLY and any(o.customer_id == customer_id for o in store.orders.values()):
        raise ValidationError(f"promo code {name} is for first orders only")
    return name, promo


def discount_amount(promo, subtotal):
    """Money to take off subtotal; never more than the subtotal itself."""
    if promo["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        amount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"unknown discount kind {promo['kind']!r} in config.DISCOUNTS")
    return min(amount, subtotal)
