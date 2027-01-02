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


def find_promo(code):
    """Look up a promo code (case-insensitive, surrounding spaces ignored). Returns (name, entry)."""
    if not isinstance(code, str):
        raise ValidationError("promo code must be a string")
    wanted = code.strip().upper()
    for name, entry in config.DISCOUNTS.items():
        if name.strip().upper() == wanted:
            return name, entry
    raise ValidationError(f"unknown promo code {code!r}")


def promo_discount(code, gross, now, has_prior_order):
    """Return (code name, discount Money) for `code` against a pre-discount subtotal `gross`.

    Raises ValidationError for unknown, expired (by the shop's business date) or
    not-applicable codes. Never returns a discount larger than `gross`.
    """
    name, entry = find_promo(code)
    today = now.astimezone(ZoneInfo(config.SHOP_TZ)).date()
    if today > date.fromisoformat(entry["expires"]):
        raise ValidationError(f"promo code {name} has expired")
    if entry.get("first_order_only") and has_prior_order:
        raise ValidationError(f"promo code {name} is for a first order only")
    kind = entry["kind"]
    if kind == "percent":
        amount = gross.times_rate(Decimal(str(entry["value"])) / 100)
    elif kind == "fixed":
        amount = Money.from_str(entry["value"])
    else:
        raise ValidationError(f"promo code {name} has an unknown kind {kind!r}")
    return name, min(amount, gross)


def compute_totals(items, region, discount=Money.zero()):
    """Return (subtotal, tax, total) for a list of LineItems.

    `subtotal` is the pre-discount sum minus `discount`. With no discount, tax is
    rounded per line as before. With a discount, tax is charged once on the
    discounted subtotal.
    """
    gross = total(i.amount for i in items)
    if discount.cents == 0:
        rate = float(tax_rate(region))
        tax_cents = 0
        for i in items:
            tax_cents += round(i.amount.cents * rate)
        tax = Money(int(tax_cents))
        return gross, tax, gross + tax
    net = gross - discount
    if net.cents < 0:
        net = Money.zero()
    tax = net.times_rate(tax_rate(region))
    return net, tax, net + tax
