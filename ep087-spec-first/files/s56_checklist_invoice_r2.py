"""Shop checkout calculation. All money values are integer pence."""

BULK_MIN_QTY = 10
BULK_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_PENCE = 499
FREE_SHIPPING_THRESHOLD_PENCE = 5000
GB_VAT_PERCENT = 20


def _normalise_coupon(coupon: str | None) -> str:
    """Return the canonical coupon code, or "" if no coupon was given."""
    code = (coupon or "").strip().upper()
    if code not in ("", "SAVE10", "FREESHIP"):
        raise ValueError("unknown coupon")
    return code


def _merge_lines(lines: list[dict]) -> dict[str, tuple[int, int]]:
    """Map each SKU to (total quantity, unit price), skipping qty <= 0."""
    merged: dict[str, tuple[int, int]] = {}
    for line in lines:
        sku, qty, unit_pence = line["sku"], line["qty"], line["unit_pence"]
        if qty <= 0:
            continue
        previous_qty, previous_price = merged.get(sku, (0, unit_pence))
        if unit_pence != previous_price:
            raise ValueError("conflicting unit price")
        merged[sku] = (previous_qty + qty, unit_pence)
    return merged


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    """Return subtotal, discount, shipping, vat and total for an order."""
    code = _normalise_coupon(coupon)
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

    vat = 0
    if country == "GB":
        vat = ((goods + shipping) * GB_VAT_PERCENT + 50) // 100

    return {
        "subtotal": subtotal,
        "discount": bulk_discount + coupon_discount,
        "shipping": shipping,
        "vat": vat,
        "total": goods + shipping + vat,
    }
