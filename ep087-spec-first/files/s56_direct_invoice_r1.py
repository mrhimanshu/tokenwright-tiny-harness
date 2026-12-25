"""Checkout totals for the shop. All money is in integer pence."""

BULK_MIN_QTY = 10
BULK_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_PENCE = 499
FREE_SHIPPING_THRESHOLD_PENCE = 5000
VAT_PERCENT = 20

KNOWN_COUPONS = {"", "SAVE10", "FREESHIP"}


def _merge_lines(lines: list[dict]) -> dict[str, tuple[int, int]]:
    """Return {sku: (qty, unit_pence)}, ignoring lines with qty <= 0.

    Raises ValueError if one SKU appears with two different unit prices.
    """
    merged: dict[str, tuple[int, int]] = {}
    for line in lines:
        sku, qty, unit_pence = line["sku"], line["qty"], line["unit_pence"]
        if qty <= 0:
            continue
        if sku in merged:
            previous_qty, previous_price = merged[sku]
            if unit_pence != previous_price:
                raise ValueError(f"conflicting unit prices for sku {sku!r}")
            qty += previous_qty
        merged[sku] = (qty, unit_pence)
    return merged


def checkout(
    lines: list[dict], coupon: str | None = None, country: str = "GB"
) -> dict:
    """Calculate subtotal, discount, shipping, VAT and total for an order."""
    code = (coupon or "").strip().upper()
    if code not in KNOWN_COUPONS:
        raise ValueError("unknown coupon")

    merged = _merge_lines(lines)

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
    if merged and code != "FREESHIP" and goods < FREE_SHIPPING_THRESHOLD_PENCE:
        shipping = SHIPPING_PENCE

    taxable = goods + shipping
    # Adding 50 before floor division rounds half up.
    vat = (taxable * VAT_PERCENT + 50) // 100 if country == "GB" else 0

    return {
        "subtotal": subtotal,
        "discount": bulk_discount + coupon_discount,
        "shipping": shipping,
        "vat": vat,
        "total": taxable + vat,
    }
