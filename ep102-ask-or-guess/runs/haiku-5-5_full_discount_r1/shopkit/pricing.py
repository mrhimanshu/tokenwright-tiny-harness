from datetime import date
from decimal import Decimal

from . import config
from .errors import ValidationError
from .money import Money, total


def tax_rate(region):
    try:
        return config.TAX_RATES[region]
    except KeyError:
        raise ValidationError(f"we don't ship to {region!r}")


def compute_totals(items, region, discount=None):
    """Return (subtotal, tax, total) for a list of LineItems.

    `discount` is a Money amount already capped at the subtotal. Tax is charged
    on the discounted subtotal, so with a discount the total is discounted + tax.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if discount is None or discount.cents == 0:
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * float(rate))
        tax = Money(int(tax_cents))
        return subtotal, tax, subtotal + tax
    discounted = subtotal - discount
    if discounted.cents < 0:
        discounted = Money.zero()
    tax = discounted.times_rate(rate)
    return subtotal, tax, discounted + tax


def find_promo(code, now_date):
    """Look up a promo code from config.DISCOUNTS (read at call time).

    Returns (normalized_code, spec). Raises ValidationError for unknown or expired codes.
    `now_date` is the order's date on the shop's clock.
    """
    wanted = code.strip().upper()
    for key, spec in config.DISCOUNTS.items():
        if key.strip().upper() == wanted:
            if now_date > date.fromisoformat(spec["expires"]):
                raise ValidationError(f"promo code {code!r} has expired")
            return key, spec
    raise ValidationError(f"unknown promo code {code!r}")


def discount_amount(spec, subtotal):
    """Money taken off `subtotal` by a promo spec, never more than the subtotal."""
    if spec["kind"] == "percent":
        raw = subtotal.times_rate(Decimal(spec["value"]) / Decimal(100))
    elif spec["kind"] == "fixed":
        raw = Money.from_str(spec["value"])
    else:
        raise ValidationError(f"bad promo kind {spec['kind']!r}")
    return raw if raw.cents <= subtotal.cents else subtotal
