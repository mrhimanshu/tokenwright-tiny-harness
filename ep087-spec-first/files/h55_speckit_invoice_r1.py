"""Checkout total calculation for the shop.

All monetary values are integer pence. The pricing pipeline is:

1. Normalise the coupon (None/empty/whitespace means no coupon; unknown raises).
2. Validate every line and merge lines by SKU (one unit price per SKU).
3. Drop merged lines with quantity <= 0.
4. Bulk discount: 5% off a SKU's line when its merged quantity is >= 10,
   rounded down to the penny.
5. Coupon: SAVE10 is 10% of goods after bulk (rounded down, capped at 2000);
   FREESHIP waives shipping.
6. Shipping: 0 for an empty order or FREESHIP; otherwise 499 when goods
   after discounts are under 5000, else 0.
7. VAT: 20% of (goods + shipping) for GB, rounded half up; 0 otherwise.
"""

from __future__ import annotations

from typing import TypedDict

BULK_MIN_QTY = 10
BULK_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_FEE_PENCE = 499
FREE_SHIPPING_THRESHOLD_PENCE = 5000
VAT_PERCENT = 20
VAT_COUNTRY = "GB"

COUPON_SAVE10 = "SAVE10"
COUPON_FREESHIP = "FREESHIP"
_KNOWN_COUPONS = frozenset({COUPON_SAVE10, COUPON_FREESHIP})


class CheckoutResult(TypedDict):
    subtotal: int
    discount: int
    shipping: int
    vat: int
    total: int


def _is_int(value: object) -> bool:
    """True for real integers; bool is excluded even though it subclasses int."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_line(line: object) -> None:
    """Raise ValueError if a line is malformed.

    Negative quantities are valid input; such lines are ignored after merging.
    Negative unit prices are invalid.
    """
    if not isinstance(line, dict):
        raise ValueError("line must be a dict")
    for key in ("sku", "qty", "unit_pence"):
        if key not in line:
            raise ValueError(f"line is missing '{key}'")
    if not isinstance(line["sku"], str):
        raise ValueError("sku must be a str")
    if not _is_int(line["qty"]):
        raise ValueError("qty must be an int")
    if not _is_int(line["unit_pence"]) or line["unit_pence"] < 0:
        raise ValueError("unit_pence must be a non-negative int")


def _merge_lines(lines: list[dict]) -> dict[str, tuple[int, int]]:
    """Merge lines by SKU, summing quantities.

    Returns a mapping of sku -> (total_qty, unit_pence). Every line is checked,
    including lines that will later be ignored for qty <= 0. The input is never
    modified; all working data is held in new local structures.
    """
    merged: dict[str, list[int]] = {}  # sku -> [qty_sum, unit_pence]
    for line in lines:
        _validate_line(line)
        sku = line["sku"]
        qty = line["qty"]
        unit = line["unit_pence"]
        if sku in merged:
            if merged[sku][1] != unit:
                raise ValueError(f"conflicting unit_pence for sku '{sku}'")
            merged[sku][0] += qty
        else:
            merged[sku] = [qty, unit]
    return {sku: (qty, unit) for sku, (qty, unit) in merged.items()}


def _normalise_coupon(coupon: object) -> str | None:
    """Return 'SAVE10', 'FREESHIP' or None (no coupon).

    None, empty and whitespace-only values mean no coupon. Otherwise the value
    is stripped of surrounding whitespace and upper-cased. Internal spaces are
    kept, so 'SAVE 10' is unknown. Anything unrecognised raises ValueError.
    """
    if coupon is None:
        return None
    if not isinstance(coupon, str):
        raise ValueError("unknown coupon")
    code = coupon.strip().upper()
    if code == "":
        return None
    if code in _KNOWN_COUPONS:
        return code
    raise ValueError("unknown coupon")


def _is_gb(country: object) -> bool:
    """Case-insensitive country match, ignoring surrounding whitespace."""
    if not isinstance(country, str):
        return False
    return country.strip().upper() == VAT_COUNTRY


def _vat_half_up(base: int) -> int:
    """20% of a non-negative integer amount, rounded half up to the penny."""
    return (base * VAT_PERCENT + 50) // 100


def checkout(
    lines: list[dict],
    coupon: str | None = None,
    country: str = "GB",
) -> CheckoutResult:
    """Compute the checkout breakdown for an order, in integer pence.

    Returns a dict with:
        subtotal: goods before any discount.
        discount: bulk discount plus coupon discount.
        shipping: shipping charge.
        vat: VAT on goods after discounts plus shipping.
        total: goods after discounts + shipping + vat.

    Raises ValueError("unknown coupon") for an unrecognised coupon, even when
    the order is empty. Raises ValueError for malformed lines.
    """
    coupon_code = _normalise_coupon(coupon)

    merged = _merge_lines(lines)
    retained = [(qty, unit) for qty, unit in merged.values() if qty > 0]

    if not retained:
        return CheckoutResult(subtotal=0, discount=0, shipping=0, vat=0, total=0)

    subtotal = 0
    bulk_total = 0
    for qty, unit in retained:
        line_total = qty * unit
        subtotal += line_total
        if qty >= BULK_MIN_QTY:
            bulk_total += line_total * BULK_PERCENT // 100

    goods_after_bulk = subtotal - bulk_total

    coupon_discount = 0
    if coupon_code == COUPON_SAVE10:
        coupon_discount = min(
            goods_after_bulk * SAVE10_PERCENT // 100,
            SAVE10_CAP_PENCE,
        )

    goods = goods_after_bulk - coupon_discount

    if coupon_code == COUPON_FREESHIP or goods >= FREE_SHIPPING_THRESHOLD_PENCE:
        shipping = 0
    else:
        shipping = SHIPPING_FEE_PENCE

    vat = _vat_half_up(goods + shipping) if _is_gb(country) else 0

    total = goods + shipping + vat
    discount = bulk_total + coupon_discount

    return CheckoutResult(
        subtotal=subtotal,
        discount=discount,
        shipping=shipping,
        vat=vat,
        total=total,
    )
