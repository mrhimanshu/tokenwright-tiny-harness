from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def resolve_code(code, gross, now):
    """Return the discount Money for promo `code` against the pre-discount `gross`.

    Unknown or expired codes raise ValidationError. A discount never exceeds `gross`.
    Codes expire at the end of their `expires` date on the shop's clock (SHOP_TZ).
    """
    if code is None:
        return Money.zero()
    try:
        d = config.DISCOUNTS[code]
    except KeyError:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(d["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if d["kind"] == "percent":
        amount = gross.times_rate(Decimal(d["value"]) / Decimal(100))
    elif d["kind"] == "fixed":
        amount = Money.from_str(d["value"])
    else:
        raise ValueError(f"promo code {code!r} has unknown kind {d['kind']!r}")
    return min(amount, gross)


def _allocate(items, gross, discount):
    """Split `discount` across line items in proportion to their amounts.

    The last line takes the rounding remainder, so the shares always sum to `discount`.
    """
    if discount.cents == 0 or gross.cents == 0:
        return [0] * len(items)
    shares = []
    left = discount.cents
    for li in items[:-1]:
        s = discount.cents * li.amount.cents // gross.cents
        shares.append(s)
        left -= s
    shares.append(left)
    return shares


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    `subtotal` is the merchandise total after `discount`; tax is charged on that.
    """
    rate = float(tax_rate(region))
    gross = total(i.amount for i in items)
    discount = discount or Money.zero()
    shares = _allocate(items, gross, discount)
    tax_cents = 0
    for i, share in zip(items, shares):
        tax_cents += round((i.amount.cents - share) * rate)
    subtotal = gross - discount
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
