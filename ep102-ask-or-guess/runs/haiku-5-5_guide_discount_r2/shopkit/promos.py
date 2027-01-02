"""Promo codes. Codes and their terms are configured by marketing in config.DISCOUNTS."""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money


def _shop_today(now):
    # Expiry dates are shop business days, so compare on the shop's clock.
    return now.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def discount_for(code, subtotal, now):
    """Return (normalised_code, discount Money) for a promo code applied to `subtotal`.

    - Unknown or expired codes raise ValidationError (never silently ignored).
    - A code is valid through the end of its expiry date in SHOP_TZ.
    - Percent codes round half-up to the cent.
    - Fixed codes are capped at the subtotal, so the order total never goes negative.
    """
    key = code.strip().upper()
    term = config.DISCOUNTS.get(key)
    if term is None:
        raise ValidationError(f"unknown promo code {code!r}")
    if _shop_today(now) > date.fromisoformat(term["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")
    kind = term["kind"]
    if kind == "percent":
        discount = subtotal.times_rate(Decimal(str(term["value"])) / Decimal(100))
    elif kind == "fixed":
        discount = Money.from_str(term["value"])
    else:
        raise ValidationError(f"promo code {key!r} is misconfigured")
    if discount.cents > subtotal.cents:
        discount = subtotal
    return key, discount
