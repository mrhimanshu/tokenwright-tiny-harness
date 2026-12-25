"""Checkout total calculation for the shop.

All money is in integer pence; no floating-point arithmetic is used.
"""

BULK_MIN_QTY = 10
BULK_DISCOUNT_PERCENT = 5

SAVE10 = "SAVE10"
FREESHIP = "FREESHIP"
SAVE10_PERCENT = 10
SAVE10_MAX_DISCOUNT = 2000

SHIPPING_FEE = 499
FREE_SHIPPING_THRESHOLD = 5000

VAT_COUNTRY = "GB"
VAT_PERCENT = 20


def _normalise_coupon(coupon: str | None) -> str:
    """Return "", SAVE10 or FREESHIP, or raise ValueError."""
    if coupon is None:
        return ""
    if isinstance(coupon, str):
        code = coupon.strip().upper()
        if code in ("", SAVE10, FREESHIP):
            return code
    raise ValueError("unknown coupon")


def _combine_lines(lines: list[dict]) -> dict:
    """Drop lines with qty <= 0, then merge the rest by SKU.

    Returns {sku: (qty, unit_pence)}. If prices differ for one SKU,
    the price on the first counted line applies to all its units.
    The input is not modified.
    """
    combined = {}
    for line in lines:
        qty = line["qty"]
        if qty <= 0:
            continue
        sku = line["sku"]
        if sku in combined:
            total_qty, unit_pence = combined[sku]
            combined[sku] = (total_qty + qty, unit_pence)
        else:
            combined[sku] = (qty, line["unit_pence"])
    return combined


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    """Price an order.

    Each line is {"sku": str, "qty": int, "unit_pence": int}.

    Rules, in order:
      * Lines with qty <= 0 are ignored, then lines are merged by SKU.
      * A SKU with 10 or more units gets 5% off, rounded down.
      * SAVE10 takes 10% off the discounted goods, rounded down,
        up to 2000 pence. FREESHIP removes the shipping charge.
      * Shipping is 499 if goods after discounts are under 5000.
        An empty order has no shipping.
      * VAT is 20% of discounted goods plus shipping, rounded half up,
        only when country is exactly "GB".

    Returns a dict with subtotal, discount, shipping, vat and total.
    Raises ValueError("unknown coupon") for an unrecognised coupon.
    """
    code = _normalise_coupon(coupon)
    combined = _combine_lines(lines)

    subtotal = 0
    bulk_discount = 0
    for qty, unit_pence in combined.values():
        line_value = qty * unit_pence
        subtotal += line_value
        if qty >= BULK_MIN_QTY:
            bulk_discount += line_value * BULK_DISCOUNT_PERCENT // 100

    goods = subtotal - bulk_discount
    if code == SAVE10:
        goods -= min(goods * SAVE10_PERCENT // 100, SAVE10_MAX_DISCOUNT)

    shipping = 0
    if combined and code != FREESHIP and goods < FREE_SHIPPING_THRESHOLD:
        shipping = SHIPPING_FEE

    taxable = goods + shipping
    vat = 0
    if country == VAT_COUNTRY:
        vat = (taxable * VAT_PERCENT + 50) // 100

    return {
        "subtotal": subtotal,
        "discount": subtotal - goods,
        "shipping": shipping,
        "vat": vat,
        "total": taxable + vat,
    }
