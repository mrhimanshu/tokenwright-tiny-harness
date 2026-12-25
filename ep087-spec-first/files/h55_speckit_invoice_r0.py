"""Checkout total calculation.

Rules:
- All money is integer pence. No floats are used anywhere.
- Lines with qty <= 0 are ignored. Repeated SKUs are merged before pricing.
- Bulk: a merged SKU with qty >= 10 gets 5% off its line, floored to a penny.
- SAVE10: 10% of goods after bulk, floored, capped at 2000 pence.
- FREESHIP: no shipping.
- Shipping is 499 when goods after discounts are under 5000, otherwise free.
  An empty order costs nothing.
- VAT is 20% for country "GB" (case-insensitive), 0% otherwise, charged on
  goods plus shipping and rounded half up to the penny.
- checkout() is a pure function with no I/O.
"""

from dataclasses import dataclass
from enum import Enum

BULK_MIN_QTY = 10
BULK_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_FEE_PENCE = 499
FREE_SHIPPING_THRESHOLD_PENCE = 5000
VAT_PERCENT_GB = 20

UNKNOWN_COUPON_MESSAGE = "unknown coupon"


class Coupon(Enum):
    NONE = "none"
    SAVE10 = "save10"
    FREESHIP = "freeship"


@dataclass(frozen=True)
class _MergedLine:
    sku: str
    qty: int
    unit_pence: int


def _is_int(value) -> bool:
    """True for int values, excluding bool (which is a subclass of int)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _floor_percent(amount: int, percent: int) -> int:
    """Floor of amount * percent / 100, using integer arithmetic only."""
    return amount * percent // 100


def _half_up_percent(base: int, percent: int) -> int:
    """Round amount * percent / 100 half up to the nearest penny.

    Only valid for non-negative base values, which is all this module produces.
    """
    return (base * percent + 50) // 100


def _normalise_coupon(coupon) -> Coupon:
    """Map the caller's coupon input to a Coupon.

    None and blank strings mean no coupon. Matching ignores case and
    leading/trailing whitespace. Internal whitespace is significant.
    Anything else raises ValueError("unknown coupon").
    """
    if coupon is None:
        return Coupon.NONE
    if not isinstance(coupon, str):
        raise ValueError(UNKNOWN_COUPON_MESSAGE)
    key = coupon.strip().casefold()
    if key == "":
        return Coupon.NONE
    if key == "save10":
        return Coupon.SAVE10
    if key == "freeship":
        return Coupon.FREESHIP
    raise ValueError(UNKNOWN_COUPON_MESSAGE)


def _valid_lines(lines) -> list[tuple[str, int, int]]:
    """Validate raw lines and drop those with qty <= 0.

    The qty type is checked on every line, because the filter needs it.
    sku and unit_pence are checked only for lines that survive the filter.
    Returns (sku, qty, unit_pence) tuples in input order.
    """
    kept: list[tuple[str, int, int]] = []
    for line in lines:
        if not isinstance(line, dict):
            raise ValueError("each order line must be a dict")
        if "qty" not in line:
            raise ValueError("order line is missing 'qty'")
        qty = line["qty"]
        if not _is_int(qty):
            raise ValueError("qty must be an integer")
        if qty <= 0:
            continue

        if "sku" not in line:
            raise ValueError("order line is missing 'sku'")
        sku = line["sku"]
        if not isinstance(sku, str):
            raise ValueError("sku must be a string")

        if "unit_pence" not in line:
            raise ValueError("order line is missing 'unit_pence'")
        unit_pence = line["unit_pence"]
        if not _is_int(unit_pence) or unit_pence < 0:
            raise ValueError("unit_pence must be a non-negative integer")

        kept.append((sku, qty, unit_pence))
    return kept


def _merge_lines(valid: list[tuple[str, int, int]]) -> list[_MergedLine]:
    """Sum quantities per exact SKU, keeping first-appearance order.

    Raises ValueError if one SKU appears with different unit prices.
    """
    prices: dict[str, int] = {}
    quantities: dict[str, int] = {}
    for sku, qty, unit_pence in valid:
        if sku in prices:
            if prices[sku] != unit_pence:
                raise ValueError(f"conflicting unit_pence for sku {sku!r}")
            quantities[sku] += qty
        else:
            prices[sku] = unit_pence
            quantities[sku] = qty
    return [_MergedLine(sku, quantities[sku], prices[sku]) for sku in prices]


def _is_gb(country) -> bool:
    return isinstance(country, str) and country.casefold() == "gb"


def _shipping(goods: int, coupon: Coupon) -> int:
    """Shipping for non-empty orders. FREESHIP waives it outright."""
    if coupon is Coupon.FREESHIP:
        return 0
    if goods < FREE_SHIPPING_THRESHOLD_PENCE:
        return SHIPPING_FEE_PENCE
    return 0


def _result(subtotal: int, discount: int, shipping: int, vat: int, total: int) -> dict:
    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": total,
    }


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    """Return the itemised checkout total in integer pence.

    The result is a dict with keys subtotal, discount, shipping, vat and total,
    in that order. All values are int.

    Raises:
        ValueError("unknown coupon") for an unrecognised non-empty coupon. This
            is checked on every call, including for empty orders.
        ValueError for malformed lines (wrong types, missing keys, negative
            unit_pence on a line with qty > 0) or for one SKU with conflicting
            unit prices.
    """
    coupon_kind = _normalise_coupon(coupon)
    merged = _merge_lines(_valid_lines(lines))

    if not merged:
        return _result(0, 0, 0, 0, 0)

    subtotal = sum(m.qty * m.unit_pence for m in merged)

    bulk = sum(
        _floor_percent(m.qty * m.unit_pence, BULK_PERCENT)
        for m in merged
        if m.qty >= BULK_MIN_QTY
    )
    goods_after_bulk = subtotal - bulk

    coupon_discount = 0
    if coupon_kind is Coupon.SAVE10:
        coupon_discount = min(
            _floor_percent(goods_after_bulk, SAVE10_PERCENT),
            SAVE10_CAP_PENCE,
        )

    discount = bulk + coupon_discount
    goods = subtotal - discount

    shipping = _shipping(goods, coupon_kind)

    vat_percent = VAT_PERCENT_GB if _is_gb(country) else 0
    vat = _half_up_percent(goods + shipping, vat_percent)

    total = goods + shipping + vat
    return _result(subtotal, discount, shipping, vat, total)
