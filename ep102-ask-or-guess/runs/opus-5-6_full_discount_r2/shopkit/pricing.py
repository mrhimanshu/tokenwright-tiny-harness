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


def find_discount(code, on_date):
    """Return (canonical code, config entry) for a promo code usable on `on_date`.

    Codes are valid through the end of their expiry date.
    """
    wanted = code.strip().upper() if isinstance(code, str) else None
    for name, entry in config.DISCOUNTS.items():
        if name.upper() == wanted:
            if on_date > date.fromisoformat(entry["expires"]):
                raise ValidationError(f"promo code {wanted!r} has expired")
            return wanted, entry
    raise ValidationError(f"unknown promo code {code!r}")


def discount_amount(entry, subtotal):
    """Money that a DISCOUNTS entry takes off `subtotal`, never more than the subtotal."""
    if entry["kind"] == "percent":
        amount = subtotal.times_rate(Decimal(entry["value"]) / 100)
    elif entry["kind"] == "fixed":
        amount = Money.from_str(entry["value"])
    else:
        raise ValidationError(f"unsupported discount kind {entry['kind']!r}")
    return min(amount, subtotal)


def compute_totals(items, region, discount=None):
    """Return (subtotal, discount, tax, total) for a list of LineItems.

    `discount` is an optional config.DISCOUNTS entry. The returned subtotal is before
    the discount; tax is charged on what is left after it.
    """
    subtotal = total(i.amount for i in items)
    if discount is not None:
        off = discount_amount(discount, subtotal)
        discounted = subtotal - off
        # Rounded once, the same way the receipt does it.
        tax = discounted.times_rate(tax_rate(region))
        return subtotal, off, tax, discounted + tax
    rate = float(tax_rate(region))
    tax_cents = 0
    for i in items:
        tax_cents += round(i.amount.cents * rate)
    tax = Money(int(tax_cents))
    return subtotal, Money.zero(), tax, subtotal + tax
