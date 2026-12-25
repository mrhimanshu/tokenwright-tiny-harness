"""Checkout total calculation. All money values are integer pence."""

from __future__ import annotations

BULK_THRESHOLD_UNITS = 10
BULK_DISCOUNT_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_FEE_PENCE = 499
FREE_SHIPPING_THRESHOLD_PENCE = 5000
VAT_PERCENT_GB = 20


def _normalise_coupon(coupon: str | None) -> str | None:
    """Return a canonical coupon code, or None if no coupon was given.

    Raises ValueError for any non-empty coupon that is not recognised.
    """
    if coupon is None:
        return None
    code = coupon.strip().upper()
    if code == "":
        return None
    if code in ("SAVE10", "FREESHIP"):
        return code
    raise ValueError("unknown coupon")


def _merge_lines(lines: list[dict]) -> dict[str, tuple[int, int]]:
    """Drop non-positive lines, then merge lines sharing a SKU.

    Returns {sku: (total_qty, unit_pence)}. If the same SKU appears with
    different unit prices, the first price seen is used.
    """
    merged: dict[str, tuple[int, int]] = {}
    for line in lines:
        qty = line["qty"]
        if qty <= 0:
            continue
        sku = line["sku"]
        unit = line["unit_pence"]
        if sku in merged:
            total_qty, existing_unit = merged[sku]
            merged[sku] = (total_qty + qty, existing_unit)
        else:
            merged[sku] = (qty, unit)
    return merged


def checkout(lines: list[dict], coupon: str | None = None, country: str = "GB") -> dict:
    code = _normalise_coupon(coupon)

    merged = _merge_lines(lines)

    subtotal = 0
    bulk_discount = 0
    for qty, unit in merged.values():
        line_total = qty * unit
        subtotal += line_total
        if qty >= BULK_THRESHOLD_UNITS:
            bulk_discount += line_total * BULK_DISCOUNT_PERCENT // 100

    goods_after_bulk = subtotal - bulk_discount

    coupon_discount = 0
    free_shipping = False
    if code == "SAVE10":
        coupon_discount = min(
            goods_after_bulk * SAVE10_PERCENT // 100,
            SAVE10_CAP_PENCE,
        )
    elif code == "FREESHIP":
        free_shipping = True

    discount = bulk_discount + coupon_discount
    goods = subtotal - discount

    order_is_empty = not merged
    if order_is_empty or free_shipping:
        shipping = 0
    elif goods < FREE_SHIPPING_THRESHOLD_PENCE:
        shipping = SHIPPING_FEE_PENCE
    else:
        shipping = 0

    if country == "GB":
        vat_base = goods + shipping
        # Round half up: floor(base * 20 / 100 + 1/2), computed in integers.
        vat = (vat_base * VAT_PERCENT_GB + 50) // 100
    else:
        vat = 0

    total = goods + shipping + vat

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": total,
    }
