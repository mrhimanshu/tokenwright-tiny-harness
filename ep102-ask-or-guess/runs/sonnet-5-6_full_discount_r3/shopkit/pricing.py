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


def find_discount(code, when):
    """Return (canonical code, rule) for a promo code usable at `when` (aware datetime).

    A code is valid through the whole of its expiry date, on the shop's clock.
    """
    wanted = code.strip().upper()
    for name, rule in config.DISCOUNTS.items():
        if name.strip().upper() == wanted:
            break
    else:
        raise ValidationError(f"unknown promo code {code!r}")
    day = when.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if day > date.fromisoformat(rule["expires"]):
        raise ValidationError(f"promo code {name} has expired")
    return name, rule


def discount_amount(rule, subtotal):
    """Money to take off `subtotal`, never more than the subtotal itself."""
    if rule["kind"] == "percent":
        off = subtotal.times_rate(Decimal(rule["value"]) / 100)
    elif rule["kind"] == "fixed":
        off = Money.from_str(rule["value"])
    else:
        raise ValueError(f"bad discount kind {rule['kind']!r} in config")
    return min(off, subtotal)


def compute_totals(items, region, discount_rule=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    subtotal is before the discount; tax and total are after it.
    """
    rate = tax_rate(region)
    subtotal = total(i.amount for i in items)
    if discount_rule is None:
        discount = Money.zero()
        # Undiscounted orders keep the existing per-line rounding.
        tax = Money(int(sum(round(i.amount.cents * float(rate)) for i in items)))
    else:
        discount = discount_amount(discount_rule, subtotal)
        # Rounded once on the discounted subtotal, as the receipt does.
        tax = (subtotal - discount).times_rate(rate)
    return subtotal, discount, tax, subtotal - discount + tax
