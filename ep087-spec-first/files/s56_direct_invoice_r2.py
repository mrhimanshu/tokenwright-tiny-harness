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

    Lines with qty <= 0 are ignored, and lines sharing a sku are combined
    before the bulk discount is worked out. If combined lines have different
    unit prices, each unit keeps the price on its own line.

    Raises ValueError for an unknown coupon, even if the order is empty.
    """
    code = (coupon or "").strip().upper()
    if code not in ("", "SAVE10", "FREESHIP"):
        raise ValueError("unknown coupon")

    # sku -> (total quantity, total price before discounts)
    merged: dict[str, tuple[int, int]] = {}
    for line in lines:
        qty = line["qty"]
        if qty <= 0:
            continue
        old_qty, old_amount = merged.get(line["sku"], (0, 0))
        merged[line["sku"]] = (old_qty + qty, old_amount + qty * line["unit_pence"])

    subtotal = sum(amount for _, amount in merged.values())
    bulk_discount = sum(
        amount * BULK_PERCENT // 100
        for qty, amount in merged.values()
        if qty >= BULK_MIN_QTY
    )
    goods = subtotal - bulk_discount

    coupon_discount = 0
    if code == "SAVE10":
        coupon_discount = min(goods * SAVE10_PERCENT // 100, SAVE10_CAP_PENCE)
    goods -= coupon_discount

    shipping = 0
    if merged and code != "FREESHIP" and goods < FREE_SHIPPING_FROM_PENCE:
        shipping = SHIPPING_PENCE

    vat_percent = GB_VAT_PERCENT if country == "GB" else 0
    # Adding 50 before dividing by 100 rounds half a penny upwards.
    vat = ((goods + shipping) * vat_percent + 50) // 100

    return {
        "subtotal": subtotal,
        "discount": bulk_discount + coupon_discount,
        "shipping": shipping,
        "vat": vat,
        "total": goods + shipping + vat,
    }
