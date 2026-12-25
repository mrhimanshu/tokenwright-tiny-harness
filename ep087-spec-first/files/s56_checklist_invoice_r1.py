"""Shop checkout totals. All money values are integer pence."""

BULK_MIN_QTY = 10
BULK_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_PENCE = 499
FREE_SHIPPING_FROM_PENCE = 5000
VAT_PERCENT_GB = 20


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    """Return subtotal, discount, shipping, vat and total for an order.

    Raises ValueError for an unrecognised coupon.
    """
    code = (coupon or "").strip().upper()
    if code not in ("", "SAVE10", "FREESHIP"):
        raise ValueError("unknown coupon")

    # sku -> (total quantity, total value before discounts)
    merged: dict[str, tuple[int, int]] = {}
    for line in lines:
        qty = line["qty"]
        if qty <= 0:
            continue
        sku = line["sku"]
        old_qty, old_amount = merged.get(sku, (0, 0))
        merged[sku] = (old_qty + qty, old_amount + qty * line["unit_pence"])

    subtotal = sum(amount for _, amount in merged.values())
    bulk_discount = sum(
        amount * BULK_PERCENT // 100
        for qty, amount in merged.values()
        if qty >= BULK_MIN_QTY
    )
    after_bulk = subtotal - bulk_discount

    coupon_discount = 0
    if code == "SAVE10":
        coupon_discount = min(after_bulk * SAVE10_PERCENT // 100, SAVE10_CAP_PENCE)

    goods = after_bulk - coupon_discount

    shipping = 0
    if merged and code != "FREESHIP" and goods < FREE_SHIPPING_FROM_PENCE:
        shipping = SHIPPING_PENCE

    vat = 0
    if country == "GB":
        # Adding 50 before floor division rounds half up.
        vat = ((goods + shipping) * VAT_PERCENT_GB + 50) // 100

    return {
        "subtotal": subtotal,
        "discount": bulk_discount + coupon_discount,
        "shipping": shipping,
        "vat": vat,
        "total": goods + shipping + vat,
    }
