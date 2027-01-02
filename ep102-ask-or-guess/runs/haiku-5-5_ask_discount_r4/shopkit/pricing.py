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


def discount_amount(code, gross, when):
    """Return the Money off for promo `code` against a pre-discount subtotal `gross`.

    None means no code. Unknown or expired codes raise ValidationError.
    A code expires at the end of its expiry date, in the shop's business timezone.
    """
    if code is None:
        return Money.zero()
    d = config.DISCOUNTS.get(code)
    if d is None:
        raise ValidationError(f"unknown promo code {code!r}")
    order_day = when.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if order_day > date.fromisoformat(d["expires"]):
        raise ValidationError(f"promo code {code!r} has expired")
    if d["kind"] == "percent":
        amount = gross.times_rate(Decimal(d["value"]) / 100)
    elif d["kind"] == "fixed":
        amount = Money.from_str(d["value"])
    else:
        raise ValueError(f"bad discount kind for {code!r}: {d['kind']!r}")
    return min(amount, gross)


def _allocate(discount, items, gross):
    """Split `discount` across line items in proportion to their amounts (cents, sums exactly)."""
    if discount.cents == 0 or gross.cents == 0:
        return [0] * len(items)
    shares = [discount.cents * i.amount.cents // gross.cents for i in items]
    leftover = discount.cents - sum(shares)
    for idx in range(leftover):
        shares[idx] += 1
    return shares


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    `discount` (Money) is taken off the pre-tax subtotal; tax is charged on the discounted amounts.
    The returned subtotal is net of the discount, so total == subtotal + tax.
    """
    rate = float(tax_rate(region))
    gross = total(i.amount for i in items)
    discount = discount or Money.zero()
    shares = _allocate(discount, items, gross)
    tax_cents = 0
    for i, share in zip(items, shares):
        tax_cents += round((i.amount.cents - share) * rate)
    subtotal = gross - discount
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
