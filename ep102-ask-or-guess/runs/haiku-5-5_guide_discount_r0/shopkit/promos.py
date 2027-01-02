"""Promo codes. Codes and their terms are set up by marketing in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def apply_code(code, gross, now):
    """Resolve a promo code against the pre-tax merchandise total `gross`.

    Returns (normalized_code, discount Money). The discount never exceeds `gross`,
    so a fixed code bigger than the order just makes the order free.
    Raises ValidationError for unknown or expired codes.
    """
    key = code.strip().upper()
    entry = config.DISCOUNTS.get(key)
    if entry is None:
        raise ValidationError(f"unknown promo code {code!r}")

    # Expiry is a calendar date on the shop's clock; the code is valid through that whole day.
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(entry["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")

    kind = entry["kind"]
    if kind == "percent":
        amount = gross.times_rate(Decimal(entry["value"]) / Decimal(100))
    elif kind == "fixed":
        amount = Money.from_str(entry["value"])
    else:
        raise ValueError(f"promo code {key!r} has unknown kind {kind!r}")

    if gross < amount:
        amount = gross
    return key, amount
