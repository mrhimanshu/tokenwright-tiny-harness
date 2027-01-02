"""Promo codes (set up in config.DISCOUNTS)."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def normalize_code(code):
    if not isinstance(code, str):
        raise ValidationError(f"bad promo code {code!r}")
    return code.strip().upper()


def find_discount(store, customer_id, code, now):
    """Return (canonical code, promo settings), or raise ValidationError if it can't be used."""
    wanted = normalize_code(code)
    promos = {normalize_code(name): promo for name, promo in config.DISCOUNTS.items()}
    if wanted not in promos:
        raise ValidationError(f"unknown promo code {code!r}")
    promo = promos[wanted]
    # A code is good through the end of its expiry date on the shop's clock.
    order_date = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if order_date > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {wanted!r} has expired")
    if wanted in config.FIRST_ORDER_CODES and any(
        o.customer_id == customer_id for o in store.orders.values()
    ):
        raise ValidationError(f"promo code {wanted!r} is for first orders only")
    return wanted, promo


def discount_amount(promo, subtotal):
    """Money to take off subtotal; never more than the subtotal itself."""
    if promo["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        amount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"unknown discount kind {promo['kind']!r} in config.DISCOUNTS")
    return min(amount, subtotal)
