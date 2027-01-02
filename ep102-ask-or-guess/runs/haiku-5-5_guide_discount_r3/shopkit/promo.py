"""Promo codes. Marketing defines codes and their terms in config.DISCOUNTS.

Rules:
- Codes are matched case-insensitively, ignoring surrounding whitespace.
- No code (None or blank) means no discount.
- An unknown code is a ValidationError: we never silently drop a code and charge full price.
- A code is valid through the end of its expiry date in config.SHOP_TZ (the business day).
- A percent code takes that percentage off each line. A fixed code takes a flat amount
  off the order, allocated across lines in order, and is capped at the subtotal, so the
  discount can never exceed what the customer is buying.
- Discounts come off before tax: tax is charged on the discounted line amounts.
"""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money, total


def _business_day(now):
    return now.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def line_discounts(items, code, now):
    """Return (normalized_code or None, [discount Money per item]).

    Raises ValidationError for unknown or expired codes. The discounts are in the
    same order as `items`, and each is never more than that line's amount.
    """
    zero = [Money.zero() for _ in items]
    if code is None or not code.strip():
        return None, zero
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError(f"unknown promo code {key!r}")
    if _business_day(now) > date.fromisoformat(spec["expires"]):
        raise ValidationError(f"promo code {key!r} has expired")

    kind = spec["kind"]
    if kind == "percent":
        rate = Decimal(spec["value"]) / Decimal(100)
        return key, [i.amount.times_rate(rate) for i in items]
    if kind == "fixed":
        remaining = min(Money.from_str(spec["value"]), total(i.amount for i in items))
        out = []
        for i in items:
            d = min(i.amount, remaining)
            out.append(d)
            remaining = remaining - d
        return key, out
    raise ValueError(f"promo code {key!r} has unknown kind {kind!r} in config")
