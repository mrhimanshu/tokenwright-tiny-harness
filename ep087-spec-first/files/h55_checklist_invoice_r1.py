from typing import Optional

_KNOWN_COUPONS = {"SAVE10", "FREESHIP"}


def _normalise_coupon(coupon: Optional[str]) -> str:
    """Return a canonical coupon code, or '' when no coupon is given."""
    if coupon is None:
        return ""
    if not isinstance(coupon, str):
        raise ValueError("unknown coupon")
    code = coupon.strip().upper()
    if code == "":
        return ""
    if code not in _KNOWN_COUPONS:
        raise ValueError("unknown coupon")
    return code


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    code = _normalise_coupon(coupon)

    # 1. Ignore lines with qty <= 0.
    # 2. Merge lines sharing a SKU by summing quantities (first unit price kept).
    qty_by_sku: dict = {}
    price_by_sku: dict = {}
    for line in lines:
        qty = int(line["qty"])
        if qty <= 0:
            continue
        sku = line["sku"]
        if sku in qty_by_sku:
            qty_by_sku[sku] += qty
        else:
            qty_by_sku[sku] = qty
            price_by_sku[sku] = int(line["unit_pence"])

    # 3. Subtotal and bulk discount, per merged line.
    subtotal = 0
    bulk_discount = 0
    for sku, qty in qty_by_sku.items():
        line_total = qty * price_by_sku[sku]
        subtotal += line_total
        if qty >= 10:
            bulk_discount += line_total * 5 // 100

    goods_after_bulk = subtotal - bulk_discount

    # 4. Coupon discount.
    coupon_discount = 0
    if code == "SAVE10":
        coupon_discount = min(goods_after_bulk * 10 // 100, 2000)

    discount = bulk_discount + coupon_discount
    goods = subtotal - discount

    # 5. Shipping. Empty order costs nothing.
    if not qty_by_sku:
        shipping = 0
    elif code == "FREESHIP":
        shipping = 0
    elif goods < 5000:
        shipping = 499
    else:
        shipping = 0

    # 6. VAT on goods + shipping, rounded half up.
    taxable = goods + shipping
    is_gb = isinstance(country, str) and country.strip().upper() == "GB"
    vat = (taxable * 20 + 50) // 100 if is_gb else 0

    total = taxable + vat

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": total,
    }
