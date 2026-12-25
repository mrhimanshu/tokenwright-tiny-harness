"""Checkout totals for the shop. All money is in integer pence."""

BULK_MIN_QTY = 10
BULK_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_PENCE = 499
FREE_SHIPPING_FROM_PENCE = 5000
GB_VAT_PERCENT = 20


def checkout(lines: list[dict], coupon: str | None = None, country: str = "GB") -> dict:
    """Return subtotal, discount, shipping, vat and total for an order.

    Raises ValueError for an unknown coupon, or if one SKU appears with
    different unit prices.
    """
    code = (coupon or "").strip().upper()
    if code not in ("", "SAVE10", "FREESHIP"):
        raise ValueError("unknown coupon")

    # Merge repeated SKUs, skipping lines with no positive quantity.
    merged: dict[str, tuple[int, int]] = {}  # sku -> (qty, unit_pence)
    for line in lines:
        sku, qty, unit_pence = line["sku"], line["qty"], line["unit_pence"]
        if qty <= 0:
            continue
        previous_qty, previous_price = merged.get(sku, (0, unit_pence))
        if unit_pence != previous_price:
            raise ValueError(f"conflicting unit prices for sku {sku!r}")
        merged[sku] = (previous_qty + qty, unit_pence)

    subtotal = 0
    bulk_discount = 0
    for qty, unit_pence in merged.values():
        line_total = qty * unit_pence
        subtotal += line_total
        if qty >= BULK_MIN_QTY:
            bulk_discount += line_total * BULK_PERCENT // 100

    goods = subtotal - bulk_discount
    coupon_discount = 0
    if code == "SAVE10":
        coupon_discount = min(goods * SAVE10_PERCENT // 100, SAVE10_CAP_PENCE)
        goods -= coupon_discount

    shipping = 0
    if merged and code != "FREESHIP" and goods < FREE_SHIPPING_FROM_PENCE:
        shipping = SHIPPING_PENCE

    vat = 0
    if country == "GB":
        # Integer round-half-up.
        vat = ((goods + shipping) * GB_VAT_PERCENT + 50) // 100

    return {
        "subtotal": subtotal,
        "discount": bulk_discount + coupon_discount,
        "shipping": shipping,
        "vat": vat,
        "total": goods + shipping + vat,
    }
