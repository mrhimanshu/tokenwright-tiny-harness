"""Checkout totals for the shop. All money is in integer pence."""

BULK_MIN_QTY = 10
BULK_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_PENCE = 499
FREE_SHIPPING_FROM_PENCE = 5000
GB_VAT_PERCENT = 20


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    """Return subtotal, discount, shipping, vat and total for an order.

    Raises ValueError("unknown coupon") for an unrecognised coupon.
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
        sku = line["sku"]
        previous_qty, previous_gross = merged.get(sku, (0, 0))
        merged[sku] = (previous_qty + qty, previous_gross + qty * line["unit_pence"])

    subtotal = sum(gross for _, gross in merged.values())
    bulk_discount = sum(
        gross * BULK_PERCENT // 100
        for qty, gross in merged.values()
        if qty >= BULK_MIN_QTY
    )

    coupon_discount = 0
    if code == "SAVE10":
        coupon_discount = min(
            (subtotal - bulk_discount) * SAVE10_PERCENT // 100,
            SAVE10_CAP_PENCE,
        )

    discount = bulk_discount + coupon_discount
    goods = subtotal - discount

    shipping = 0
    if merged and code != "FREESHIP" and goods < FREE_SHIPPING_FROM_PENCE:
        shipping = SHIPPING_PENCE

    taxable = goods + shipping
    vat = (taxable * GB_VAT_PERCENT + 50) // 100 if country == "GB" else 0

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": taxable + vat,
    }
