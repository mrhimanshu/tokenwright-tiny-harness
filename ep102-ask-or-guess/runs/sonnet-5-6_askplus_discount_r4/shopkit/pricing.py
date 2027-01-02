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


def find_code(code, now):
    """Return (canonical code, rule) for a customer-typed promo code valid at `now`.

    A code is good through the whole of its expiry date on the shop's clock.
    """
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
    wanted = code.strip().upper()
    for name, rule in config.DISCOUNTS.items():
        if name.upper() == wanted:
            today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
            if today > date.fromisoformat(rule["expires"]):
                raise ValidationError(f"promo code {name} has expired")
            return name, rule
    raise ValidationError(f"unknown promo code {code!r}")


def discount_amount(rule, subtotal):
    """Money taken off `subtotal` by a DISCOUNTS rule, never more than the subtotal."""
    if rule["kind"] == "percent":
        return subtotal.times_rate(Decimal(rule["value"]) / 100)
    if rule["kind"] == "fixed":
        return min(Money.from_str(rule["value"]), subtotal)
    raise ValueError(f"unknown discount kind {rule['kind']!r}")


def tax_on(amount, region):
    """Tax on a (discounted) subtotal, rounded half-up once."""
    return amount.times_rate(tax_rate(region))


def compute_totals(items, region, rule=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    subtotal is before the discount; tax is charged on what is left after it.
    """
    subtotal = total(i.amount for i in items)
    discount = discount_amount(rule, subtotal) if rule else Money.zero()
    taxable = subtotal - discount
    tax = tax_on(taxable, region)
    return subtotal, discount, tax, taxable + tax
