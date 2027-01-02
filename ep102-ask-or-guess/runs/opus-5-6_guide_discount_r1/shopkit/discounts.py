"""Promo codes. The codes themselves live in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def normalize_code(code):
    """Canonical form of a customer-typed code; None if it is missing or blank."""
    if code is None:
        return None
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
    return code.strip().upper() or None


def compute_discount(code, subtotal, now):
    """Return the Money that a normalized code takes off the pre-tax subtotal.

    A code works through the end of its expiry date on the shop's clock.
    The discount never exceeds the subtotal; any excess is forfeited.
    """
    promo = config.DISCOUNTS.get(code)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    if now.astimezone(ZoneInfo(config.SHOP_TZ)).date() > date.fromisoformat(promo["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if promo["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(promo["value"]) / 100)
    elif promo["kind"] == "fixed":
        amount = Money.from_str(promo["value"])
    else:
        raise ValueError(f"promo code {code!r} has unsupported kind {promo['kind']!r}")
    return min(amount, subtotal)
