"""Checkout total calculation. All money values are integer pence."""

from __future__ import annotations

_BULK_THRESHOLD = 10
_BULK_PERCENT = 5
_SAVE10_PERCENT = 10
_SAVE10_CAP_PENCE = 2000
_FREE_SHIPPING_THRESHOLD_PENCE = 5000
_SHIPPING_FEE_PENCE = 499
_VAT_PERCENT_GB = 20
_KNOWN_COUPONS = frozenset({"SAVE10", "FREESHIP"})


def _parse_coupon(coupon: str | None) -> str | None:
    """Return a normalised coupon code, None for no coupon, or raise ValueError."""
    if coupon is None:
        return None
    normalised = coupon.strip().upper()
    if normalised == "":
        return None
    if normalised in _KNOWN_COUPONS:
        return normalised
    raise ValueError("unknown coupon")


def _merge_lines(lines: list[dict]) -> dict[str, dict]:
    """Drop lines with qty <= 0 and merge duplicate SKUs by adding quantities.

    The unit price for a SKU is taken from its first occurrence.
    """
    merged: dict[str, dict] = {}
    for line in lines:
        qty = line["qty"]
        if qty <= 0:
            continue
        sku = line["sku"]
        if sku in merged:
            merged[sku]["qty"] += qty
        else:
            merged[sku] = {"qty": qty, "unit_pence": line["unit_pence"]}
    return merged


def checkout(lines: list[dict], coupon: str | None = None, country: str = "GB") -> dict:
    code = _parse_coupon(coupon)
    merged = _merge_lines(lines)

    # Goods before any discount.
    subtotal = 0
    bulk_discount = 0
    for item in merged.values():
        qty = item["qty"]
        unit = item["unit_pence"]
        line_gross = qty * unit
        subtotal += line_gross
        if qty >= _BULK_THRESHOLD:
            # 5% off, rounded down to a whole penny.
            bulk_discount += (line_gross * _BULK_PERCENT) // 100

    after_bulk = subtotal - bulk_discount

    coupon_discount = 0
    if code == "SAVE10":
        coupon_discount = min(
            (after_bulk * _SAVE10_PERCENT) // 100,
            _SAVE10_CAP_PENCE,
        )

    goods = after_bulk - coupon_discount
    discount = bulk_discount + coupon_discount

    order_is_empty = not merged
    if order_is_empty or code == "FREESHIP" or goods >= _FREE_SHIPPING_THRESHOLD_PENCE:
        shipping = 0
    else:
        shipping = _SHIPPING_FEE_PENCE

    base = goods + shipping

    country_code = (country or "").strip().upper()
    if country_code == "GB":
        # Integer round-half-up of base * 20%.
        vat = (base * _VAT_PERCENT_GB + 50) // 100
    else:
        vat = 0

    total = base + vat

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": total,
    }
