"""Shop checkout totals. All money is in integer pence."""

_BULK_MIN_QTY = 10
_BULK_PERCENT = 5
_SAVE10_PERCENT = 10
_SAVE10_CAP = 2000
_SHIPPING_FEE = 499
_FREE_SHIPPING_FROM = 5000
_GB_VAT_PERCENT = 20
_COUPONS = ("", "SAVE10", "FREESHIP")


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    """Price an order.

    Lines with qty <= 0 are ignored and repeated SKUs are combined, using
    the unit price of the first counted line. Returns subtotal, discount,
    shipping, vat and total.

    Raises ValueError("unknown coupon") for an unsupported coupon.
    """
    code = (coupon or "").strip().upper()
    if code not in _COUPONS:
        raise ValueError("unknown coupon")

    combined = {}  # sku -> (qty, unit_pence)
    for line in lines:
        qty = line["qty"]
        if qty <= 0:
            continue
        sku = line["sku"]
        previous_qty, unit_pence = combined.get(sku, (0, line["unit_pence"]))
        combined[sku] = (previous_qty + qty, unit_pence)

    subtotal = 0
    discount = 0
    for qty, unit_pence in combined.values():
        line_value = qty * unit_pence
        subtotal += line_value
        if qty >= _BULK_MIN_QTY:
            discount += line_value * _BULK_PERCENT // 100

    if code == "SAVE10":
        coupon_discount = (subtotal - discount) * _SAVE10_PERCENT // 100
        discount += min(coupon_discount, _SAVE10_CAP)

    goods = subtotal - discount

    shipping = 0
    if combined and code != "FREESHIP" and goods < _FREE_SHIPPING_FROM:
        shipping = _SHIPPING_FEE

    vat = 0
    if country == "GB":
        vat = ((goods + shipping) * _GB_VAT_PERCENT + 50) // 100

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": goods + shipping + vat,
    }
