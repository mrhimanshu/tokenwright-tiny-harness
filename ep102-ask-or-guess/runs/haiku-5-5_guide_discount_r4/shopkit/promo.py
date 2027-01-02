"""Promo codes. Definitions live in config.DISCOUNTS (set up by marketing).

Rules:
- Codes are matched case-insensitively, ignoring surrounding whitespace.
- Unknown codes are rejected (ValidationError), not silently ignored.
- A code is valid through the end of its `expires` date, judged on the shop's clock (config.SHOP_TZ).
- "percent" discounts take that share of each line.
- "fixed" discounts take a flat amount off the order, capped at the subtotal, and are
  spread across lines in proportion to line amounts (rounded to the cent).
"""
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money, total


def lookup(code, now):
    """Return (normalised_code, spec) for a usable code, or None if no code was given."""
    if code is None:
        return None
    key = code.strip().upper()
    spec = config.DISCOUNTS.get(key)
    if spec is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(spec["expires"]):
        raise ValidationError(f"promo code {key} has expired")
    return key, spec


def line_discounts(items, spec):
    """Per-item discount Money list (same order as items). Never exceeds the subtotal."""
    amounts = [i.amount for i in items]
    if spec["kind"] == "percent":
        rate = Decimal(spec["value"]) / 100
        return [a.times_rate(rate) for a in amounts]
    if spec["kind"] == "fixed":
        subtotal = total(amounts)
        off = min(Money.from_str(spec["value"]), subtotal)
        return _allocate(off.cents, [a.cents for a in amounts])
    raise ValueError(f"unknown discount kind {spec['kind']!r}")


def _allocate(cents, weights):
    """Split `cents` across `weights` proportionally, in whole cents, summing exactly to `cents`."""
    s = sum(weights)
    if s == 0:
        return [Money.zero() for _ in weights]
    shares = [cents * w // s for w in weights]
    leftover = cents - sum(shares)
    by_remainder = sorted(range(len(weights)), key=lambda k: -((cents * weights[k]) % s))
    for k in by_remainder[:leftover]:
        shares[k] += 1
    return [Money(x) for x in shares]
