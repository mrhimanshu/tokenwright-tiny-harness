"""Promo codes. Codes and their terms are set up by marketing in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def find_code(code, now):
    """Return (normalised_code, spec) for a usable code, or raise ValidationError.

    Codes are case-insensitive. A code is valid through its expiry date inclusive,
    judged on the shop's business day (config.SHOP_TZ), not UTC.
    """
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError(f"unknown promo code {code!r}")
    expires = date.fromisoformat(spec["expires"])
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > expires:
        raise ValidationError(f"promo code {key!r} expired on {expires.isoformat()}")
    return key, spec


def discount_for(spec, subtotal):
    """Discount Money for a code spec against a pre-discount subtotal, capped at the subtotal."""
    if spec["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(spec["value"]) / 100)
    elif spec["kind"] == "fixed":
        amount = Money.from_str(spec["value"])
    else:
        raise ValueError(f"promo code has unknown kind {spec['kind']!r}")  # config bug, not caller input
    return min(amount, subtotal)
