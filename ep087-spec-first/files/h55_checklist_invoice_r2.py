from __future__ import annotations

SAVE10 = "SAVE10"
FREESHIP = "FREESHIP"

BULK_MIN_QTY = 10
BULK_PERCENT = 5

SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000

FREE_SHIPPING_THRESHOLD_PENCE = 5000
SHIPPING_PENCE = 499

VAT_PERCENT = 20
VAT_COUNTRY = "GB"


def _normalise_coupon(coupon):
    """Return a canonical coupon code, or None if there is no coupon."""
    if coupon is None:
        return None
    if not isinstance(coupon, str):
        raise ValueError("unknown coupon")
    code = coupon.strip().upper()
    if code == "":
        return None
    if code in (SAVE10, FREESHIP):
        return code
    raise ValueError("unknown coupon")


def _merge_lines(lines):
    """Drop lines with qty <= 0, then merge lines sharing a sku.

    Returns {sku: (total_qty, unit_pence)}.
    """
    merged = {}
    for line in lines:
        qty = line["qty"]
        if qty <= 0:
            continue
        sku = line["sku"]
        unit = line["unit_pence"]
        if sku in merged:
            existing_qty, existing_unit = merged[sku]
            if existing_unit != unit:
                raise ValueError(f"conflicting unit_pence for sku {sku!r}")
            merged[sku] = (existing_qty + qty, existing_unit)
        else:
            merged[sku] = (qty, unit)
    return merged


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    code = _normalise_coupon(coupon)
    merged = _merge_lines(lines)

    subtotal = 0
    bulk_discount = 0
    for qty, unit in merged.values():
        line_total = qty * unit
        subtotal += line_total
        if qty >= BULK_MIN_QTY:
            bulk_discount += line_total * BULK_PERCENT // 100

    goods_after_bulk = subtotal - bulk_discount

    coupon_discount = 0
    if code == SAVE10:
        coupon_discount = min(
            goods_after_bulk * SAVE10_PERCENT // 100,
            SAVE10_CAP_PENCE,
        )

    discount = bulk_discount + coupon_discount
    goods = subtotal - discount

    is_empty = not merged
    if is_empty or code == FREESHIP or goods >= FREE_SHIPPING_THRESHOLD_PENCE:
        shipping = 0
    else:
        shipping = SHIPPING_PENCE

    if country == VAT_COUNTRY:
        taxable = goods + shipping
        vat = (taxable * VAT_PERCENT + 50) // 100  # round half up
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
