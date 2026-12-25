from __future__ import annotations

_BULK_THRESHOLD_QTY = 10
_BULK_PERCENT = 5
_SAVE10_PERCENT = 10
_SAVE10_CAP_PENCE = 2000
_FREE_SHIPPING_THRESHOLD_PENCE = 5000
_SHIPPING_FEE_PENCE = 499
_VAT_PERCENT = 20
_VAT_COUNTRY = "GB"


def _normalise_coupon(coupon):
    """Return a canonical coupon code, or None if no coupon was given."""
    if coupon is None:
        return None
    if not isinstance(coupon, str):
        raise ValueError("unknown coupon")
    code = coupon.strip().upper()
    if code == "":
        return None
    if code in ("SAVE10", "FREESHIP"):
        return code
    raise ValueError("unknown coupon")


def _check_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer number of pence/units, got {value!r}")


def _merge_lines(lines):
    """Drop non-positive lines and merge duplicate SKUs.

    Returns a dict: sku -> [total_qty, unit_pence], preserving first-seen order.
    The unit price of a merged SKU is taken from its first positive line.
    """
    merged = {}
    for line in lines:
        sku = line["sku"]
        qty = line["qty"]
        unit = line["unit_pence"]
        _check_int(qty, "qty")
        _check_int(unit, "unit_pence")
        if qty <= 0:
            continue
        if sku in merged:
            merged[sku][0] += qty
        else:
            merged[sku] = [qty, unit]
    return merged


def checkout(lines: list[dict], coupon: str | None = None, country: str = "GB") -> dict:
    code = _normalise_coupon(coupon)

    merged = _merge_lines(lines)

    # Subtotal: goods before any discount.
    subtotal = 0
    bulk_discount = 0
    for qty, unit in merged.values():
        line_total = qty * unit
        subtotal += line_total
        if qty >= _BULK_THRESHOLD_QTY:
            bulk_discount += (line_total * _BULK_PERCENT) // 100

    goods_after_bulk = subtotal - bulk_discount

    coupon_discount = 0
    free_shipping = False
    if code == "SAVE10":
        coupon_discount = min(
            (goods_after_bulk * _SAVE10_PERCENT) // 100,
            _SAVE10_CAP_PENCE,
        )
    elif code == "FREESHIP":
        free_shipping = True

    discount = bulk_discount + coupon_discount
    goods = subtotal - discount

    if not merged:
        shipping = 0
    elif free_shipping or goods >= _FREE_SHIPPING_THRESHOLD_PENCE:
        shipping = 0
    else:
        shipping = _SHIPPING_FEE_PENCE

    taxable = goods + shipping
    if country == _VAT_COUNTRY:
        # Round half up: floor((x * 20 / 100) + 1/2) == (x * 20 + 50) // 100 for x >= 0.
        vat = (taxable * _VAT_PERCENT + 50) // 100
    else:
        vat = 0

    total = taxable + vat

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": total,
    }
