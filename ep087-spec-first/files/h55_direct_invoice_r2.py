from __future__ import annotations


_COUPONS = {"SAVE10", "FREESHIP"}


def _normalise_coupon(coupon: str | None) -> str | None:
    """Return a canonical coupon code, None for no coupon, or raise ValueError."""
    if coupon is None:
        return None
    text = str(coupon).strip().upper()
    if text == "":
        return None
    if text in _COUPONS:
        return text
    raise ValueError("unknown coupon")


def _merge_lines(lines: list[dict]) -> dict[str, list[int]]:
    """Drop non-positive quantities, then merge lines by sku.

    Returns an insertion-ordered mapping sku -> [total_qty, unit_pence].
    """
    merged: dict[str, list[int]] = {}
    for line in lines:
        qty = int(line["qty"])
        if qty <= 0:
            continue
        sku = line["sku"]
        unit = int(line["unit_pence"])
        if sku in merged:
            if merged[sku][1] != unit:
                raise ValueError(f"conflicting unit prices for sku {sku!r}")
            merged[sku][0] += qty
        else:
            merged[sku] = [qty, unit]
    return merged


def checkout(lines: list[dict], coupon: str | None = None, country: str = "GB") -> dict:
    coupon_code = _normalise_coupon(coupon)
    merged = _merge_lines(lines)

    if not merged:
        return {
            "subtotal": 0,
            "discount": 0,
            "shipping": 0,
            "vat": 0,
            "total": 0,
        }

    # Subtotal and bulk discount, per merged sku line (5% off, rounded down).
    subtotal = 0
    bulk_discount = 0
    for qty, unit in merged.values():
        line_total = qty * unit
        subtotal += line_total
        if qty >= 10:
            bulk_discount += (line_total * 5) // 100

    goods_after_bulk = subtotal - bulk_discount

    # Coupon: SAVE10 is 10% of goods after bulk (floored), capped at 2000.
    coupon_discount = 0
    if coupon_code == "SAVE10":
        coupon_discount = min((goods_after_bulk * 10) // 100, 2000)

    goods = goods_after_bulk - coupon_discount

    # Shipping: 499 under 5000 pence, otherwise free; FREESHIP waives it.
    if coupon_code == "FREESHIP" or goods >= 5000:
        shipping = 0
    else:
        shipping = 499

    # VAT: 20% for GB, 0 otherwise, on goods plus shipping, rounded half up.
    taxable = goods + shipping
    if str(country).strip().upper() == "GB":
        vat = (taxable * 20 + 50) // 100
    else:
        vat = 0

    total = taxable + vat

    return {
        "subtotal": subtotal,
        "discount": bulk_discount + coupon_discount,
        "shipping": shipping,
        "vat": vat,
        "total": total,
    }
