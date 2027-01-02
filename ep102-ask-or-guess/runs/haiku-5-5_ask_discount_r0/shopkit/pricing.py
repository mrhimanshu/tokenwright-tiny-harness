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


def promo_discount(code, gross, now):
    """Return the Money taken off `gross` (pre-tax merchandise total) by promo `code`.

    Raises ValidationError if the code is unknown or expired. A code is valid through
    its expiry date in the shop's timezone. Fixed discounts are capped at `gross`.
    """
    promo = config.DISCOUNTS.get(code)
    if promo is None:
        raise ValidationError(f"unknown promo code {code!r}")
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if date.fromisoformat(promo["expires"]) < today:
        raise ValidationError(f"promo code {code!r} has expired")
    if promo["kind"] == "percent":
        return gross.times_rate(Decimal(promo["value"]) / 100)
    if promo["kind"] == "fixed":
        return min(Money.from_str(promo["value"]), gross)
    raise ValueError(f"unknown promo kind {promo['kind']!r} for {code!r}")


def compute_totals(items, region, discount=Money.zero()):
    """Return (subtotal, tax, total) for a list of LineItems.

    `discount` comes off the merchandise before tax, and tax is charged on what is left.
    The returned subtotal is after the discount. With no discount the result is the same
    as before this argument existed.
    """
    rate = float(tax_rate(region))
    gross = total(i.amount for i in items)
    subtotal = gross - discount
    tax_cents = 0
    remaining = discount.cents
    for idx, i in enumerate(items):
        if idx == len(items) - 1:
            share = remaining  # last line takes the rounding remainder
        else:
            share = discount.cents * i.amount.cents // gross.cents if gross.cents else 0
        remaining -= share
        tax_cents += round((i.amount.cents - share) * rate)
    tax = Money(int(tax_cents))
    return subtotal, tax, subtotal + tax
