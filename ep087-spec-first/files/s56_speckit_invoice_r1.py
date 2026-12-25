"""Checkout total for the shop. All amounts are integer pence."""

BULK_MIN_QTY = 10
BULK_PCT = 5
SAVE10_PCT = 10
SAVE10_CAP = 2000
SHIPPING_FEE = 499
FREE_SHIPPING_FROM = 5000
VAT_PCT_GB = 20


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    """Price an order and return its breakdown in integer pence.

    Lines with qty <= 0 are ignored, and the remaining lines are merged by
    SKU. If one SKU has different unit prices, the first counted price wins.

    Returns a dict with subtotal, discount, shipping, vat and total.
    Raises ValueError("unknown coupon") for an unrecognised coupon.
    """
    code = (coupon or "").strip().upper()
    if code not in ("", "SAVE10", "FREESHIP"):
        raise ValueError("unknown coupon")

    merged = {}
    for line in lines:
        sku, qty, unit_pence = line["sku"], line["qty"], line["unit_pence"]
        if qty <= 0:
            continue
        if sku in merged:
            merged[sku][0] += qty
        else:
            merged[sku] = [qty, unit_pence]

    if not merged:
        return {"subtotal": 0, "discount": 0, "shipping": 0, "vat": 0, "total": 0}

    subtotal = 0
    bulk_discount = 0
    for qty, unit_pence in merged.values():
        line_total = qty * unit_pence
        subtotal += line_total
        if qty >= BULK_MIN_QTY:
            bulk_discount += line_total * BULK_PCT // 100

    coupon_discount = 0
    if code == "SAVE10":
        after_bulk = subtotal - bulk_discount
        coupon_discount = min(after_bulk * SAVE10_PCT // 100, SAVE10_CAP)

    discount = bulk_discount + coupon_discount
    goods = subtotal - discount

    if code == "FREESHIP" or goods >= FREE_SHIPPING_FROM:
        shipping = 0
    else:
        shipping = SHIPPING_FEE

    vat = 0
    if country == "GB":
        # Adding 50 before floor division rounds half up.
        vat = ((goods + shipping) * VAT_PCT_GB + 50) // 100

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": goods + shipping + vat,
    }
